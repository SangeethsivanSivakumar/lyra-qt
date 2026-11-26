"""Read the bundled SQLite metadata and instantiate native widgets."""

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pprint import pformat

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget

from . import (  # noqa: F401 (register factories)
    data,
    display,
    examples,
    inputs,
    navigation,
    overlays,
)
from .common import WIDGET_FACTORIES
from .theme import ASSETS

COLLECTIONS = ("Components", "Blocks", "Charts", "Typeset")
CATALOG_PATH = ASSETS / "components.sqlite3"


@dataclass(frozen=True)
class Component:
    slug: str
    category: str
    description: str
    signature: str
    qt_type: str
    presentation: str
    source_url: str
    example: dict

    def snippet(self):
        args = "".join(f", {key}={value!r}" for key, value in self.example.items())
        call = f"widget = create({self.slug!r}{args}, parent=window)"
        if len(call) > 78:
            options = [
                f"    {key}="
                + pformat(value, width=64, sort_dicts=False).replace("\n", "\n    ")
                + ","
                for key, value in self.example.items()
            ]
            call = "\n".join(
                [
                    "widget = create(",
                    f"    {self.slug!r},",
                    *options,
                    "    parent=window,",
                    ")",
                ]
            )
        use = {
            "inline": "layout.addWidget(widget)",
            "dialog": "widget.open()",
            "toast": "widget.show()",
        }
        return call + "\n" + use[self.presentation]


def components(query="", *, collection="Components"):
    """Search slugs, categories and descriptions. An empty query returns the selected collection."""
    if collection not in COLLECTIONS:
        raise ValueError(f"Unknown collection {collection!r}")
    source = "components" if collection == "Components" else "examples"
    condition = "" if collection == "Components" else "AND collection = ?"
    args = (
        (query.strip(),) if collection == "Components" else (query.strip(), collection)
    )
    uri = CATALOG_PATH.resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        rows = db.execute(
            f"""
            SELECT slug, category, description, signature, qt_type, presentation, source_url, example_json
            FROM {source}
            WHERE instr(lower(slug || ' ' || replace(slug, '-', ' ') || ' ' || category || ' ' || description), lower(?)) > 0
            {condition} ORDER BY slug
        """,
            args,
        ).fetchall()
    return [Component(*row[:-1], json.loads(row[-1])) for row in rows]


def create(slug, *, parent=None, **options):
    """Construct a widget by catalog slug. Pass parent to assign Qt ownership."""
    if slug not in WIDGET_FACTORIES:
        raise KeyError(
            f"Unknown component {slug!r}. Use components() to list available names."
        )
    if not isinstance(QApplication.instance(), QApplication):
        raise RuntimeError("Create a QApplication before constructing widgets.")  # noqa: TRY004
    if parent is not None and not isinstance(parent, QWidget):
        raise TypeError("parent must be a QWidget")
    factory = WIDGET_FACTORIES[slug]
    widget = factory(**options)
    if parent is not None:
        if widget.isWindow() and widget.windowType() != Qt.WindowType.Window:
            widget.setParent(parent, widget.windowFlags())
        else:
            widget.setParent(parent)
    return widget
