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

    names(config)                    the profiles, in file order
    last(config)                     the last one switched to, or ""
    create(path, name, source)       new: empty, a copy of a profile, or the globals
    delete(path, name)
    set_last(path, name)
    switch(name)                     remember it and restart into it
"""
from __future__ import annotations

import copy
import re
from pathlib import Path

DEFAULT = "Default"
#: [Profiles] Last: the profile switched to last, DEFAULT for none.
SECTION = "Profiles"
#: source for create(): the global settings, rather than a profile.
GLOBAL = ""

_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,31}$")


def _globals() -> frozenset[str]:
    from core.config import STANDARD_SECTIONS
    return STANDARD_SECTIONS | {SECTION}


def is_profile(name: str, value) -> bool:
    if not isinstance(value, dict) or name in _globals():
        return False
    return not value or any(isinstance(v, dict) for v in value.values())


def names(config: dict) -> list[str]:
    return [k for k, v in (config or {}).items() if is_profile(k, v)]


def last(config: dict) -> str:
    v = str(((config or {}).get(SECTION) or {}).get("Last") or "")
    return v if v == DEFAULT or v in names(config) else ""


def valid_name(config: dict, name: str) -> str:
    """Why a new profile cannot be called ``name``, or ""."""
    name = (name or "").strip()
    if not _NAME.match(name):
        return "Use 1–32 letters, digits, spaces, - or _, starting with a letter or digit."
    if name == DEFAULT or name in _globals() or name in (config or {}):
        return f"{name!r} is taken."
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
    name = (name or "").strip()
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


def delete(path: Path, name: str, active: str | None = None) -> tuple[bool, str]:
    config = _read(path)
    if name not in names(config):
        return False, f"No profile {name!r}."
    if name == (active or ""):
        return False, "Switch to another profile before deleting this one."
    del config[name]
    if ((config.get(SECTION) or {}).get("Last")) == name:
        config[SECTION]["Last"] = DEFAULT
    _write(path, config)
    return True, f"Profile {name} deleted."


def set_last(path: Path, name: str) -> None:
    config = _read(path)
    config.setdefault(SECTION, {})["Last"] = name or DEFAULT
    _write(path, config)


def choose(config: dict, asked: str | None, commander: str = "") -> tuple[str | None, str]:
    """(profile to start in, why): -p, else the last switched to, else the
    commander's name, else none."""
    if asked:
        return asked, ""
    was = last(config)
    if was == DEFAULT:
        return None, " (last used)"
    if was:
        return was, " (last used)"
    if commander and commander in names(config):
        return commander, " (auto)"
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
