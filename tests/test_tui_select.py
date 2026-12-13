"""A Select given a value it does not offer opens on its first choice."""
import asyncio

import pytest

pytest.importorskip("textual")


def test_an_unknown_value_falls_back_instead_of_closing_the_terminal():
    from textual.app import App
    from tui.select import Select
    got = {}

    class Host(App):
        def compose(self):
            yield Select([("1 line", "1 line"), ("3 lines", "3 lines")], value="both",
                         allow_blank=False, id="a")
            yield Select([("On", "on")], value="nope", id="b")
            yield Select([("Off", "off"), ("On", "on")], value="on", allow_blank=False, id="c")

    async def go():
        async with Host().run_test() as pilot:
            await pilot.pause(0.2)
            app = pilot.app
            got.update({k: app.query_one(f"#{k}", Select).value for k in "abc"})
    asyncio.run(go())
    assert got["a"] == "1 line" and got["c"] == "on"
    assert got["b"] != "nope" and got["b"] != "on"      # blank allowed: left blank
