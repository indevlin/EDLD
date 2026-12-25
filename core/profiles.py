"""core/profiles.py — commander profiles in config.toml.

A profile is a table of its own holding only what differs from the global
settings, section by section:

    [EDP1]
    Settings.JournalFolder = "D:/Journals/EDP1"
    Inara.ApiKey = "…"

EDLD starts in the profile named with -p, else the last one switched to
([Profiles] Last), else the one named after the commander, else none
("Default": the global settings alone). Switching restarts EDLD: the journal
folder, the paired-device identity and every component's settings are read
once, at start.

Names are matched without regard to spaces or case: "Merrick Calbruin",
"MerrickCalbruin" and "merrick calbruin" are one profile, and only one of them
may exist. Each profile's paired devices are kept in
``<data dir>/server/<name without spaces>/``.

    names(config)                    the profiles, in file order
    find(config, name)               the profile ``name`` means, or ""
    last(config)                     the last one switched to, or ""
    create(path, name, source)       new: empty, a copy of a profile, or the globals
    rename(path, old, new, data_dir, active)
    delete(path, name, active, data_dir)
    apply_pending(path, data_dir)    a rename of the running profile, at the next start
    server_dir(data_dir, profile)    where a profile keeps its paired devices
    set_last(path, name)
    switch(name)                     remember it and restart into it
"""
from __future__ import annotations

import copy
import re
import shutil
from pathlib import Path

DEFAULT = "Default"
#: [Profiles] Last: the profile switched to last, DEFAULT for none.
SECTION = "Profiles"
#: source for create(): the global settings, rather than a profile.
GLOBAL = ""

_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,31}$")


#: Global sections read outside STANDARD_SECTIONS: by name, or as a
#: component's SETTINGS_SECTION. Never a profile, even when empty.
_MORE_GLOBALS = frozenset({
    "Colonisation", "SessionMgmt", "Automation", "Backups", "Callouts", "EDCMDR",
    "EDSMGaps", "Navigation", "Updates",
})


def _globals() -> frozenset[str]:
    from core.config import STANDARD_SECTIONS
    return STANDARD_SECTIONS | _MORE_GLOBALS | {SECTION}


def is_profile(name: str, value) -> bool:
    if not isinstance(value, dict) or name in _globals():
        return False
    return not value or any(isinstance(v, dict) for v in value.values())


def names(config: dict) -> list[str]:
    return [k for k, v in (config or {}).items() if is_profile(k, v)]


def tidy(name: str) -> str:
    """``name`` with its spaces trimmed and runs of them made one."""
    return " ".join(str(name or "").split())


def key_of(name: str) -> str:
    """What two names must share to be one profile: no spaces, any case."""
    return "".join(str(name or "").split()).casefold()


def find(config: dict, name: str | None) -> str:
    """The profile ``name`` means, as config.toml spells it, or ""."""
    k = key_of(name or "")
    if not k:
        return ""
    if k == key_of(DEFAULT):
        return DEFAULT
    return next((n for n in names(config) if key_of(n) == k), "")


def last(config: dict) -> str:
    v = str(((config or {}).get(SECTION) or {}).get("Last") or "")
    return find(config, v)


def valid_name(config: dict, name: str, renaming: str = "") -> str:
    """Why a profile cannot be called ``name``, or "". ``renaming`` is the
    profile being renamed, which ``name`` may match."""
    name = tidy(name)
    if not _NAME.match(name):
        return "Use 1–32 letters, digits, spaces, - or _, starting with a letter or digit."
    k = key_of(name)
    taken = find(config, name)
    if (k in {key_of(g) for g in _globals()} or taken == DEFAULT
            or (taken and taken != renaming)
            or any(key_of(n) == k for n in (config or {}) if n not in names(config))):
        return f"{taken or name!r} is taken."
    return ""


def folder(name: str | None) -> str:
    """The directory name for profile ``name``: no spaces; "default" for none."""
    n = "".join(str(name or "").split())
    return n if n and n != DEFAULT else "default"


def server_dir(data_dir: Path, profile: str | None) -> Path:
    """Where ``profile`` keeps its server identity and paired devices."""
    return Path(data_dir) / "server" / folder(profile)


def _move_dir(data_dir: Path | None, old: str, new: str) -> str:
    """Move ``old``'s server directory to ``new``'s; returns a note, or ""."""
    if data_dir is None:
        return ""
    src, dst = server_dir(data_dir, old), server_dir(data_dir, new)
    if src == dst or not src.exists():
        return ""
    if dst.exists() and src.resolve() != dst.resolve():
        raise FileExistsError(f"{dst} already exists")
    tmp = src.with_name(src.name + ".renaming")
    src.rename(tmp)
    tmp.rename(dst)
    return ""


def global_overrides(config: dict) -> dict:
    """Every global section with settings in it, as a profile's sections."""
    out = {}
    for k, v in (config or {}).items():
        if k == SECTION or not isinstance(v, dict) or is_profile(k, v):
            continue
        scalars = {kk: copy.deepcopy(vv) for kk, vv in v.items() if not isinstance(vv, dict)}
        if scalars:
            out[k] = scalars
    return out


def _read(path: Path) -> dict:
    import tomllib
    with open(path, "rb") as fh:
        return tomllib.load(fh)


def _write(path: Path, config: dict) -> None:
    from core.config import config_to_toml
    tmp = Path(path).with_suffix(".toml.part")
    tmp.write_text(config_to_toml(config), encoding="utf-8")
    tmp.replace(path)


