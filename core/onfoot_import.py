"""core/onfoot_import.py — EDOMH on-foot wishlists and loadouts as plans.

Takes an EDOMH link (https://link.edomh.nl/… or edomh://wishlist/?…,
edomh://loadout/?…), the JSON such a link holds, or EDOMH's text export of a
wishlist, and returns drafts:

    {"name", "source": "wishlist" | "loadout" | "export",
     "recipes": {recipe: count}, "materials": {name: count},
     "item": {"kind", "base", "cls", "name"} | None,   # a loadout entry's item
     "summary": text}

A wishlist is one draft; a loadout is one draft per suit or weapon in it, so
each can be filed against an owned item. An export sets fixed material totals
with no recipes to count off.
"""
from __future__ import annotations

import base64
import json
import re
import urllib.parse
import zlib

from core.armory import recipe_label

#: EDOMH equipment names → (kind, journal model name, display name).
EQUIPMENT = {
    "MAVERICK": ("suit", "utilitysuit", "Maverick Suit"),
    "DOMINATOR": ("suit", "tacticalsuit", "Dominator Suit"),
    "ARTEMIS": ("suit", "explorationsuit", "Artemis Suit"),
    "KINEMATIC_P15": ("weapon", "wpn_s_pistol_kinetic_sauto", "Karma P-15"),
    "KINEMATIC_AR50": ("weapon", "wpn_m_assaultrifle_kinetic_fauto", "Karma AR-50"),
    "KINEMATIC_C44": ("weapon", "wpn_m_submachinegun_kinetic_fauto", "Karma C-44"),
    "KINEMATIC_L6": ("weapon", "wpn_m_launcher_rocket_sauto", "Karma L-6"),
    "TAKADA_APHELION": ("weapon", "wpn_m_assaultrifle_laser_fauto", "TK Aphelion"),
    "TAKADA_ECLIPSE": ("weapon", "wpn_m_submachinegun_laser_fauto", "TK Eclipse"),
    "TAKADA_ZENITH": ("weapon", "wpn_s_pistol_laser_sauto", "TK Zenith"),
    "MANTICORE_EXECUTIONER": ("weapon", "wpn_m_sniper_plasma_charged", "Manticore Executioner"),
    "MANTICORE_TORMENTOR": ("weapon", "wpn_s_pistol_plasma_charged", "Manticore Tormentor"),
    "MANTICORE_INTIMIDATOR": ("weapon", "wpn_m_shotgun_plasma_doublebarrel",
                              "Manticore Intimidator"),
    "MANTICORE_OPPRESSOR": ("weapon", "wpn_m_assaultrifle_plasma_fauto",
                            "Manticore Oppressor"),
}
_FAMILY = {"utilitysuit": "MAVERICK_SUIT_GRADE", "tacticalsuit": "DOMINATOR_SUIT_GRADE",
           "explorationsuit": "ARTEMIS_SUIT_GRADE"}
_SHIP_KINDS = {"module", "experimental", "synthesis", "techbroker", "engineer"}


class ImportError_(ValueError):
    pass


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def _family(kind: str, base: str) -> str:
    if kind == "suit":
        return _FAMILY[base]
    if "laser" in base:
        return "TK"
    if "plasma" in base:
        return "MANTICORE"
    return "KARMA"


def decode(text: str, fetch=None) -> tuple[str, dict]:
    """(kind, object) for a link or pasted JSON; ``fetch`` follows a short link."""
    t = (text or "").strip()
    if t.startswith("{"):
        obj = json.loads(t)
        return ("loadout" if "loadoutSet" in obj else "wishlist"), obj
    first = t.split()[0] if t else ""
    if re.match(r"https?://(www\.)?link\.edomh\.nl/", first, re.I):
        if fetch is None:
            raise ImportError_("That short link needs the network to follow.")
        first = fetch(first)
    if not first.lower().startswith("edomh://"):
        raise ImportError_("Paste an EDOMH wishlist or loadout link, or EDOMH's text export.")
    kind, _, data = first[len("edomh://"):].partition("/?")
    kind = kind.lower()
    if kind not in ("wishlist", "loadout"):
        raise ImportError_(f"That is an EDOMH {kind} link; this takes an on-foot wishlist "
                           "or loadout.")
    data = urllib.parse.unquote(data)
    raw = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
    try:
        js = zlib.decompress(raw)
    except zlib.error:
        js = zlib.decompress(raw, -15)
    return kind, json.loads(js.decode("utf-8"))


