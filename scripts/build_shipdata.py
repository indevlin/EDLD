#!/usr/bin/env python3
"""scripts/build_shipdata.py — data/shipdata.sqlite from a reference copy of eddb.js: hulls and their
slots, modules, blueprints with what each grade costs, experimental effects and materials.

    python3 scripts/build_shipdata.py [SOURCE] [OUT]

SOURCE is a path or URL (default https://edsy.org/eddb.js); OUT defaults to data/shipdata.sqlite.
Needs node to read the file. Rows are written in a fixed order, so the same source gives the same file.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://edsy.org/eddb.js"
UA = "Mozilla/5.0 (X11; Linux x86_64) build_shipdata"
LICENSE = "CC BY-NC 4.0, (c) taleden; game data (c) Frontier Developments plc"

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE ships (id INTEGER PRIMARY KEY, fdname TEXT NOT NULL, name TEXT NOT NULL,
                    slots TEXT NOT NULL, slotnames TEXT NOT NULL);
CREATE TABLE modules (id INTEGER NOT NULL, ship INTEGER NOT NULL, fdname TEXT NOT NULL,
                      mtype TEXT, class INTEGER, rating TEXT, name TEXT, mount TEXT,
                      PRIMARY KEY (id, ship));
CREATE TABLE mtypes (key TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE mtype_blueprints (mtype TEXT NOT NULL, pos INTEGER NOT NULL,
                               blueprint TEXT NOT NULL, PRIMARY KEY (mtype, pos));
CREATE TABLE mtype_effects (mtype TEXT NOT NULL, pos INTEGER NOT NULL,
                            effect TEXT NOT NULL, PRIMARY KEY (mtype, pos));
CREATE TABLE blueprints (key TEXT PRIMARY KEY, fdname TEXT NOT NULL, name TEXT NOT NULL,
                         maxgrade INTEGER NOT NULL);
CREATE TABLE blueprint_mats (blueprint TEXT NOT NULL, grade INTEGER NOT NULL,
                             material TEXT NOT NULL, count INTEGER NOT NULL,
                             PRIMARY KEY (blueprint, grade, material));
CREATE TABLE effects (key TEXT PRIMARY KEY, fdname TEXT NOT NULL, name TEXT NOT NULL);
CREATE TABLE effect_mats (effect TEXT NOT NULL, material TEXT NOT NULL,
                          count INTEGER NOT NULL, PRIMARY KEY (effect, material));
CREATE TABLE materials (key TEXT PRIMARY KEY, fdname TEXT NOT NULL, name TEXT NOT NULL,
                        kind TEXT NOT NULL, grp INTEGER NOT NULL, grade INTEGER NOT NULL);
"""

# Evaluates the file and prints the tables this needs as JSON.
NODE = r"""
const fs = require('fs'), vm = require('vm');
const ctx = {}; ctx.window = ctx; ctx.self = ctx; vm.createContext(ctx);
const src = fs.readFileSync(process.argv[2], 'utf8').replace(/^\uFEFF/, '');
vm.runInContext(src + '\n;this.db = (typeof eddb !== "undefined") ? eddb : window.eddb;', ctx, { filename: 'eddb.js' });
const d = ctx.db;
if (!d || typeof d !== 'object' || !d.ship || !d.module) { console.error('no eddb object with ship and module tables'); process.exit(2); }
const out = { version: d.version, lastmodified: d.edsy_lastmodified_db, ship: d.ship, module: d.module,
  mtype: d.mtype, blueprint: d.blueprint, expeffect: d.expeffect, material: d.material };
process.stdout.write(JSON.stringify(out, (k, v) => (typeof v === 'number' && !Number.isFinite(v)) ? null : v));
"""