def create(path: Path, name: str, source: str | None = None) -> tuple[bool, str]:
    """A new profile: empty (source None), a copy of profile ``source``, or a
    copy of the global settings (source GLOBAL)."""
    config = _read(path)
    name = tidy(name)
    why = valid_name(config, name)
    if why:
        return False, why
    if source is None:
        body: dict = {}
    elif source == GLOBAL or source == DEFAULT:
        body = global_overrides(config)
    elif source in names(config):
        body = copy.deepcopy(config[source])
    else:
        return False, f"No profile {source!r}."
    # An empty profile still has to read back as one.
    config[name] = body or {"Settings": {}}
    _write(path, config)
    what = ("an empty profile" if source is None else
            "a copy of the global settings" if source in (GLOBAL, DEFAULT) else
            f"a copy of {source}")
    return True, f"Profile {name} created as {what}."


def delete(path: Path, name: str, active: str | None = None,
           data_dir: Path | None = None) -> tuple[bool, str]:
    """Remove a profile's settings and, given ``data_dir``, its paired devices."""
    config = _read(path)
    name = find(config, name)
    if not name or name == DEFAULT:
        return False, "No such profile."
    if key_of(name) == key_of(active or ""):
        return False, "Switch to another profile before deleting this one."
    del config[name]
    if key_of((config.get(SECTION) or {}).get("Last")) == key_of(name):
        config[SECTION]["Last"] = DEFAULT
    _write(path, config)
    if data_dir is not None:
        d = server_dir(data_dir, name)
        if d.is_dir() and folder(name) != "default":
            shutil.rmtree(d, ignore_errors=True)
    return True, f"Profile {name} deleted."


def _rename_now(config: dict, old: str, new: str) -> dict:
    """``config`` with table ``old`` called ``new``, in its place."""
    out = {(new if k == old else k): v for k, v in config.items()}
    sec = out.get(SECTION)
    if isinstance(sec, dict) and key_of(sec.get("Last")) == key_of(old):
        sec["Last"] = new
    return out


def rename(path: Path, old: str, new: str, data_dir: Path | None = None,
           active: str | None = None) -> tuple[bool, str]:
    """Call profile ``old`` ``new``: its table in config.toml and its server
    directory. The running profile is renamed at the next start; switch()
    after this restarts into it."""
    config = _read(path)
    was = find(config, old)
    if not was or was == DEFAULT:
        return False, "Default is the global settings; it has no name to change."
    new = tidy(new)
    why = valid_name(config, new, renaming=was)
    if why:
        return False, why
    if new == was:
        return False, f"It is already called {was}."
    if key_of(was) == key_of(active or ""):
        sec = config.setdefault(SECTION, {})
        sec["RenameFrom"], sec["RenameTo"] = was, new
        sec["Last"] = new
        _write(path, config)
        return True, f"{was} will be {new} once EDLD restarts."
    try:
        _move_dir(data_dir, was, new)
    except OSError as e:
        return False, f"Could not move its paired devices: {e}"
    _write(path, _rename_now(config, was, new))
    return True, f"Profile {was} renamed {new}."


def apply_pending(path: Path, data_dir: Path | None = None) -> str:
    """Finish a rename of the profile that was running; returns a note, or ""."""
    try:
        config = _read(path)
    except Exception:
        return ""
    sec = config.get(SECTION) or {}
    old, new = str(sec.get("RenameFrom") or ""), str(sec.get("RenameTo") or "")
    if not old and not new:
        return ""
    sec.pop("RenameFrom", None)
    sec.pop("RenameTo", None)
    was = find(config, old)
    note = ""
    if was and was != DEFAULT and not valid_name(config, new, renaming=was):
        try:
            _move_dir(data_dir, was, new)
            config = _rename_now(config, was, new)
            note = f"profile {was} renamed {new}"
        except OSError as e:
            if key_of(sec.get("Last")) == key_of(new):
                sec["Last"] = was
            note = f"profile {was} not renamed {new}: {e}"
    elif key_of(sec.get("Last")) == key_of(new):
        sec["Last"] = was or DEFAULT
    _write(path, config)
    return note


def set_last(path: Path, name: str) -> None:
    config = _read(path)
    config.setdefault(SECTION, {})["Last"] = name or DEFAULT
    _write(path, config)


def choose(config: dict, asked: str | None, commander: str = "") -> tuple[str | None, str]:
    """(profile to start in, why): -p, else the last switched to, else the
    commander's name, else none."""
    if asked:
        got = find(config, asked)
        return (None, "") if got == DEFAULT else (got or asked, "")
    was = last(config)
    if was == DEFAULT:
        return None, " (last used)"
    if was:
        return was, " (last used)"
    mine = find(config, commander) if commander else ""
    if mine and mine != DEFAULT:
        return mine, " (auto)"
    return None, ""


#: Arguments naming a profile, dropped when restarting into another.
_PROFILE_ARGS = ("-p", "--config_profile")


def restart_args(argv: list[str]) -> list[str]:
    """``argv`` without any profile argument, so [Profiles] Last decides."""
    out, skip = [], False
    for a in argv:
        if skip:
            skip = False
            continue
        if a in _PROFILE_ARGS:
            skip = True
            continue
        if any(a.startswith(p + "=") for p in _PROFILE_ARGS):
            continue
        out.append(a)
    return out


def switch(path: Path, name: str) -> None:
    """Remember ``name`` and restart into it once this EDLD exits."""
    import sys
    from core import selfupdate
    set_last(path, name)
    argv = sys.argv[:]
    sys.argv[1:] = restart_args(argv[1:])
    selfupdate.restart_on_exit()
