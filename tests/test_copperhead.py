"""The Copperhead (mediumsmuggler01) and the Law and Disorder modules."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data.modules import is_known_module, normalise_module_name  # noqa: E402
from data.ships import normalise_ship_name  # noqa: E402


def test_the_hull_has_its_name():
    assert normalise_ship_name("mediumsmuggler01") == "Copperhead"
    assert normalise_ship_name("MediumSmuggler01") == "Copperhead"


def test_its_modules_have_their_names():
    for item, name in (
        ("hpt_manifestscanneutraliser", "0E Manifest Scan Neutraliser"),
        ("hpt_scanjammer", "0F Scanner Scrambler"),
        ("int_silentrunning_mkii_size2_class3", "2F Emissions Sink Stabiliser"),
        ("int_largecargorack_size5_class1", "5D Mk II Cargo Rack"),
        ("hpt_fsddestabiliserminelauncher_fixed_large", "3I FSD Destabiliser Mine Launcher (Fixed)"),
        ("mediumsmuggler01_armour_grade3", "Military Grade Composite"),
    ):
        assert is_known_module(item), item
        assert normalise_module_name(item) == name


def test_edsy_knows_its_slots():
    from core import shipdata
    db = shipdata.load()
    if db is None:
        return
    ship = db.ship("mediumsmuggler01")
    assert ship is not None and ship.name == "Copperhead"
    assert ship.slots["hardpoint"] == [3, 3, 2, 2, 2, 2]
    assert ship.slots["internal"] == [6, 6, 5, 5, 5, 5, 4, 4, 2, 1]
    assert len(ship.slots["utility"]) == 4


def test_an_edomh_copperhead_is_the_journal_hull():
    from core.builds import _EDOMH_SHIPS
    assert _EDOMH_SHIPS["COPPERHEAD"] == "mediumsmuggler01"
