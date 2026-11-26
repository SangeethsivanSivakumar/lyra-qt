"""Build the catalog offline. Optionally check coverage against a saved official index."""

import argparse
import inspect
import json
import re
import sqlite3
import tempfile
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDialog

from .catalog import CATALOG_PATH, create
from .common import FACTORIES
from .examples import EXAMPLES
from .overlays import Toast


def build(output, index=None):
    if index:
        links = set(
            re.findall(
                r'href="/docs/components/base/([a-z-]+)"',
                index.read_text(encoding="utf-8"),
            )
        )
        if links != FACTORIES.keys():
            raise ValueError(
                f"Missing {links - FACTORIES.keys()}, extra {FACTORIES.keys() - links}"
            )
    _app = QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path = Path(tmp) / output.name
        db = sqlite3.connect(path)
        try:
            db.executescript("""
                CREATE TABLE components(
                    slug TEXT PRIMARY KEY, category TEXT NOT NULL, description TEXT NOT NULL,
                    signature TEXT NOT NULL, qt_type TEXT NOT NULL, presentation TEXT NOT NULL,
                    source_url TEXT NOT NULL, example_json TEXT NOT NULL
                ) WITHOUT ROWID;
                CREATE TABLE metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
                CREATE TABLE examples AS SELECT *, '' AS collection FROM components WHERE 0;
                CREATE UNIQUE INDEX example_slug ON examples(slug);
                PRAGMA user_version=2;
            """)
            db.executemany(
                "INSERT INTO metadata VALUES (?,?)",
                [
                    ("preset", "b3lCc2wXI"),
                    ("index_url", "https://ui.shadcn.com/docs/components"),
                    ("preset_url", "https://ui.shadcn.com/init?preset=b3lCc2wXI"),
                    ("inventory_checked", "2026-11-26"),
                ],
            )
            for slug, (factory, category, example) in sorted(FACTORIES.items()):
                widget = create(slug, **example)
                presentation = "inline"
                if isinstance(widget, QDialog):
                    presentation = "dialog"
                elif isinstance(widget, Toast):
                    presentation = "toast"
                db.execute(
                    "INSERT INTO components VALUES (?,?,?,?,?,?,?,?)",
                    (
                        slug,
                        category,
                        inspect.getdoc(factory),
                        str(inspect.signature(factory)),
                        type(widget).__name__,
                        presentation,
                        "https://ui.shadcn.com/docs/components/base/" + slug,
                        json.dumps(example, ensure_ascii=False),
                    ),
                )
            for slug, entry in sorted(EXAMPLES.items()):
                widget = create(slug)
                db.execute(
                    "INSERT INTO examples VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        slug,
                        entry.category,
                        entry.description,
                        str(inspect.signature(entry.factory)),
                        type(widget).__name__,
                        "inline",
                        entry.source_url,
                        "{}",
                        entry.collection,
                    ),
                )
            db.commit()
        finally:
            db.close()
        path.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index-html", type=Path)
    parser.add_argument("--output", type=Path, default=CATALOG_PATH)
    args = parser.parse_args()
    build(args.output, args.index_html)


if __name__ == "__main__":
    main()