def parse_export(text: str) -> dict[str, int]:
    """EDOMH's wishlist text export → {material: required}."""
    req: dict[str, int] = {}
    for line in (text or "").splitlines():
        m = re.match(r"^(\S.*?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$", line)
        if m:
            req[m.group(1).strip()] = int(m.group(6))
    return req


def _loadout(obj: dict, known: set) -> list[dict]:
    ls = obj.get("loadoutSet") or obj
    out = []
    for lo in ls.get("loadouts") or []:
        if not isinstance(lo, dict):
            continue
        eq = next((x.upper() for x in _strings(lo.get("equipment")) if x.upper() in EQUIPMENT),
                  None)
        if not eq:
            continue
        kind, base, display = EQUIPMENT[eq]

        def lvl(v, d):
            try:
                return int(v)
            except (TypeError, ValueError):
                return d
        cur, tgt = lvl(lo.get("currentLevel"), 1), lvl(lo.get("targetLevel"), 5)
        recipes: dict[str, int] = {}
        fam = _family(kind, base)
        for c in range(cur + 1, tgt + 1):
            r = f"{fam}_{c - 1}_{c}"
            recipes[r] = recipes.get(r, 0) + 1
        for m in lo.get("modifications") or []:
            if not m:
                continue
            src = m.get("modification") if isinstance(m, dict) else m
            name = next((x.upper() for x in _strings(src) if x.upper() in known), None)
            present = bool(m.get("present")) if isinstance(m, dict) else False
            if name and not present:
                recipes[name] = recipes.get(name, 0) + 1
        if recipes:
            out.append({"name": f"{ls.get('name') or 'EDOMH loadout'}: {display}",
                        "source": "loadout", "recipes": recipes, "materials": {},
                        "item": {"kind": kind, "base": base, "cls": cur, "name": display},
                        "summary": ", ".join(recipe_label(r) for r in sorted(recipes))})
    return out


def _wishlist(obj: dict, known: set) -> list[dict]:
    w = obj.get("wishlist", obj) if isinstance(obj, dict) else {}
    recipes: dict[str, int] = {}
    skipped: set[str] = set()
    for it in w.get("items") or []:
        if not isinstance(it, dict):
            continue
        if any(str(x).lower() in _SHIP_KINDS for x in _strings(it.get("type"))):
            continue
        r = next((x.upper() for x in _strings(it.get("recipeName")) if x.upper() in known), None)
        if r is None:
            skipped.update(str(x) for x in _strings(it.get("recipeName")))
        if r:
            q = it.get("quantity", 1)
            recipes[r] = recipes.get(r, 0) + (int(q) if str(q).isdigit() else 1)
    if not recipes:
        return []
    return [{"name": w.get("name") or "EDOMH wishlist", "source": "wishlist",
             "recipes": recipes, "materials": {}, "item": None,
             "summary": f"{sum(recipes.values())} rolls of {len(recipes)} recipes"
             + (f"; not on-foot work, left out: {', '.join(sorted(skipped))}" if skipped else "")}]


def drafts(text: str, fetch=None) -> list[dict]:
    """The plans a paste holds; raises ImportError_ with why when it holds none."""
    from data.onfoot_recipes import RECIPES
    export = parse_export(text)
    if export:
        return [{"name": "EDOMH export", "source": "export", "recipes": {},
                 "materials": export, "item": None,
                 "summary": f"{len(export)} materials, fixed totals"}]
    kind, obj = decode(text, fetch)
    known = set(RECIPES)
    out = _loadout(obj, known) if kind == "loadout" else _wishlist(obj, known)
    if not out:
        raise ImportError_("No on-foot work left in that " + kind + ".")
    return out
