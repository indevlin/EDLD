"""
Updating in place: a release is trusted only when its manifest carries an
OpenSSH signature from a key EDLD lists and the archive's digest is the one
the manifest gives; the swap keeps the old copy for one start and can be
rolled back; a copy that cannot replace itself says why.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import struct
import tarfile
from pathlib import Path

import pytest

from core import selfupdate as S

#: Made by ssh-keygen -Y sign -n edld.release over b"hello\n".
REAL_KEY = "AAAAC3NzaC1lZDI1NTE5AAAAIJMsnkNmgoRJFJvz5+lF5LgMhIy9c7i8dE01omzrBmM/"
REAL_SIG = b"""-----BEGIN SSH SIGNATURE-----
U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTkAAAAgkyyeQ2aChEkUm/Pn6UXkuAyEjL
1zuLx0TTWibOsGYz8AAAAMZWRsZC5yZWxlYXNlAAAAAAAAAAZzaGE1MTIAAABTAAAAC3Nz
aC1lZDI1NTE5AAAAQL5fr9eZo9SkwZn7zBrpnwUQxRP7HFCP88XPUuXPd/9uUcu4J8pjlz
686Yrl6U8WdzAt9ZChmfhs1PMdphY2pwk=
-----END SSH SIGNATURE-----
"""


def _pack(b: bytes) -> bytes:
    return struct.pack(">I", len(b)) + b


def _signer():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    key = Ed25519PrivateKey.generate()
    raw = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    pub = _pack(b"ssh-ed25519") + _pack(raw)

    def sign(message: bytes, ns: bytes = b"edld.release") -> bytes:
        signed = (b"SSHSIG" + _pack(ns) + _pack(b"") + _pack(b"sha512")
                  + _pack(hashlib.sha512(message).digest()))
        sig = _pack(b"ssh-ed25519") + _pack(key.sign(signed))
        blob = (b"SSHSIG" + struct.pack(">I", 1) + _pack(pub) + _pack(ns) + _pack(b"")
                + _pack(b"sha512") + _pack(sig))
        return (b"-----BEGIN SSH SIGNATURE-----\n" + base64.b64encode(blob)
                + b"\n-----END SSH SIGNATURE-----\n")
    return base64.b64encode(pub).decode(), sign


# ── signatures ────────────────────────────────────────────────────────────────

def test_a_signature_made_by_ssh_keygen_checks():
    S.verify(b"hello\n", REAL_SIG, keys=(REAL_KEY,))


def test_a_changed_message_or_untrusted_key_is_refused():
    with pytest.raises(S.UpdateError, match="does not match"):
        S.verify(b"hellx\n", REAL_SIG, keys=(REAL_KEY,))
    with pytest.raises(S.UpdateError, match="does not trust"):
        S.verify(b"hello\n", REAL_SIG)


def test_another_namespace_is_refused():
    key, sign = _signer()
    with pytest.raises(S.UpdateError, match="something else"):
        S.verify(b"x", sign(b"x", b"file"), keys=(key,))


def test_trusted_keys_are_the_allowed_signers():
    here = Path(__file__).resolve().parents[1] / "signing" / "allowed_signers"
    listed = {line.split()[3] for line in here.read_text().splitlines()
              if line.strip() and not line.startswith("#")}
    assert listed == set(S.TRUSTED_KEYS)


def test_the_manifest_gives_each_files_digest():
    m = b"abc123  EDLD-1-linux.tar.gz\ndef456 *EDLD-1-windows.zip\n"
    assert S.digest_in(m, "EDLD-1-windows.zip") == "def456"
    with pytest.raises(S.UpdateError):
        S.digest_in(m, "EDLD-server-1-linux.tar.gz")


# ── the swap, on Linux ────────────────────────────────────────────────────────

class _Resp(io.BytesIO):
    def __init__(self, data: bytes):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def install_dir(tmp_path, monkeypatch):
    exe = tmp_path / "EDLD"
    exe.write_bytes(b"old program")
    exe.chmod(0o755)
    monkeypatch.setattr(S, "frozen", lambda: True)
    monkeypatch.setattr(S, "target", lambda: exe)
    monkeypatch.setattr(S, "platform_name", lambda: "linux")
    monkeypatch.setattr(S.sys, "executable", str(exe))
    return exe


def _release(version: str, program: bytes, tamper: bool = False):
    key, sign = _signer()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        info = tarfile.TarInfo("EDLD")
        info.size = len(program)
        info.mode = 0o755
        tf.addfile(info, io.BytesIO(program))
        lic = tarfile.TarInfo("LICENSE")
        lic.size = 3
        tf.addfile(lic, io.BytesIO(b"MIT"))
    archive = buf.getvalue()
    name = f"EDLD-{version}-linux.tar.gz"
    manifest = f"{hashlib.sha256(archive).hexdigest()}  {name}\n".encode()
    files = {name: archive + (b"x" if tamper else b""),
             f"EDLD-{version}.sha256": manifest,
             f"EDLD-{version}.sha256.sig": sign(manifest)}
    info = {"tag": version, "version": version, "notes": "",
            "assets": {n: f"https://x/{n}" for n in files}}
    return key, info, lambda req, timeout=0: _Resp(files[req.full_url.rsplit("/", 1)[1]])


def test_a_signed_release_replaces_the_binary_and_keeps_the_old(install_dir, monkeypatch):
    key, info, opener = _release("20270101", b"new program")
    monkeypatch.setattr(S, "TRUSTED_KEYS", (key,))
    staged = S.prepare(info, opener=opener)
    program = S.install(staged)
    assert program == install_dir and install_dir.read_bytes() == b"new program"
    assert (install_dir.parent / "EDLD.old").read_bytes() == b"old program"
    assert not staged.folder.exists()
    marker = json.loads((install_dir.parent / S.MARKER).read_text())
    assert marker["to"] == "20270101"


def test_a_download_that_does_not_match_is_not_installed(install_dir, monkeypatch):
    key, info, opener = _release("20270101", b"new program", tamper=True)
    monkeypatch.setattr(S, "TRUSTED_KEYS", (key,))
    with pytest.raises(S.UpdateError, match="does not match"):
        S.prepare(info, opener=opener)
    assert install_dir.read_bytes() == b"old program"
    assert not list(install_dir.parent.glob(".edld-update-*"))


def test_a_release_signed_by_another_key_is_not_installed(install_dir):
    _key, info, opener = _release("20270101", b"new program")
    with pytest.raises(S.UpdateError, match="does not trust"):
        S.prepare(info, opener=opener)
    assert install_dir.read_bytes() == b"old program"


def test_old_is_kept_one_start_then_removed_and_rollback_puts_it_back(install_dir, monkeypatch):
    key, info, opener = _release("20270101", b"new program")
    monkeypatch.setattr(S, "TRUSTED_KEYS", (key,))
    S.install(S.prepare(info, opener=opener))
    monkeypatch.setattr(S.atexit, "register", lambda fn: None)
    S.on_start()
    assert (install_dir.parent / "EDLD.old").exists()
    assert S.rollback().startswith("Put back")
    assert install_dir.read_bytes() == b"old program"
    S.install(S.prepare(info, opener=opener))
    S.on_start()
    S.on_start()
    assert not (install_dir.parent / "EDLD.old").exists()
    assert not (install_dir.parent / S.MARKER).exists()
    assert S.rollback() == "No earlier copy is kept."


def test_running_from_source_is_left_alone(monkeypatch):
    monkeypatch.setattr(S, "frozen", lambda: False)
    assert "source" in S.blocked()
    assert "source" in S.rollback()


def test_the_child_starts_clean_of_this_copys_unpacked_files(monkeypatch):
    monkeypatch.setenv("_MEIPASS2", "/tmp/_MEI1")
    env = S._child_env(True)
    assert "_MEIPASS2" not in env and env["PYINSTALLER_RESET_ENVIRONMENT"] == "1"
    assert env[S.WAIT_ENV].isdigit()


def test_asset_names_follow_the_release_workflow(monkeypatch):
    monkeypatch.setattr(S, "platform_name", lambda: "windows")
    assert S.asset_name("20270101") == "EDLD-20270101-windows.zip"
    import core.build_info as B
    monkeypatch.setattr(B, "is_server_build", lambda: True)
    monkeypatch.setattr(S, "platform_name", lambda: "linux")
    assert S.asset_name("20270101") == "EDLD-server-20270101-linux.tar.gz"



# ── forced update and restart arguments ───────────────────────────────────────

def _fake_release(monkeypatch, version):
    calls = []
    monkeypatch.setattr(S, "release_info", lambda repo: {"version": version})
    monkeypatch.setattr(S, "prepare", lambda info, progress=None: calls.append("prepare") or "staged")
    monkeypatch.setattr(S, "install", lambda staged: calls.append("install") or Path("x"))
    return calls


def test_the_same_version_is_not_installed_unless_forced(monkeypatch):
    calls = _fake_release(monkeypatch, "20261224")
    assert S.update_now("r", "20261224") == "EDLD v20261224 is the latest."
    assert calls == []
    assert S.update_now("r", "20261224", force=True) == "Reinstalled v20261224."
    assert calls == ["prepare", "install"]


def test_a_forced_update_still_installs_a_newer_release(monkeypatch):
    calls = _fake_release(monkeypatch, "20261225")
    assert S.update_now("r", "20261224", force=True) == "Updated to v20261225."
    assert calls == ["prepare", "install"]


def test_no_release_installs_nothing_even_forced(monkeypatch):
    calls = _fake_release(monkeypatch, "")
    assert S.update_now("r", "20261224", force=True) == "No release was found."
    assert calls == []


def test_one_shot_arguments_are_not_passed_to_the_restarted_copy(monkeypatch):
    monkeypatch.setattr(S, "frozen", lambda: True)
    monkeypatch.setattr(S.sys, "argv", ["edld", "--mode", "gui", "--reset-player-data",
                                        "--force-update"])
    S.restart_on_exit(Path("/opt/edld"))
    try:
        assert S._restart == ["/opt/edld", "--mode", "gui"]
    finally:
        S._restart.clear()


def test_from_source_the_script_is_started_again(monkeypatch, tmp_path):
    script = tmp_path / "edld.py"
    script.write_text("")
    monkeypatch.setattr(S, "frozen", lambda: False)
    monkeypatch.setattr(S.sys, "argv", [str(script), "--debug"])
    S.restart_on_exit()
    try:
        assert S._restart[1:] == [str(script.resolve()), "--debug"]
    finally:
        S._restart.clear()


def test_a_forced_update_reinstalls_a_rebuild_of_the_same_version(install_dir, monkeypatch):
    # A second release on the same day keeps the version and replaces the files.
    key, info, opener = _release("20261225", b"rebuilt program")
    monkeypatch.setattr(S, "TRUSTED_KEYS", (key,))
    monkeypatch.setattr(S, "release_info", lambda repo: info)
    real = S.prepare
    monkeypatch.setattr(S, "prepare", lambda i, progress=None: real(i, progress, opener=opener))
    assert S.update_now("r", "20261225") == "EDLD v20261225 is the latest."
    assert install_dir.read_bytes() == b"old program"
    assert S.update_now("r", "20261225", force=True) == "Reinstalled v20261225."
    assert install_dir.read_bytes() == b"rebuilt program"


def test_a_forced_update_installs_the_latest_even_when_it_is_older(install_dir, monkeypatch):
    key, info, opener = _release("20261224", b"latest program")
    monkeypatch.setattr(S, "TRUSTED_KEYS", (key,))
    monkeypatch.setattr(S, "release_info", lambda repo: info)
    real = S.prepare
    monkeypatch.setattr(S, "prepare", lambda i, progress=None: real(i, progress, opener=opener))
    assert S.update_now("r", "20261225", force=True) == "Updated to v20261224."
    assert install_dir.read_bytes() == b"latest program"


def test_the_force_update_dialog_reinstalls_this_version(monkeypatch):
    import os
    import time
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from gui.update_dialog import UpdateDialog
    QApplication.instance() or QApplication([])
    calls = []
    monkeypatch.setattr(S, "blocked", lambda: "")
    monkeypatch.setattr(S, "release_info", lambda repo: {"version": "20261225", "notes": "",
                                                         "assets": {}})
    monkeypatch.setattr(S, "prepare", lambda info, progress=None: calls.append("prepare") or "st")
    monkeypatch.setattr(S, "install", lambda staged: calls.append("install") or Path("EDLD"))
    monkeypatch.setattr(S, "restart_on_exit", lambda program: calls.append(("restart", program)))
    closed = []
    dlg = UpdateDialog(None, "r", "20261225", None, force=True,
                       on_installed=lambda: closed.append(1))

    def wait(cond):
        end = time.monotonic() + 5
        while not cond() and time.monotonic() < end:
            QApplication.processEvents()
            time.sleep(0.01)
        assert cond()
    wait(dlg._go.isEnabled)
    dlg._start()
    wait(lambda: closed)
    assert calls == ["prepare", "install", ("restart", Path("EDLD"))]
