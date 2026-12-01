"""gui/emoji_font.py — keep emoji off OpenType-SVG color fonts.

Qt draws color glyphs through FreeType without SVG rendering hooks, so a
glyph from an OpenType-SVG font fails to render ("render glyph failed
err=84" under slight hinting, "err=9e" otherwise) and is left blank.  When
fontconfig lists such a font, the emoji fallback is pointed at the
installed color fonts that carry bitmap (CBDT, sbix) or layered (COLR)
glyphs instead.
"""
from __future__ import annotations

import logging
import shutil
import struct
import subprocess
import sys

_log = logging.getLogger(__name__)

PREFERRED = ("Noto Color Emoji", "Twemoji", "JoyPixels")
_DRAWN = {"CBDT", "COLR", "sbix"}


def sfnt_tables(path: str, index: int = 0) -> set[str]:
    """Table tags of one face in a .ttf/.otf/.ttc; empty when unreadable."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(12)
            if head[:4] == b"ttcf":
                fh.seek(12 + 4 * index)
                fh.seek(struct.unpack(">I", fh.read(4))[0])
                head = fh.read(12)
            if len(head) < 12:
                return set()
            count = struct.unpack(">H", head[4:6])[0]
            recs = fh.read(16 * count)
    except (OSError, struct.error):
        return set()
    return {recs[i:i + 4].decode("latin-1")
            for i in range(0, len(recs) - 15, 16)}


def color_fonts() -> list[tuple[str, set[str]]]:
    """(family, tables) for each color face fontconfig knows."""
    exe = shutil.which("fc-list")
    if not exe:
        return []
    try:
        out = subprocess.run(
            [exe, ":color=true", "--format", "%{family[0]}\t%{file}\t%{index}\n"],
            capture_output=True, text=True, timeout=5, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    fonts = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 3 or not parts[0]:
            continue
        try:
            index = int(parts[2] or 0)
        except ValueError:
            index = 0
        fonts.append((parts[0], sfnt_tables(parts[1], index)))
    return fonts


def choose(fonts: list[tuple[str, set[str]]]) -> tuple[list[str], list[str]]:
    """(usable families, SVG families).  A family with any SVG face is
    unusable; the usable ones come back preferred first."""
    svg = sorted({fam for fam, tags in fonts if "SVG " in tags})
    usable: list[str] = []
    for fam, tags in fonts:
        if fam in svg or fam in usable or not tags & _DRAWN:
            continue
        usable.append(fam)
    rank = {name.casefold(): i for i, name in enumerate(PREFERRED)}
    usable.sort(key=lambda f: rank.get(f.casefold(), len(rank)))
    return usable, svg


def steer() -> list[str]:
    """Point Qt's emoji fallback away from SVG fonts.  Returns the families
    set, or [] when nothing needed changing.  Needs a QGuiApplication."""
    if not sys.platform.startswith(("linux", "freebsd", "openbsd", "netbsd")):
        return []
    usable, svg = choose(color_fonts())
    if not svg:
        return []
    if not usable:
        _log.warning("emoji: %s has OpenType-SVG glyphs Qt cannot draw; "
                     "install a CBDT or COLR emoji font such as Noto Color "
                     "Emoji", ", ".join(svg))
        return []
    from PySide6.QtGui import QFontDatabase
    apply = getattr(QFontDatabase, "setApplicationEmojiFontFamilies", None)
    if apply is None:
        _log.warning("emoji: %s has OpenType-SVG glyphs Qt cannot draw; "
                     "Qt 6.9 or later is needed to use %s instead",
                     ", ".join(svg), ", ".join(usable))
        return []
    apply(usable)
    _log.info("emoji: using %s instead of %s", ", ".join(usable),
              ", ".join(svg))
    return usable
