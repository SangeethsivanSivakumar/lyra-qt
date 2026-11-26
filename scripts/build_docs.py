"""Build the public component reference from the same catalogue as the Qt gallery."""

import json
from collections import Counter
from dataclasses import asdict
from functools import partial
from html import escape
from inspect import getsourcelines
from pathlib import Path
from textwrap import dedent

from shadcn_qt import COLLECTIONS, components
from shadcn_qt.common import WIDGET_FACTORIES
from shadcn_qt.registry import recipe
from shadcn_qt.version import __version__

DOCS = Path(__file__).resolve().parents[1] / "docs"
REPO = "https://github.com/SangeethsivanSivakumar/lyra-qt"
TAG = "v" + __version__
SOURCE = f"{REPO}/blob/{TAG}"
WHEEL = (
    f"{REPO}/releases/download/{TAG}/shadcn_qt_widgets-{__version__}-py3-none-any.whl"
)
PICKS = (
    "dashboard-01",
    "chart-area-gradient",
    "typeset-article",
    "dropdown-menu",
    "login-04",
    "sidebar-09",
)


def title(slug):
    words = slug.split("-")
    if words[0] == "chart" and len(words) > 2:
        return f"{words[1].capitalize()} chart · {' '.join(words[2:])}"
    if words[0] == "typeset":
        return words[1].capitalize() + " reader"
    return " ".join(words).capitalize().replace(" otp", " OTP").replace("kbd", "Kbd")


def page(name, root, content, description):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(name)} | Lyra Qt</title><meta name="description" content="{escape(description)}">
<link rel="stylesheet" href="{root}library.css"><script src="{root}library.js" defer></script>
</head><body><a class="skip" href="#main">Skip to content</a>
<header><div class="top"><a class="brand" href="{root}index.html"><span class="mark" aria-hidden="true">L</span>Lyra Qt</a>
<nav aria-label="Main"><a href="{root}index.html">Library</a><a href="{root}start.html">Installation</a></nav>
<a class="github" href="{REPO}">GitHub <span aria-hidden="true">↗</span></a>
<button type="button" class="mode" hidden aria-label="Switch colour theme">Dark mode</button></div></header>
{content}
<footer><span>Lyra Qt</span><span>Native Python adaptation of <a href="https://ui.shadcn.com/">shadcn/ui</a></span>
<a href="{SOURCE}/THIRD_PARTY.md">Credits and licences</a></footer>
</body></html>
"""


def code(text, label):
    return (
        f'<div class="code"><div class="code-head"><span>{escape(label)}</span>'
        '<button type="button" class="copy" hidden>Copy</button></div>'
        f"<pre><code>{escape(text)}</code></pre></div>"
    )


def preview(slug, root, *, thumb=False):
    path = f"{root}previews"
    loading = 'loading="lazy"' if thumb else 'fetchpriority="high"'
    alt = "" if thumb else f"{title(slug)} rendered in PySide6"
    return f'''<picture><source media="(prefers-color-scheme: dark)" srcset="{path}/dark/{slug}.webp">
<img {loading} decoding="async" src="{path}/light/{slug}.webp" alt="{alt}"></picture>'''


def app_example(entry, group="Components"):
    snippet = entry.snippet().splitlines()
    sizes = {"Blocks": (990, 640), "Charts": (620, 410), "Typeset": (760, 600)}
    size = sizes.get(group)
    if entry.presentation != "inline":
        size = (640, 400)
    if entry.slug in (
        "chart",
        "table",
        "data-table",
        "resizable",
        "scroll-area",
        "message-scroller",
    ):
        size = (620, 340)
    if size:
        snippet.insert(0, f"window.resize({size[0]}, {size[1]})")

    if entry.presentation != "inline":
        snippet.insert(-1, "window.show()")
    else:
        snippet.append("window.show()")
    return (
        dedent(f"""\
        from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
        from ui import apply_theme, create

        app = QApplication([])
        window = QWidget()
        window.setWindowTitle({title(entry.slug)!r})
        layout = QVBoxLayout(window)
        apply_theme(window, "light")
        """)
        + "\n"
        + "\n".join(snippet)
        + "\napp.exec()"
    )


def card(group, entry):
    slug = entry.slug
    search = escape(
        f"{slug} {title(slug)} {group} {entry.category} {entry.description}".lower()
    )
    return f'''<a class="card" href="items/{slug}.html" data-group="{group}" data-search="{search}">
<div class="thumbnail">{preview(slug, "", thumb=True)}</div>
<div class="card-meta"><small>{group} / {escape(entry.category) if entry.category != group else "Reader"}</small>
<strong>{title(slug)}</strong><span class="arrow" aria-hidden="true">↗</span></div></a>'''


def homepage(entries):
    counts = Counter(group for group, entry in entries)
    order = {slug: rank for rank, slug in enumerate(PICKS)}
    ordered = sorted(entries, key=lambda pair: order.get(pair[1].slug, len(order)))
    cards = "\n".join(card(group, entry) for group, entry in ordered)
    tabs = "".join(
        f'<button type="button" data-filter="{group}" aria-pressed="{str(group == "All").lower()}">{group} <span>{count}</span></button>'
        for group, count in [("All", len(entries)), *counts.items()]
    )
    description = "Browse native Qt widgets, blocks, charts and typeset examples. Copy the Python source into your app."
    content = f"""<main id="main" class="wrap">
