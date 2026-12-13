"""Emoji fallback steered off OpenType-SVG color fonts."""
from __future__ import annotations

import struct

from gui import emoji_font as E


def _sfnt(tags):
    head = struct.pack(">IHHHH", 0x00010000, len(tags), 0, 0, 0)
    recs = b"".join(t.encode("latin-1") + struct.pack(">III", 0, 0, 0)
                    for t in tags)
    return head + recs


def test_reads_table_tags(tmp_path):
    ttf = tmp_path / "a.ttf"
    ttf.write_bytes(_sfnt(["cmap", "SVG ", "glyf"]))
    assert E.sfnt_tables(str(ttf)) == {"cmap", "SVG ", "glyf"}


def test_reads_a_collection_face(tmp_path):
    first, second = _sfnt(["cmap"]), _sfnt(["CBDT", "CBLC"])
    off0 = 12 + 8
    head = b"ttcf" + struct.pack(">HHI", 1, 0, 2) + struct.pack(">II", off0, off0 + len(first))
    ttc = tmp_path / "a.ttc"
    ttc.write_bytes(head + first + second)
    assert E.sfnt_tables(str(ttc), 1) == {"CBDT", "CBLC"}


def test_unreadable_is_empty(tmp_path):
    assert E.sfnt_tables(str(tmp_path / "missing.ttf")) == set()
    short = tmp_path / "short.ttf"
    short.write_bytes(b"\0\1")
    assert E.sfnt_tables(str(short)) == set()


def test_svg_families_are_skipped_and_preferred_first():
    fonts = [
        ("Twemoji", {"SVG ", "COLR"}),
        ("Odd Emoji", {"COLR", "CPAL"}),
        ("Noto Color Emoji", {"CBDT", "CBLC"}),
        ("Noto Color Emoji", {"CBDT", "CBLC"}),
        ("Plain", {"glyf"}),
    ]
    usable, svg = E.choose(fonts)
    assert svg == ["Twemoji"]
    assert usable == ["Noto Color Emoji", "Odd Emoji"]


def test_nothing_to_steer_without_svg(monkeypatch):
    monkeypatch.setattr(E, "color_fonts", lambda: [("Noto Color Emoji", {"CBDT"})])
    monkeypatch.setattr(E.sys, "platform", "linux")
    assert E.steer() == []


def test_no_usable_font_warns(monkeypatch, caplog):
    monkeypatch.setattr(E, "color_fonts", lambda: [("Svg Moji", {"SVG "})])
    monkeypatch.setattr(E.sys, "platform", "linux")
    assert E.steer() == []
    assert "Svg Moji" in caplog.text


def test_other_platforms_untouched(monkeypatch):
    monkeypatch.setattr(E, "color_fonts", lambda: [("Svg Moji", {"SVG "})])
    monkeypatch.setattr(E.sys, "platform", "win32")
    assert E.steer() == []


def test_the_reject_config_loads_the_base_and_hides_the_files():
    conf = E.reject_conf("/etc/fonts/fonts.conf", ["/f/Twemoji.ttf", "/f/a&b.otf"])
    assert '<include ignore_missing="yes">/etc/fonts/fonts.conf</include>' in conf
    assert "<glob>/f/Twemoji.ttf</glob>" in conf and "<glob>/f/a&amp;b.otf</glob>" in conf


def test_svg_fonts_are_hidden_from_fontconfig(tmp_path, monkeypatch):
    base = tmp_path / "fonts.conf"
    base.write_text("<fontconfig/>")
    monkeypatch.setenv("FONTCONFIG_FILE", str(base))
    monkeypatch.setattr(E.sys, "platform", "linux")
    monkeypatch.setattr(E, "svg_font_files", lambda: ["/f/Twemoji.ttf"])
    assert E.hide_svg_fonts(tmp_path / "cache") == ["/f/Twemoji.ttf"]
    made = tmp_path / "cache" / "fonts-no-svg.conf"
    assert E.os.environ["FONTCONFIG_FILE"] == str(made)
    assert str(base) in made.read_text()
    # Run again with our own file in place: nothing changes.
    assert E.hide_svg_fonts(tmp_path / "cache") == []


def test_no_svg_fonts_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv("FONTCONFIG_FILE", raising=False)
    monkeypatch.setattr(E.sys, "platform", "linux")
    monkeypatch.setattr(E, "svg_font_files", lambda: [])
    assert E.hide_svg_fonts(tmp_path) == []
    assert "FONTCONFIG_FILE" not in E.os.environ
