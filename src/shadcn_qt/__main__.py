import argparse
from functools import partial
from inspect import getsourcefile
from pathlib import Path

from .catalog import COLLECTIONS, components
from .common import WIDGET_FACTORIES


def main():
    parser = argparse.ArgumentParser(prog="lyra-qt")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("gallery", help="Browse and try each Qt component")
    init = sub.add_parser(
        "init", help="Copy the editable widget library into your application"
    )
    init.add_argument("directory", type=Path, help="New local Python package directory")
    listing = sub.add_parser("list", help="Search the offline SQLite catalog")
    listing.add_argument("query", nargs="?", default="")
    listing.add_argument("--collection", choices=COLLECTIONS, default="Components")
    show = sub.add_parser("show", help="Show a component's API and usage")
    show.add_argument("slug")
    args = parser.parse_args()
    if args.command == "init":
        from .source_install import install_source

        try:
            destination = install_source(args.directory)
        except (ValueError, OSError) as error:
            parser.exit(1, f"{parser.prog}: {error}\n")
        print(f"Created {destination}")
    elif args.command == "list":
        for entry in components(args.query, collection=args.collection):
            print(f"{entry.slug:18} {entry.category:14} {entry.description}")
    elif args.command == "show":
        entry = next(
            (
                e
                for group in COLLECTIONS
                for e in components(args.slug, collection=group)
                if e.slug == args.slug
            ),
            None,
        )
        if entry is None:
            parser.error(f"Unknown component: {args.slug}")
        factory = WIDGET_FACTORIES[entry.slug]
        implementation = factory.func if isinstance(factory, partial) else factory
        source = Path(getsourcefile(implementation)).name
        print(
            f"{entry.slug}{entry.signature}\n{entry.description}\n\n{entry.snippet()}\n\n{entry.source_url}\nImplementation: {source} ({implementation.__name__})"
        )
    else:
        from .gallery import run

        return run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
