"""core/selfupdate.py — replace a released EDLD binary with a newer release.

    info = release_info(repo)            the latest release: tag, notes, assets
    why = blocked()                      "" when this copy can update itself
    staged = prepare(info, progress)     downloaded, checked and unpacked
    install(staged)                      swapped in; the old copy kept as .old
    restart_on_exit()                    the new copy starts as this one exits

A release is trusted when its manifest (EDLD-<version>.sha256) carries an
OpenSSH signature, namespace ``edld.release``, from a key in TRUSTED_KEYS,
and the archive's digest is the one the manifest lists. Nothing is swapped
until both hold.

The swap, by platform:
  Linux    the binary is replaced in place (a running file can be)
  Windows  the running .exe is renamed to .exe.old, the new one put in its place
  macOS    the .app is renamed to .app.old, the new .app put in its place

``.old`` stays for one start, so ``--rollback`` can put it back, and is
removed at the start after. A copy run from source, or from a folder it
cannot write, is told of the release and left alone.
"""
from __future__ import annotations

import atexit
import base64
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tarfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen

NAMESPACE = "edld.release"
#: Keys that sign release manifests: the keys in signing/allowed_signers.
TRUSTED_KEYS = (
    "AAAAC3NzaC1lZDI1NTE5AAAAIA31v6nruDArxZPO43F99b5gH4PkPWLuoOsYa+4gOZ9Z",
    "AAAAC3NzaC1lZDI1NTE5AAAAICtVVgtwv5YgR2sR5BHjd2Naea3la3aAcyxrOh4txOL8",
)
TIMEOUT = 30
MARKER = ".edld-update.json"
#: Set on the new copy's start, so it waits for this one to be gone.
WAIT_ENV = "EDLD_WAIT_PID"
#: PyInstaller's environment, which a child would otherwise inherit and run
#: from the parent's unpacked files.
_PYI_ENV = ("_MEIPASS2", "_PYI_ARCHIVE_FILE", "_PYI_APPLICATION_HOME_DIR",
            "_PYI_PARENT_PROCESS_LEVEL", "_PYI_SPLASH_IPC")


class UpdateError(Exception):
    pass


# ── where this copy is ────────────────────────────────────────────────────────

def platform_name() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def target() -> Path:
    """What is replaced: the binary, or on macOS the .app holding it."""
    exe = Path(sys.executable).resolve()
    if platform_name() == "macos":
        for p in exe.parents:
            if p.suffix == ".app":
                return p
    return exe


def executable(path: Path | None = None) -> Path:
    """The program inside ``path`` (the target when None)."""
    t = path or target()
    if t.suffix == ".app":
        return t / "Contents" / "MacOS" / Path(sys.executable).name
    return t


def asset_name(version: str) -> str:
    from core.build_info import is_server_build
    stem = f"EDLD-server-{version}" if is_server_build() else f"EDLD-{version}"
    ext = "tar.gz" if platform_name() == "linux" else "zip"
    return f"{stem}-{platform_name()}.{ext}"


def blocked() -> str:
    """Why this copy cannot update itself, or "" when it can."""
    if not frozen():
        return "EDLD is running from source: update it with git."
    t = target()
    if platform_name() == "macos" and "/AppTranslocation/" in str(t):
        return "Move EDLD to Applications first; macOS runs it from a read-only copy."
    if not os.access(t.parent, os.W_OK) or not os.access(t, os.W_OK):
        return f"EDLD cannot write to {t.parent}."
    import importlib.util
    if importlib.util.find_spec("cryptography") is None:
        return "This build cannot check signatures."
    return ""


# ── the release ───────────────────────────────────────────────────────────────

def _get(url: str, accept: str = "application/octet-stream", opener=urlopen):
    from core.state import VERSION
    return opener(Request(url, headers={"Accept": accept, "User-Agent": f"EDLD/{VERSION}"}),
                  timeout=TIMEOUT)


def release_info(repo: str, opener=urlopen) -> dict:
    """{"tag", "version", "notes", "assets": {name: url}} of the latest release."""
    with _get(f"https://api.github.com/repos/{repo}/releases/latest",
              "application/vnd.github+json", opener) as resp:
        rel = json.loads(resp.read())
    tag = str(rel.get("tag_name") or "")
    return {"tag": tag, "version": tag.lstrip("v").strip(),
            "notes": str(rel.get("body") or ""),
            "assets": {a.get("name"): a.get("browser_download_url")
                       for a in rel.get("assets") or [] if a.get("name")}}


def _download(url: str, dest: Path, progress=None, opener=urlopen) -> None:
    with _get(url, opener=opener) as resp, open(dest, "wb") as fh:
        total = int(resp.headers.get("Content-Length") or 0) if hasattr(resp, "headers") else 0
        done = 0
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            fh.write(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)


# ── signatures ────────────────────────────────────────────────────────────────

