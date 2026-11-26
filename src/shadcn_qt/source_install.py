"""Install a project-owned copy of the native widget package."""

from importlib.metadata import distribution
from keyword import iskeyword
from pathlib import Path
from shutil import copy2, copytree
from tempfile import TemporaryDirectory


def _notice_directory(package):
    candidates = [package]
    if (
        package.parent.name == "src"
        and (package.parent.parent / "pyproject.toml").is_file()
    ):
        candidates.append(package.parent.parent)
    for candidate in candidates:
        if (candidate / "LICENSE").is_file() and (
            candidate / "THIRD_PARTY.md"
        ).is_file():
            return candidate
    dist = distribution("shadcn-qt-widgets")
    for file in dist.files or ():
        if file.parts[-2:] == ("licenses", "THIRD_PARTY.md"):
            return Path(dist.locate_file(file)).parent
    raise FileNotFoundError(
        "The installed distribution is missing its licence notices."
    )


def install_source(directory):
    package = Path(__file__).resolve().parent
    target = directory.expanduser().absolute()
    if target.exists() or target.is_symlink():
        raise FileExistsError(
            f"{target} already exists. Choose a new package directory."
        )
    if not target.name.isidentifier() or iskeyword(target.name):
        raise ValueError("Use a Python package name such as ui or local_ui.")
    if target.resolve().is_relative_to(package):
        raise ValueError("Choose a directory outside the source package.")
    notices = _notice_directory(package)
    with TemporaryDirectory(prefix=".lyra-", dir=target.parent) as staging:
        payload = Path(staging) / "package"
        payload.mkdir()
        for module in package.glob("*.py"):
            copy2(module, payload / module.name)
        copytree(
            package / "assets",
            payload / "assets",
            ignore=lambda _, names: [n for n in names if n.startswith(".")],
        )
        for name in ("LICENSE", "THIRD_PARTY.md"):
            copy2(notices / name, payload / name)
        if target.exists() or target.is_symlink():
            raise FileExistsError(
                f"{target} already exists. Choose a new package directory."
            )
        payload.rename(target)
    return target
