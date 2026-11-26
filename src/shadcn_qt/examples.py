"""Offline catalog of the public shadcn Blocks, Charts and Typeset galleries."""

from collections.abc import Callable
from dataclasses import dataclass
from functools import partial

from PySide6.QtWidgets import QWidget

from .blocks import BLOCKS, block_factory
from .chart_examples import CHARTS, ChartCard
from .common import register_factory
from .typeset import DOCUMENTS, Typeset


@dataclass(frozen=True)
class Example:
    collection: str
    category: str
    description: str
    source_url: str
    factory: Callable[..., QWidget]


EXAMPLES = {}
for slug, description in BLOCKS.items():
    family = slug.split("-")[0]
    EXAMPLES[slug] = Example(
        "Blocks",
        family.title(),
        description,
        f"https://ui.shadcn.com/view/new-york-v4/{slug}",
        block_factory(slug),
    )
for slug, spec in CHARTS.items():
    family = slug.split("-")[1]
    EXAMPLES[slug] = Example(
        "Charts",
        family.title(),
        spec["subtitle"] if family == "tooltip" else spec["description"],
        f"https://ui.shadcn.com/view/new-york-v4/{slug}",
        partial(ChartCard, slug),
    )
for context, document in DOCUMENTS.items():
    EXAMPLES["typeset-" + context] = Example(
        "Typeset",
        "Typeset",
        document["title"],
        f"https://ui.shadcn.com/typeset?item={context}",
        partial(Typeset, context),
    )

for slug, example in EXAMPLES.items():
    register_factory(slug, example.factory)
