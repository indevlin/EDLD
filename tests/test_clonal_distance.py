"""tests/test_clonal_distance.py — the distance between samples, however the species is named."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest  # noqa: E402

from core.exobio_data import SPECIES_VALUES, clonal_distance  # noqa: E402


@pytest.mark.parametrize("key, metres", [
    ("$Codex_Ent_Bacterial_01_Name;", 500),
    ("$Codex_Ent_Shrubs_01_Name;", 150),
    ("$Codex_Ent_Aleoids_01_Name;", 150),
    ("$Codex_Ent_Cactoid_01_Name;", 300),
    ("$Codex_Ent_Fungoids_01_Name;", 300),
    ("$Codex_Ent_Fonticulus_01_Name;", 500),
    ("$Codex_Ent_Conchas_01_Name;", 150),
    ("$Codex_Ent_Fumerolas_01_Name;", 100),
    ("$Codex_Ent_Tussocks_01_Name;", 200),
    ("$Codex_Ent_Stratum_01_Name;", 500),
    ("$Codex_Ent_Electricae_01_Name;", 1000),
    ("$Codex_Ent_Osseus_01_Name;", 800),
    ("$Codex_Ent_Tubus_01_Name;", 800),
])
def test_journal_keys(key, metres):
    assert clonal_distance(key) == metres


def test_keys_not_in_the_table_go_by_their_genus_spelling():
    assert clonal_distance("$Codex_Ent_Bacterial_99_Name;") == 500
    assert clonal_distance("$Codex_Ent_Shrubs_99_Name;") == 150


def test_names_and_genera():
    assert clonal_distance("Bacterium Aurasus") == 500
    assert clonal_distance("Frutexa") == 150
    assert clonal_distance("Brain Tree") == 100
    assert clonal_distance("") == 100


def test_every_genus_key_in_the_table_resolves_to_its_genus():
    for key, (name, _value) in SPECIES_VALUES.items():
        assert clonal_distance(key) == clonal_distance(name), key
