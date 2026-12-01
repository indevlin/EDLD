"""core/history_checkpoint.py — carry a history reader on from where it left off.

    ck = Checkpoint(journal_dir, "holdings", sources=(__file__,))
    idx = index_for(journal_dir)
    files, sizes = idx.files(), idx.file_stats()
    state, done = ck.load(files, sizes)          # (None, []) to start over
    live = files[-1]
    snap = None
    for name, ev in idx.events(WANTED, files=files[len(done):]):
        if snap is None and name == live:
            snap = ck.snapshot(acc)              # before the live journal
        ...
    ck.save(files[:-1], sizes, snap if snap is not None else ck.snapshot(acc))

What is kept is the reader's state after every journal but the newest: the
one the game may still be writing is always read again. A checkpoint is used
only when the journals it covers are the first ones now, each at the size and
time it had, and its key matches: the reader's name and version, EDLD's
version, and the source of the files that work the state out, so a change to
how the state is reached starts the reader over. Kept as JSON beside the
journal index; sets, tuples and dicts with keys other than strings are tagged
so they come back as they were.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Iterable


def _encode(v):
    if isinstance(v, dict):
        if all(isinstance(k, str) for k in v):
            return {"d": {k: _encode(x) for k, x in v.items()}}
        return {"m": [[_encode(k), _encode(x)] for k, x in v.items()]}
    if isinstance(v, set):
        return {"s": [_encode(x) for x in v]}
    if isinstance(v, tuple):
        return {"t": [_encode(x) for x in v]}
    if isinstance(v, list):
        return {"l": [_encode(x) for x in v]}
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    raise TypeError(f"not kept in a checkpoint: {type(v).__name__}")


def _decode(v):
    if not isinstance(v, dict):
        return v
    (tag, body), = v.items()
    if tag == "d":
        return {k: _decode(x) for k, x in body.items()}
    if tag == "m":
        return {_decode(k): _decode(x) for k, x in body}
    if tag == "s":
        return {_decode(x) for x in body}
    if tag == "t":
        return tuple(_decode(x) for x in body)
    if tag == "l":
        return [_decode(x) for x in body]
    raise ValueError(f"unknown tag {tag!r}")


def encode(state: dict) -> str:
    return json.dumps(_encode(state), separators=(",", ":"))


def decode(text: str) -> dict:
    return _decode(json.loads(text))


def default_path(journal_dir, name: str) -> Path | None:
    """Beside the journal index; None when the index is kept in memory."""
    if os.environ.get("EDLD_JOURNAL_INDEX") == "memory":
        return None
    from core.journal_index import default_db_path
    db = default_db_path(journal_dir)
    return db.with_name(db.name.replace("journal-index-", f"checkpoint-{name}-")
                        .replace(".sqlite3", ".json"))


class Checkpoint:
    def __init__(self, journal_dir, name: str, sources: Iterable[str] = (),
                 version: int = 1, path: Path | str | None = "default"):
        self.name = name
        self.path = default_path(journal_dir, name) if path == "default" else (
            Path(path) if path else None)
        self.key = self._key(name, version, sources)

    @staticmethod
    def _key(name: str, version: int, sources: Iterable[str]) -> str:
        from core.state import VERSION
        h = hashlib.sha1(f"{name}:{version}:{VERSION}".encode())
        for f in sources:
            try:
                h.update(Path(f).read_bytes())
            except OSError:
                pass          # a frozen build has no sources; its version decides
        return h.hexdigest()

    @staticmethod
    def snapshot(state: dict) -> dict:
        return copy.deepcopy(state)

    def load(self, files: list[str], sizes: dict) -> tuple[dict | None, list[str]]:
        """(state, the journals it covers) to carry on from, or (None, [])."""
        if self.path is None:
            return None, []
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if saved.get("key") != self.key:
                return None, []
            done = [(n, tuple(s)) for n, s in saved["files"]]
            names = [n for n, _s in done]
            if (len(names) >= len(files) or files[:len(names)] != names
                    or any(tuple(sizes.get(n, ())) != s for n, s in done)):
                return None, []
            return _decode(saved["state"]), names
        except Exception:
            return None, []

    def save(self, files: list[str], sizes: dict, state: dict) -> bool:
        """Keep ``state`` as covering ``files``; False when it could not be."""
        if self.path is None:
            return False
        tmp = self.path.with_suffix(".part")
        try:
            body = {"key": self.key,
                    "files": [[n, list(sizes.get(n, (0, 0)))] for n in files],
                    "state": _encode(state)}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(body, separators=(",", ":")), encoding="utf-8")
            os.replace(tmp, self.path)
            return True
        except Exception as exc:
            try:
                os.remove(tmp)
            except OSError:
                pass
            try:
                from core import debug
                debug.log(f"checkpoint {self.name} not saved: {exc}", level="WARNING")
            except Exception:
                pass
            return False
