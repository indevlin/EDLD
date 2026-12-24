"""core/player_reset.py — Reset player data: move what EDLD built from the
journals aside so the next start reads every journal again.

Configuration, window layouts, CAPI caches, user-entered data and the
send state of the upload services stay. Moved files go to
``reset-backups/<stamp>/`` under the data root, keeping their paths.

A reset asked for from a running EDLD is left as a marker and done at the
next start, before anything opens the files.
"""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

MARKER = "reset-player-data.pending"
BACKUPS = "reset-backups"

CONFIRM = ("EDLD starts again and reads every journal from the beginning. "
           "What it built from them is set aside first; the configuration, "
           "window layouts, plans, builds and upload records stay.\n\n"
           "The first start after this takes longer.")

# Cache files rebuilt from the journals.
CACHE_GLOBS = ("journal-index-*", "checkpoint-*", "journal-history-*")

# Per-commander files rebuilt from the journals.
CMDR_FILES = ("last_session.pickle",)
CMDR_DATA_FILES = (
    "assets.json", "cargo.json", "cargo.cargo.json",
    "cargo.commodities.md", "cargo.commodities.html",
    "colonisation.json", "combat_zones.zones.json", "community_goals.json",
    "discoveries.ledger.json", "dossier.json", "mining.ringstats.json",
    "missions.json", "navigation.json", "navigation.route.json",
    "ship_health.json",
)
CMDR_DIRS = ("dossier",)

# Keys carried over from a moved file: values the user set by hand.
KEEP_KEYS = {"colonisation.json": ("cleared",)}


def _root() -> Path:
    from core.state import EDLD_DATA_DIR
    return EDLD_DATA_DIR


def request(root: Path | None = None) -> Path:
    """Leave the marker for the next start."""
    path = (root or _root()) / MARKER
    path.write_text(datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
    return path


def pending(root: Path | None = None) -> bool:
    return ((root or _root()) / MARKER).exists()


def targets(root: Path | None = None) -> list[Path]:
    """Every file and folder a reset moves."""
    root = root or _root()
    out: list[Path] = []
    cache = root / "cache"
    if cache.is_dir():
        for pattern in CACHE_GLOBS:
            out += sorted(cache.glob(pattern))
    cmdrs = root / "commanders"
    if cmdrs.is_dir():
        for cmdr in sorted(p for p in cmdrs.iterdir() if p.is_dir()):
            out += [cmdr / n for n in CMDR_FILES if (cmdr / n).exists()]
            out += [cmdr / n for n in CMDR_DIRS if (cmdr / n).is_dir()]
            data = cmdr / "data"
            out += [data / n for n in CMDR_DATA_FILES if (data / n).exists()]
    return out


def _keep(src: Path, dst: Path) -> None:
    keys = KEEP_KEYS.get(src.name)
    if not keys:
        return
    try:
        old = json.loads(dst.read_text(encoding="utf-8"))
    except Exception:
        return
    kept = {k: old[k] for k in keys if isinstance(old, dict) and old.get(k)}
    if kept:
        src.write_text(json.dumps(kept, indent=2), encoding="utf-8")


def _forget_imports(root: Path) -> int:
    """Empty the body catalog's list of imported journals. Its writes are
    upserts, so importing again adds nothing twice."""
    db = root / "explo.db"
    if not db.exists():
        return 0
    try:
        con = sqlite3.connect(str(db))
        try:
            n = con.execute("DELETE FROM journals").rowcount
            con.commit()
            return max(n, 0)
        finally:
            con.close()
    except sqlite3.Error:
        return 0


def reset(root: Path | None = None) -> dict:
    """Move the journal-built data aside. Returns ``{backup, moved, journals}``."""
    root = root or _root()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = root / BACKUPS / stamp
    moved: list[str] = []
    for src in targets(root):
        rel = src.relative_to(root)
        dst = backup / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(src), str(dst))
        except OSError:
            continue
        moved.append(str(rel))
        _keep(src, dst)
    journals = _forget_imports(root)
    try:
        (root / MARKER).unlink()
    except FileNotFoundError:
        pass
    return {"backup": backup if moved else None, "moved": moved, "journals": journals}


def run_pending(root: Path | None = None) -> dict | None:
    """At start: reset when a running EDLD asked for one."""
    return reset(root) if pending(root) else None


def describe(result: dict) -> str:
    n = len(result["moved"])
    if not n and not result["journals"]:
        return "Player data reset: nothing to move; every journal will be read."
    where = f" Moved to {result['backup']}." if result["backup"] else ""
    return f"Player data reset: {n} item(s) set aside; every journal will be read.{where}"
