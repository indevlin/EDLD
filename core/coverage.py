"""core/coverage.py — The ground driven over in the SRV, per body.

Every SRV fix stamps a disc of SCAN_RADIUS_M onto a bitmap of CELL_M cells
around an anchor, the first fix of that map. The discs run together into the
ground that has been within scanner range of the SRV. It is not the ground the
game confirms was scanned: nothing it writes says so.

SCAN_RADIUS_M is the commonly reported figure for the SRV's scanner, not a
published one.

A map reaches REACH_M from its anchor. Coming back to a body within that, the
same map continues; further away, a new one starts.

Maps live in ``coverage.db`` beside ``mining.db``, the bitmap zlib-packed.
"""

from __future__ import annotations

import math
import sqlite3
import threading
import time
import zlib
from pathlib import Path
from typing import Optional

from core import map_scene as M
from core.rig_plan import local_frame

SCAN_RADIUS_M = 2000.0
CELL_M = 50.0
REACH_M = 10_000.0
SIZE = int(2 * REACH_M / CELL_M)             # 400 cells across

#: A disc is stamped every this many metres driven.
STAMP_M = 200.0

#: Sweep circles round a chosen centre: driving a circle of radius r covers
#: r - SCAN_RADIUS_M to r + SCAN_RADIUS_M. Each circle after the first overlaps
#: the one before by this share of a band, for ground the scanner reaches badly.
SWEEP_OVERLAP = 0.125
SWEEP_WITHOUT_BORDER = 2


def sweep_radii(border_m: Optional[float] = None, scan_m: float = SCAN_RADIUS_M,
                overlap: float = SWEEP_OVERLAP) -> list[float]:
    """Circles to drive round a centre, inside out. Without a border, two; with
    one, enough that the last reaches it."""
    step = 2 * scan_m * (1.0 - overlap)
    radii = [scan_m]
    if not border_m:
        while len(radii) < SWEEP_WITHOUT_BORDER:
            radii.append(radii[-1] + step)
        return radii
    while radii[-1] + scan_m < border_m and len(radii) < 12:
        radii.append(radii[-1] + step)
    return radii


