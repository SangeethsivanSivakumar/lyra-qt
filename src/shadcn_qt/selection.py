"""Preview, add and compare project-owned widget source."""

import json
from contextlib import ExitStack
from difflib import unified_diff
from keyword import iskeyword
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QDir, QFile, QLockFile

from .common import WIDGET_FACTORIES
from .registry import PACKAGE, REGISTRY, recipe, source_files
from .version import __version__


def _target(directory):
    target = directory.expanduser().absolute()
    if not target.name.isidentifier() or iskeyword(target.name):
        raise ValueError("Use a Python package name such as ui or local_ui.")
    if target.is_symlink() or target.resolve().is_relative_to(PACKAGE):
        raise ValueError(f"Choose a package directory outside the toolkit: {target}")
    if not target.parent.is_dir():
        raise ValueError(f"Create the parent directory first: {target.parent}")
    return target


def _checked_path(target, relative):
    current = target
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Cannot install through a symbolic link: {current}")
    if current.exists() and not current.is_file():
        raise ValueError(f"Expected a regular file at {current}")
    return current


def _state(target):
    path = _checked_path(target, REGISTRY)
    if path.is_file():
        state = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or not isinstance(state.get("items"), dict):
            raise ValueError(f"Invalid local registry: {path}")
        return state
    if target.exists():
        raise ValueError(f"{target} already exists. Choose a new package directory.")
    return {"release": __version__, "items": {}}


def _contents(source):
    return source if isinstance(source, bytes) else source.read_bytes()


def _plan(target, slugs):
    previous = _state(target)
    if previous.get("release") != __version__:
        raise ValueError(
            f"This package uses Lyra Qt {previous.get('release')}. "
            "Use its matching CLI to add entries, or compare this release with lyra-qt diff."
        )
    old = {slug: recipe(slug) for slug in previous["items"] if slug in WIDGET_FACTORIES}
    items = {
        **previous["items"],
        **{slug: recipe(slug) for slug in slugs if slug not in previous["items"]},
    }
    state = {"release": __version__, "items": items}
    owned = source_files(old) if old else {}
    missing = {}
    for name, source in sorted(
        source_files(
            {slug: recipe(slug) for slug in items if slug in WIDGET_FACTORIES}
        ).items()
    ):
        path = _checked_path(target, name)
        if not path.exists():
            missing[name] = source
        elif name not in owned and path.read_bytes() != _contents(source):
            raise FileExistsError(f"An application file already exists at {path}")
    return state, missing, previous != state


def _write(target, state, missing):
    # Publish complete files. A retry can adopt identical files left before the registry commit.
    with TemporaryDirectory(prefix=".lyra-stage-", dir=target.parent) as staging:
        payload = Path(staging) / "package"
        manifest = payload / REGISTRY
        manifest.parent.mkdir(parents=True)
        manifest.write_text(
            json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        for name, source in missing.items():
            path = payload / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(_contents(source))
        if not target.exists():
            if not QDir().rename(str(payload), str(target)):
                raise OSError(f"Could not publish the package at {target}")
            return
        with ExitStack() as rollback:
            for name in missing:
                path = target / name
                for directory in reversed([p for p in path.parents if not p.exists()]):
                    directory.mkdir()
                    rollback.callback(directory.rmdir)
                staged = QFile(str(payload / name))
                if not staged.rename(str(path)):
                    raise OSError(f"Cannot add {path}: {staged.errorString()}")
                rollback.callback(path.unlink)
            manifest.replace(target / REGISTRY)
            rollback.pop_all()


def add(directory, slugs, dry_run=False):
    target = _target(directory)
    with ExitStack() as cleanup:
        if not dry_run:
            lock = QLockFile(str(target.parent / f".{target.name}.lyra-lock"))
            lock.setStaleLockTime(0)
            if not lock.tryLock(2500):
                raise OSError(
                    f"Cannot lock the package for installation: {target} ({lock.error().name})"
                )
            cleanup.callback(lock.unlock)
        state, missing, changed = _plan(target, slugs)
        if not dry_run and (missing or changed):
            _write(target, state, missing)
    return sorted([*missing, *([REGISTRY] if changed else [])])


def differences(directory, slugs):
    target = _target(directory)
    installed = _state(target)["items"]
    if not installed:
        raise ValueError(f"No selected widgets installed in {target}.")
    for slug in slugs:
        if slug not in installed:
            raise ValueError(f"{slug!r} is not installed in {target}.")
    upstream = {}
    for slug in slugs or installed:
        if slug not in WIDGET_FACTORIES:
            yield f"Local registry entry: {slug}"
            continue
        upstream[slug] = recipe(slug)
        if upstream[slug] != installed[slug]:
            yield f"Local registry recipe differs: {slug}"
    for name, source in sorted(source_files(upstream).items()):
        local = _checked_path(target, name)
        if not local.is_file():
            yield f"Missing local file: {name}"
            continue
        base, ours = _contents(source), local.read_bytes()
        if base == ours:
            continue
        try:
            left, right = (
                base.decode("utf-8").splitlines(),
                ours.decode("utf-8").splitlines(),
            )
        except UnicodeDecodeError:
            yield f"Binary file differs: {name}"
        else:
            if left == right:
                yield f"Line endings differ: {name}"
            yield from unified_diff(
                left,
                right,
                fromfile=f"bundled/{name}",
                tofile=f"local/{name}",
                lineterm="",
            )
