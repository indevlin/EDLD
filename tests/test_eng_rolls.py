"""Rolls per grade follow the rank of the engineer who would roll it."""
from types import SimpleNamespace

from core import shipdata
from core import eng_plan as P


def test_roll_steps_by_rank():
    assert [P.roll_steps(g) for g in range(1, 6)] == [1, 2, 3, 4, 5]
    assert P.roll_steps(1, 2) == 4 and P.roll_steps(2, 3) == 4 and P.roll_steps(3, 4) == 4
    assert P.roll_steps(5, 1) == 5            # never below the grade's own rank


def _fit(level, quality):
    return [{"slot": "PowerPlant", "item": "int_powerplant_size5_class5",
             "engineering": {"BlueprintName": "PowerPlant_Boosted", "Level": level,
                             "Quality": quality}}]


def test_delta_counts_rolls_at_the_rank_given():
    target = {"modules": _fit(5, 1.0)}
    assert P.delta(_fit(2, 0.5), target)[0].grades == [(2, 1), (3, 3), (4, 4), (5, 5)]
    at3 = P.delta(_fit(2, 0.5), target, rank_of=lambda _i, _g: 3)[0].grades
    assert at3 == [(2, 2), (3, 5), (4, 5), (5, 5)]


def test_rank_lookup_takes_the_best_unlocked_engineer_for_the_module():
    db = shipdata.load()
    item = "int_powerplant_size5_class5"
    state = SimpleNamespace(pilot_engineer_ranks=[
        {"name": "Felicity Farseer", "rank": 5},       # power plants to G1 only
        {"name": "Marco Qwent", "rank": 2},
        {"name": "Hera Tani", "rank": None}])
    rank_of = P.rank_lookup(state, db)
    assert rank_of(item, 1) == 5
    assert rank_of(item, 2) == 2
    assert rank_of(item, 5) == 5                        # nobody at G5: the grade's own
    assert P.rank_lookup(SimpleNamespace(pilot_engineer_ranks=None), db)(item, 3) == 5
