"""tui/select.py — Select that opens on a value it does not offer.

A value missing from the options becomes the first option, or blank where
blank is allowed, instead of raising when the widget mounts.
"""
from __future__ import annotations

from textual.widgets import Select as _Select


class Select(_Select):
    def __init__(self, options, *args, **kw) -> None:
        options = list(options)
        if "value" in kw:
            values = [v for _p, v in options]
            if kw["value"] not in values:
                if kw.get("allow_blank", True) or not values:
                    kw.pop("value")
                else:
                    kw["value"] = values[0]
        super().__init__(options, *args, **kw)