def read(source: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "eddb.js"
        if "://" in source:
            req = urllib.request.Request(source, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
        else:
            data = Path(source).read_bytes()
        head = data[:200].lstrip(b"\xef\xbb\xbf \t\r\n").lower()
        if head.startswith((b"<!doctype", b"<html", b"<")):
            sys.exit(f"build_shipdata: {source} returned a page, not JavaScript:\n"
                     + data[:300].decode("utf-8", "replace"))
        path.write_bytes(data)
        js = Path(tmp) / "dump.js"
        js.write_text(NODE, encoding="utf-8")
        run = subprocess.run(["node", str(js), str(path)], capture_output=True, text=True)
        if run.returncode:
            sys.exit(f"build_shipdata: node could not read {source} ({len(data)} bytes):\n"
                     + run.stderr.strip()[-2000:])
    return json.loads(run.stdout)


def _int(v):
    return int(v) if isinstance(v, (int, float)) else None


def build(d: dict, out: Path) -> str:
    tmp = out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.executescript(SCHEMA)
    q = con.execute
    for sid, s in sorted(d["ship"].items(), key=lambda p: int(p[0])):
        if not isinstance(s, dict) or not s.get("fdname"):
            continue
        q("INSERT INTO ships VALUES (?,?,?,?,?)", (int(sid), s["fdname"], s.get("name") or s["fdname"],
          json.dumps(s.get("slots") or {}, sort_keys=True), json.dumps(s.get("slotnames") or {}, sort_keys=True)))
        for mid, m in sorted((s.get("module") or {}).items(), key=lambda p: int(p[0])):
            if isinstance(m, dict) and m.get("fdname"):
                q("INSERT INTO modules VALUES (?,?,?,?,?,?,?,?)", (int(mid), int(sid), m["fdname"],
                  m.get("mtype") or "cbh", _int(m.get("class")), m.get("rating"), m.get("name"), m.get("mount")))
    for mid, m in sorted(d["module"].items(), key=lambda p: int(p[0])):
        if isinstance(m, dict) and m.get("fdname"):
            q("INSERT INTO modules VALUES (?,?,?,?,?,?,?,?)", (int(mid), 0, m["fdname"], m.get("mtype"),
              _int(m.get("class")), m.get("rating"), m.get("name"), m.get("mount")))
    for key, t in sorted(d["mtype"].items()):
        if not isinstance(t, dict):
            continue
        q("INSERT INTO mtypes VALUES (?,?)", (key, t.get("name") or key))
        for pos, bp in enumerate(t.get("blueprints") or []):
            q("INSERT INTO mtype_blueprints VALUES (?,?,?)", (key, pos, bp))
        for pos, fx in enumerate(t.get("expeffects") or []):
            q("INSERT INTO mtype_effects VALUES (?,?,?)", (key, pos, fx))
    for key, b in sorted(d["blueprint"].items()):
        if not isinstance(b, dict) or not b.get("fdname"):
            continue
        q("INSERT INTO blueprints VALUES (?,?,?,?)", (key, b["fdname"], b.get("name") or key, int(b.get("maxgrade") or 0)))
        for grade, mats in enumerate(b.get("mats") or [], 1):
            for mat, cnt in sorted((mats or {}).items()):
                q("INSERT INTO blueprint_mats VALUES (?,?,?,?)", (key, grade, mat, int(cnt)))
    for key, e in sorted(d["expeffect"].items()):
        if not isinstance(e, dict) or not e.get("fdname"):
            continue
        q("INSERT INTO effects VALUES (?,?,?)", (key, e["fdname"], e.get("name") or key))
        for mat, cnt in sorted((e.get("mats") or {}).items()):
            q("INSERT INTO effect_mats VALUES (?,?,?)", (key, mat, int(cnt)))
    for key, m in sorted(d["material"].items()):
        if isinstance(m, dict) and m.get("fdname"):
            q("INSERT INTO materials VALUES (?,?,?,?,?,?)", (key, m["fdname"], (m.get("name") or key).strip(),
              m.get("mattype") or "", int(m.get("matgrp") or 0), int(m.get("rarity") or 0)))
    digest = tables_digest(con)
    for k, v in (("version", str(d.get("version"))), ("lastmodified", str(d.get("lastmodified"))),
                 ("license", LICENSE), ("tables_sha256", digest)):
        q("INSERT INTO meta VALUES (?,?)", (k, v))
    con.commit()
    con.execute("VACUUM")
    con.close()
    tmp.replace(out)
    return digest


def tables_digest(con: sqlite3.Connection) -> str:
    """sha256 of every table but meta, row by row in key order: equal for equal content."""
    h = hashlib.sha256()
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'meta' ORDER BY name"):
        for row in sorted(con.execute(f"SELECT * FROM {t}"), key=lambda r: json.dumps(r)):
            h.update(json.dumps([t, *row]).encode())
    return h.hexdigest()


def main() -> int:
    source = sys.argv[1] if len(sys.argv) > 1 else SOURCE
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "shipdata.sqlite"
    d = read(source)
    digest = build(d, out)
    print(f"shipdata: {d.get('version')} ({d.get('lastmodified')}) -> {out} [{digest[:12]}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