def _string(buf: bytes, at: int) -> tuple[bytes, int]:
    if at + 4 > len(buf):
        raise UpdateError("The signature is cut short.")
    (n,) = struct.unpack(">I", buf[at:at + 4])
    if at + 4 + n > len(buf):
        raise UpdateError("The signature is cut short.")
    return buf[at + 4:at + 4 + n], at + 4 + n


def _pack(b: bytes) -> bytes:
    return struct.pack(">I", len(b)) + b


def verify(message: bytes, armored: bytes, keys=None, namespace: str = NAMESPACE) -> None:
    """Raise UpdateError unless ``armored`` is an OpenSSH signature of
    ``message`` in ``namespace`` by one of ``keys`` (TRUSTED_KEYS when None)."""
    keys = TRUSTED_KEYS if keys is None else keys
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    text = armored.decode("ascii", "replace").strip().splitlines()
    try:
        body = "".join(line for line in text if not line.startswith("-----"))
        blob = base64.b64decode(body)
    except ValueError:
        raise UpdateError("The signature is not readable.") from None
    if not blob.startswith(b"SSHSIG"):
        raise UpdateError("Not an SSH signature.")
    at = 6 + 4
    pub, at = _string(blob, at)
    ns, at = _string(blob, at)
    reserved, at = _string(blob, at)
    halg, at = _string(blob, at)
    sig, at = _string(blob, at)
    if ns.decode() != namespace:
        raise UpdateError("The signature is for something else.")
    if base64.b64encode(pub).decode() not in keys:
        raise UpdateError("The release is signed by a key EDLD does not trust.")
    kind, rest = _string(pub, 0)
    raw_pub, _ = _string(pub, rest)
    skind, srest = _string(sig, 0)
    raw_sig, _ = _string(sig, srest)
    if kind != b"ssh-ed25519" or skind != b"ssh-ed25519":
        raise UpdateError("The signature is not ed25519.")
    algo = {"sha512": hashlib.sha512, "sha256": hashlib.sha256}.get(halg.decode())
    if algo is None:
        raise UpdateError("The signature's hash is not one EDLD reads.")
    signed = (b"SSHSIG" + _pack(ns) + _pack(reserved) + _pack(halg)
              + _pack(algo(message).digest()))
    try:
        Ed25519PublicKey.from_public_bytes(raw_pub).verify(raw_sig, signed)
    except InvalidSignature:
        raise UpdateError("The release's signature does not match.") from None


def digest_in(manifest: bytes, name: str) -> str:
    """The SHA-256 the manifest lists for ``name``."""
    for line in manifest.decode("utf-8", "replace").splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1].lstrip("*") == name:
            return parts[0].lower()
    raise UpdateError(f"The release does not list {name}.")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ── staging and the swap ──────────────────────────────────────────────────────

@dataclass
class Staged:
    version: str
    new: Path           # the unpacked binary or .app
    folder: Path        # where it was staged


def _unpack(archive: Path, into: Path) -> Path:
    name = Path(sys.executable).name if frozen() else "EDLD"
    plat = platform_name()
    if plat == "linux":
        with tarfile.open(archive) as tf:
            member = next((m for m in tf.getmembers()
                           if Path(m.name).name == name and m.isfile()), None)
            if member is None:
                raise UpdateError(f"The archive has no {name}.")
            member.name = name
            if hasattr(tarfile, "data_filter"):
                tf.extract(member, into, filter="data")
            else:
                tf.extract(member, into)
        out = into / name
        out.chmod(0o755)
        return out
    if plat == "macos":
        subprocess.run(["ditto", "-x", "-k", str(archive), str(into)], check=True,
                       capture_output=True)
        app = next(into.glob("*.app"), None)
        if app is None:
            raise UpdateError("The archive has no app.")
        if _signed(target()):
            if not _signed(app):
                raise UpdateError("The new app's code signature does not check.")
        return app
    with zipfile.ZipFile(archive) as zf:
        member = next((n for n in zf.namelist() if Path(n).name.lower() == name.lower()), None)
        if member is None:
            raise UpdateError(f"The archive has no {name}.")
        out = into / name
        with zf.open(member) as src, open(out, "wb") as dst:
            shutil.copyfileobj(src, dst)
        return out


def _signed(app: Path) -> bool:
    r = subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)],
                       capture_output=True)
    return r.returncode == 0


def prepare(info: dict, progress=None, opener=urlopen) -> Staged:
    """Download the release's archive and manifest, check them, unpack."""
    why = blocked()
    if why:
        raise UpdateError(why)
    version = info["version"]
    name = asset_name(version)
    manifest_name = f"EDLD-{version}.sha256"
    assets = info.get("assets") or {}
    for need in (name, manifest_name, manifest_name + ".sig"):
        if need not in assets:
            raise UpdateError(f"The release has no {need}.")
    folder = target().parent / f".edld-update-{version}"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    try:
        with _get(assets[manifest_name], opener=opener) as r:
            manifest = r.read()
        with _get(assets[manifest_name + ".sig"], opener=opener) as r:
            sig = r.read()
        verify(manifest, sig)
        want = digest_in(manifest, name)
        archive = folder / name
        _download(assets[name], archive, progress, opener)
        if sha256(archive) != want:
            raise UpdateError("The download does not match the signed release.")
        unpacked = folder / "new"
        unpacked.mkdir()
        new = _unpack(archive, unpacked)
        archive.unlink()
        return Staged(version, new, folder)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def _old(t: Path) -> Path:
    return t.with_name(t.name + ".old")