class CoverageMap:
    """One body's covered ground around one anchor."""

    def __init__(self, system_address: int, body_id: int, body_name: str,
                 radius_m: float, anchor: tuple[float, float],
                 cells: Optional[bytearray] = None, map_id: Optional[int] = None) -> None:
        self.system_address = int(system_address)
        self.body_id = int(body_id)
        self.body_name = body_name or ""
        self.radius = float(radius_m)
        self.anchor = (float(anchor[0]), float(anchor[1]))
        self.cells = cells if cells is not None else bytearray(SIZE * SIZE)
        self.id = map_id
        self.centre: Optional[tuple[float, float]] = None
        self.border_m: Optional[float] = None
        self.dirty = False
        self._last: Optional[tuple[float, float]] = None
        self._to_xy, self._to_ll = local_frame(*self.anchor, self.radius)

    def xy(self, lat: float, lon: float) -> tuple[float, float]:
        return self._to_xy(lat, lon)

    def ll(self, x: float, y: float) -> tuple[float, float]:
        return self._to_ll(x, y)

    def reaches(self, lat: float, lon: float) -> bool:
        x, y = self.xy(lat, lon)
        return max(abs(x), abs(y)) <= REACH_M - SCAN_RADIUS_M

    def _cell(self, x: float, y: float) -> tuple[int, int]:
        """(col, row) of a point; row 0 the northernmost."""
        return int((x + REACH_M) // CELL_M), int((REACH_M - y) // CELL_M)

    def stamp(self, lat: float, lon: float, force: bool = False) -> bool:
        """A fix. Stamps a disc when STAMP_M from the last one. True when it did."""
        x, y = self.xy(lat, lon)
        if not force and self._last is not None and \
                math.hypot(x - self._last[0], y - self._last[1]) < STAMP_M:
            return False
        self._last = (x, y)
        rc = SCAN_RADIUS_M / CELL_M
        cx, cy = (x + REACH_M) / CELL_M, (REACH_M - y) / CELL_M
        for row in range(max(0, int(cy - rc)), min(SIZE, int(cy + rc) + 1)):
            dy = row + 0.5 - cy
            if abs(dy) > rc:
                continue
            half = math.sqrt(rc * rc - dy * dy)
            c0 = max(0, int(math.ceil(cx - half - 0.5)))
            c1 = min(SIZE, int(math.floor(cx + half - 0.5)) + 1)
            if c1 > c0:
                self.cells[row * SIZE + c0: row * SIZE + c1] = b"\x01" * (c1 - c0)
        self.dirty = True
        return True

    def covered(self, lat: float, lon: float) -> bool:
        c, r = self._cell(*self.xy(lat, lon))
        return 0 <= c < SIZE and 0 <= r < SIZE and bool(self.cells[r * SIZE + c])

    def covered_m2(self) -> float:
        return self.cells.count(1) * CELL_M * CELL_M

    def crop(self, cx: float, cy: float, half: float, cell: float) -> dict:
        """The covered ground in a view centred on (cx, cy) metres from the
        anchor, ``half`` to each edge, at ``cell`` metres a cell. Each output
        cell takes the anchor-map cell under its centre."""
        n = max(1, int(round(2 * half / cell)))
        cell = 2 * half / n
        rows = []
        for r in range(n):
            y = cy + half - (r + 0.5) * cell
            sr = int((REACH_M - y) // CELL_M)
            line = []
            for c in range(n):
                x = cx - half + (c + 0.5) * cell
                sc = int((x + REACH_M) // CELL_M)
                line.append(1 if 0 <= sr < SIZE and 0 <= sc < SIZE
                            and self.cells[sr * SIZE + sc] else 0)
            rows.append(M.rle_row(line))
        return {"cell": round(cell, 3), "x0": -half, "y0": half, "cols": n, "rows": n,
                "rle": rows}


class CoverageStore:
    """Coverage maps on disk."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None

    def _db(self) -> sqlite3.Connection:
        with self._lock:
            if self._conn is None:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                c = sqlite3.connect(str(self._path), check_same_thread=False)
                c.row_factory = sqlite3.Row
                c.execute("PRAGMA journal_mode=WAL")
                c.execute(
                    "CREATE TABLE IF NOT EXISTS maps ("
                    " id INTEGER PRIMARY KEY AUTOINCREMENT,"
                    " system_address INTEGER NOT NULL, body_id INTEGER NOT NULL,"
                    " body_name TEXT NOT NULL DEFAULT '', radius_m REAL NOT NULL,"
                    " anchor_lat REAL NOT NULL, anchor_lon REAL NOT NULL,"
                    " cell_m REAL NOT NULL, size INTEGER NOT NULL, mask BLOB NOT NULL,"
                    " centre_lat REAL, centre_lon REAL, border_m REAL,"
                    " updated_at REAL NOT NULL)")
                c.execute("CREATE INDEX IF NOT EXISTS idx_maps_body "
                          "ON maps(system_address, body_id)")
                c.commit()
                self._conn = c
            return self._conn

    def maps_on(self, system_address: int, body_id: int) -> list[CoverageMap]:
        with self._lock:
            rows = self._db().execute(
                "SELECT * FROM maps WHERE system_address=? AND body_id=? "
                "ORDER BY updated_at DESC", (int(system_address), int(body_id))).fetchall()
        out = []
        for r in rows:
            if int(r["size"]) != SIZE or float(r["cell_m"]) != CELL_M:
                continue
            m = CoverageMap(r["system_address"], r["body_id"], r["body_name"], r["radius_m"],
                            (r["anchor_lat"], r["anchor_lon"]),
                            bytearray(zlib.decompress(r["mask"])), r["id"])
            if r["centre_lat"] is not None:
                m.centre = (r["centre_lat"], r["centre_lon"])
            m.border_m = r["border_m"]
            out.append(m)
        return out

    def near(self, system_address: int, body_id: int, lat: float, lon: float
             ) -> Optional[CoverageMap]:
        """The map on this body that reaches (lat, lon), nearest anchor first."""
        best, best_d = None, None
        for m in self.maps_on(system_address, body_id):
            if not m.reaches(lat, lon):
                continue
            x, y = m.xy(lat, lon)
            d = math.hypot(x, y)
            if best_d is None or d < best_d:
                best, best_d = m, d
        return best

    def save(self, m: CoverageMap) -> None:
        blob = zlib.compress(bytes(m.cells), 6)
        c = m.centre or (None, None)
        with self._lock:
            db = self._db()
            if m.id is None:
                cur = db.execute(
                    "INSERT INTO maps(system_address, body_id, body_name, radius_m,"
                    " anchor_lat, anchor_lon, cell_m, size, mask, centre_lat, centre_lon,"
                    " border_m, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (m.system_address, m.body_id, m.body_name, m.radius, m.anchor[0],
                     m.anchor[1], CELL_M, SIZE, blob, c[0], c[1], m.border_m, time.time()))
                m.id = cur.lastrowid
            else:
                db.execute(
                    "UPDATE maps SET body_name=?, mask=?, centre_lat=?, centre_lon=?,"
                    " border_m=?, updated_at=? WHERE id=?",
                    (m.body_name, blob, c[0], c[1], m.border_m, time.time(), m.id))
            db.commit()
        m.dirty = False

    def counts(self) -> dict:
        with self._lock:
            r = self._db().execute("SELECT COUNT(*) AS n, COUNT(DISTINCT system_address"
                                   " || ':' || body_id) AS b FROM maps").fetchone()
        return {"maps": int(r["n"]), "bodies": int(r["b"])}


_store: Optional[CoverageStore] = None
_store_lock = threading.Lock()


def get_store() -> CoverageStore:
    global _store
    with _store_lock:
        if _store is None:
            from core.state import shared_data_dir
            _store = CoverageStore(shared_data_dir() / "coverage.db")
        return _store
