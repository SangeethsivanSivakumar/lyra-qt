"""Resolve catalogue factories to the Python source and assets an app can own."""

import ast
from functools import cache, partial
from pathlib import Path

from .common import WIDGET_FACTORIES
from .source_install import _notice_directory

PACKAGE = Path(__file__).resolve().parent
REGISTRY = Path("assets/lyra-registry.json")
LOCAL_INIT = b'from .local_runtime import create\nfrom .theme import apply_theme\n\n__all__ = ["apply_theme", "create"]\n'
FIXTURES = {
    "auth_blocks": ("block-cover.svg",),
    "sidebar_blocks": ("blocks.json",),
    "chart_examples": ("charts.json",),
    "typeset": ("typeset.json", "typeset-paper.jpg", "typeset-letterpress.jpg"),
}


def recipe(slug):
    if slug not in WIDGET_FACTORIES:
        raise ValueError(f"Unknown entry {slug!r}. Use lyra-qt list to find its name.")
    factory = WIDGET_FACTORIES[slug]
    args, kwargs = (), {}
    if isinstance(factory, partial):
        args, kwargs = factory.args, factory.keywords
        factory = factory.func
    return {
        "module": factory.__module__.split(".")[-1],
        "name": factory.__name__,
        "args": list(args),
        "kwargs": kwargs,
    }


@cache
def _imports(module):
    """Include local imports inside functions too, such as optional chart backends."""
    tree = ast.parse((PACKAGE / f"{module}.py").read_text(encoding="utf-8"))
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                result.add(node.module)
            else:
                result.update(alias.name for alias in node.names)
    return result


def source_files(items):
    modules = set()
    pending = {"local_runtime", *(item["module"] for item in items.values())}
    while pending:
        module = pending.pop()
        modules.add(module)
        pending.update(_imports(module) - modules)
    paths = {PACKAGE / f"{module}.py" for module in modules}
    assets = PACKAGE / "assets"
    paths.update(assets.glob("*.qss"))
    paths.update(assets.glob("*-LICENSE.txt"))
    paths.update((assets / "icons").glob("*.svg"))
    paths.update((assets / "Inter.ttf", assets / "preset.json"))
    for module in modules:
        paths.update(assets / name for name in FIXTURES.get(module, ()))
    files = {path.relative_to(PACKAGE): path for path in paths}
    notices = _notice_directory(PACKAGE)
    for name in ("LICENSE", "THIRD_PARTY.md"):
        files[Path(name)] = notices / name
    files[Path("__init__.py")] = LOCAL_INIT
    return files