def install(staged: Staged) -> Path:
    """Put the staged copy in place of this one; the program to start."""
    from core.state import VERSION
    t = target()
    old = _old(t)
    if old.exists():
        shutil.rmtree(old) if old.is_dir() else old.unlink()
    if platform_name() == "linux":
        shutil.copy2(t, old)
        os.replace(staged.new, t)
    else:
        os.replace(t, old)
        try:
            os.replace(staged.new, t)
        except OSError:
            os.replace(old, t)
            raise
    shutil.rmtree(staged.folder, ignore_errors=True)
    (t.parent / MARKER).write_text(json.dumps(
        {"from": VERSION, "to": staged.version, "old": str(old), "starts": 0}),
        encoding="utf-8")
    return executable(t)


def rollback() -> str:
    """Put the copy kept as .old back; what happened."""
    if not frozen():
        return "EDLD is running from source: roll back with git."
    t = target()
    old = _old(t)
    if not old.exists():
        return "No earlier copy is kept."
    aside = t.with_name(t.name + ".rolledback")
    if aside.exists():
        shutil.rmtree(aside) if aside.is_dir() else aside.unlink()
    os.replace(t, aside)
    os.replace(old, t)
    try:
        shutil.rmtree(aside) if aside.is_dir() else aside.unlink()
    except OSError:
        pass
    try:
        (t.parent / MARKER).unlink()
    except OSError:
        pass
    return f"Put back the copy kept in {old.name}."


# ── starting again ────────────────────────────────────────────────────────────

_restart: list[str] = []


def restart_on_exit(program: Path | None = None) -> None:
    """Start the new copy, with this one's arguments, once this one exits."""
    _restart[:] = [str(program or executable())] + sys.argv[1:]


def _child_env(wait: bool) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in _PYI_ENV}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    if wait:
        env[WAIT_ENV] = str(os.getpid())
    return env


def _finish() -> None:
    if not _restart:
        return
    args = list(_restart)
    _restart.clear()
    try:
        if platform_name() != "windows":
            sys.stdout.flush()
            os.execve(args[0], args, _child_env(False))
        elif sys.stdin is not None and sys.stdin.isatty():
            raise SystemExit(subprocess.call(args, env=_child_env(False)))
        else:
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | \
                getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            subprocess.Popen(args, env=_child_env(True), creationflags=flags, close_fds=True)
    except OSError as exc:
        print(f"EDLD could not start again: {exc}", file=sys.__stderr__)


def on_start() -> None:
    """At start: wait for the copy that started this one, tidy what an
    update left, and arrange the restart at exit. Registered first, so it
    runs after every other exit handler."""
    atexit.register(_finish)
    pid = os.environ.pop(WAIT_ENV, "")
    if pid.isdigit():
        _wait_for(int(pid))
    if not frozen():
        return
    try:
        t = target()
        for p in t.parent.glob(".edld-update-*"):
            shutil.rmtree(p, ignore_errors=True)
        marker = t.parent / MARKER
        if not marker.exists():
            return
        m = json.loads(marker.read_text(encoding="utf-8"))
        m["starts"] = int(m.get("starts", 0)) + 1
        if m["starts"] > 1:
            old = Path(m.get("old") or _old(t))
            if old.exists():
                shutil.rmtree(old) if old.is_dir() else old.unlink()
            marker.unlink()
        else:
            marker.write_text(json.dumps(m), encoding="utf-8")
    except Exception:
        pass


def _wait_for(pid: int, limit: float = 30.0) -> None:
    end = time.monotonic() + limit
    while time.monotonic() < end:
        try:
            if platform_name() == "windows":
                import ctypes
                h = ctypes.windll.kernel32.OpenProcess(0x00100000, False, pid)
                if not h:
                    return
                r = ctypes.windll.kernel32.WaitForSingleObject(h, 500)
                ctypes.windll.kernel32.CloseHandle(h)
                if r == 0:
                    return
            else:
                os.kill(pid, 0)
                time.sleep(0.25)
        except (OSError, AttributeError):
            return


def update_now(repo: str, version: str, progress=None) -> str:
    """Check, download and install the latest release; what happened."""
    from core.state import version_key
    info = release_info(repo)
    if not info["version"] or version_key(info["version"]) <= version_key(version):
        return f"EDLD v{version} is the latest."
    staged = prepare(info, progress)
    install(staged)
    return f"Updated to v{info['version']}."
