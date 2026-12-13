"""CAPI collections sent as arrays are read as keyed objects."""
from core.capi_shape import as_map, normalise_profile


def test_a_list_is_keyed_by_id_or_position():
    assert as_map([{"id": 0, "name": "a"}, {"id": 1, "name": "b"}]) == {
        "0": {"id": 0, "name": "a"}, "1": {"id": 1, "name": "b"}}
    assert as_map([{"name": "a"}, None, {"name": "c"}]) == {"0": {"name": "a"}, "2": {"name": "c"}}
    assert as_map({"5": {}}) == {"5": {}}
    assert as_map(None) == {} and as_map("x") == {}


def test_profile_ships_and_modules_become_dicts():
    prof = {"ship": {"id": 0, "modules": [{"name": "x"}]},
            "ships": [{"id": 0, "name": "cobramkv", "modules": []},
                      {"id": 1, "name": "python", "modules": {"Slot01": {}}}]}
    out = normalise_profile(prof)
    assert set(out["ships"]) == {"0", "1"}
    assert out["ships"]["0"]["modules"] == {} and out["ship"]["modules"] == {"0": {"name": "x"}}
    assert list(out["ships"].items())[1][1]["modules"] == {"Slot01": {}}
