import argparse
from functools import partial
from inspect import getsourcefile
from pathlib import Path

from .catalog import COLLECTIONS, components
from .common import WIDGET_FACTORIES


def main():
    parser = argparse.ArgumentParser(prog="lyra-qt")
    sub = parser.add_subparsers(dest="command")
    gallery = sub.add_parser("gallery", help="Browse and try each Qt component")
    gallery.add_argument("slug", nargs="?", help="Open this entry directly")
    init = sub.add_parser(
        "init", help="Copy the editable widget library into your application"
    )
    init.add_argument("directory", type=Path, help="New local Python package directory")
    add = sub.add_parser(
        "add", help="Copy selected widget implementations into your app"
    )
    add.add_argument("slugs", nargs="+", metavar="SLUG")
    add.add_argument(
        "--dry-run", action="store_true", help="List the files this would write"
    )
    diff = sub.add_parser("diff", help="Compare bundled source with a local selection")
    diff.add_argument("slugs", nargs="*", metavar="SLUG")
    for command in (add, diff):
        command.add_argument(
            "--path",
            type=Path,
            default=Path("ui"),
            help="Local Python package (default: ui)",
        )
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
    elif args.command in ("add", "diff"):
        from .selection import add as add_source
        from .selection import differences

        try:
            if args.command == "diff":
                print(
                    "\n".join(differences(args.path, args.slugs))
                    or "Local source matches the bundled files."
                )
            else:
                files = add_source(args.path, args.slugs, args.dry_run)
                for name in files:
                    print(args.path / name)
                if not files:
                    print("All requested entries are installed.")
        except (OSError, ValueError) as error:
            parser.exit(1, f"{parser.prog}: {error}\n")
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

        slug = getattr(args, "slug", None)
        if slug and slug not in WIDGET_FACTORIES:
            parser.error(f"Unknown gallery entry: {slug}")
        return run(slug)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
