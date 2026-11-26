"""Widget creation in an application that owns a selected set of source files."""

import json
from functools import lru_cache, partial
from importlib import import_module

from .common import construct
from .theme import ASSETS


@lru_cache(maxsize=1)
def _recipes():
    return json.loads((ASSETS / "lyra-registry.json").read_text(encoding="utf-8"))[
        "items"
    ]


def create(slug, *, parent=None, **options):
    """Construct a widget installed in this local package."""
    if slug not in _recipes():
        raise KeyError(
            f"Unknown local widget {slug!r}. Install it with lyra-qt add {slug}."
        )
    recipe = _recipes()[slug]
    module = import_module("." + recipe["module"], __package__)
    factory = partial(
        getattr(module, recipe["name"]), *recipe["args"], **recipe["kwargs"]
    )
    return construct(factory, parent, options)