<div class="intro"><div><h1>PySide6 widget library</h1>
<p>Browse {len(entries)} native Qt examples. Add their Python source to your desktop app and edit it there.</p></div>
<a class="button" href="start.html">Get started <span aria-hidden="true">↗</span></a></div>
<section aria-label="Catalogue"><div class="tools" hidden>
<div class="filters" role="group" aria-label="Collection">{tabs}</div>
<label class="search"><span aria-hidden="true">⌕</span><input type="search" placeholder="Search the library…" aria-label="Search the library"><kbd>/</kbd></label></div>
<p class="results" role="status" aria-live="polite"></p>
<div class="cards">{cards}</div></section></main>"""
    return page("Widget library", "", content, description)


def detail(group, entry, peers):
    slug = entry.slug
    factory = WIDGET_FACTORIES[slug]
    if isinstance(factory, partial):
        factory = factory.func
    spec = recipe(slug)
    source = f"src/shadcn_qt/{spec['module']}.py"
    href = f"{SOURCE}/{source}#L{getsourcelines(factory)[1]}"
    links = "".join(
        f'<a href="{other.slug}.html"'
        + (' aria-current="page"' if other.slug == slug else "")
        + f">{title(other.slug)}</a>"
        for other in peers
    )
    return page(
        title(slug),
        "../",
        f'''<div class="detail-wrap"><aside><details open>
<summary>{group}</summary><nav aria-label="{group}">{links}</nav></details></aside>
<main id="main" class="detail"><div class="crumb"><a href="../index.html">Library</a> / <a href="../index.html?collection={group}">{group}</a></div>
<h1>{title(slug)}</h1><p class="lede">{escape(entry.description)}</p>
<figure class="preview"><a class="zoom" href="../previews/light/{slug}.webp" aria-label="Open full-size {title(slug)} preview">{preview(slug, "../")}</a></figure>
<h2>Add to your app</h2>{code("lyra-qt add " + slug, "Terminal")}
<p>New to Lyra Qt? <a href="../start.html">Install the CLI</a> in your Python environment first.</p>
<h2>Python example</h2>{code(app_example(entry, group), "app.py")}
<h2>Factory arguments</h2><div class="code"><div class="code-head">{escape(entry.qt_type)}</div><pre><code>{escape(entry.signature)}</code></pre></div>
<dl><dt>Editable source</dt><dd><a href="{href}">ui/{spec["module"]}.py · {spec["name"]}</a></dd>
<dt>Design reference</dt><dd><a href="{escape(entry.source_url)}">shadcn/ui ↗</a></dd></dl>
<h2>Try in the native gallery</h2>{code("lyra-qt gallery " + slug, "Terminal")}</main></div>''',
        entry.description,
    )


def getting_started():
    example = next(c for c in components() if c.slug == "button")
    add_more = "lyra-qt add dropdown-menu login-01 --dry-run\nlyra-qt add dropdown-menu login-01\nlyra-qt diff button"
    content = f'''<main id="main" class="guide"><div class="crumb"><a href="index.html">Library</a> / Installation</div>
<h1>Installation</h1><p class="lede">Add an editable Qt widget to a Python 3.10 or newer application.</p>
<h2>Install the CLI</h2><p>Activate your virtual environment and install the release wheel. Pip also installs PySide6.</p>
{code("python -m pip install " + WHEEL, "Terminal")}
<h2>Add a widget</h2><p>Run this in your app directory. The command creates an importable <code>ui/</code> folder with the widget, shared Python modules, theme assets and licences.</p>
{code("lyra-qt add button", "Terminal")}
<h2>Run your app</h2><p>Save this file beside <code>ui/</code> and run <code>python app.py</code>.</p>
{code(app_example(example), "app.py")}
<h2>Customise it</h2><p>Edit <code>ui/inputs.py</code> to change the button. Adjust the light and dark colour tokens in <code>ui/assets/preset.json</code>, or edit the Qt stylesheets in the same folder. Restart your app to load your changes.</p>
<p>Add more entries to the same package. The installer keeps your edits to shared files. Use <code>diff</code> to compare your source with the CLI's bundled copy.</p>
{code(add_more, "Terminal")}
<p>Commit <code>ui/</code> with your app and include PySide6 in its dependencies.
<a href="{SOURCE}/README.md#ship-the-copied-package">Package the assets and licences</a> when building your app's wheel.</p>
<a class="button" href="index.html">Browse the library →</a></main>'''
    return page(
        "Installation",
        "",
        content,
        "Install the CLI, copy a widget and run a native Python application.",
    )


def main():
    entries = [
        (group, entry)
        for group in COLLECTIONS
        for entry in components(collection=group)
    ]
    (DOCS / "items").mkdir(exist_ok=True)
    catalogue = {
        "release": __version__,
        "items": [
            {**asdict(entry), "collection": group, "page": f"items/{entry.slug}.html"}
            for group, entry in entries
        ],
    }
    (DOCS / "catalog.json").write_text(
        json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (DOCS / "index.html").write_text(homepage(entries), encoding="utf-8")
    (DOCS / "start.html").write_text(getting_started(), encoding="utf-8")
    for group, entry in entries:
        peers = [e for g, e in entries if g == group]
        (DOCS / "items" / (entry.slug + ".html")).write_text(
            detail(group, entry, peers), encoding="utf-8"
        )
    print(
        f"Built {len(entries)} individual reference pages, the library and the installation guide."
    )


if __name__ == "__main__":
    main()
