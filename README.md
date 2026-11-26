# Lyra Qt

Build native Python desktop apps with 66 PySide6 components, 27 blocks, 68 chart examples and five Typeset readers. Browse the light and dark previews, try a widget in the native gallery, and copy its editable Python source into your app. [Widget library](https://sangeethsivansivakumar.github.io/lyra-qt/) · [Installation guide](https://sangeethsivansivakumar.github.io/lyra-qt/start.html)

Lyra Qt is an independent adaptation of shadcn/ui. The gallery uses its Lyra preset with light and dark themes. Each catalogue entry links to its upstream design. [shadcn/ui](https://ui.shadcn.com/docs) · [Design preset](https://ui.shadcn.com/init?preset=b3lCc2wXI) · [Credits and licences](THIRD_PARTY.md)

![Lyra Qt gallery showing the dashboard block](docs/gallery.png)

## Install and open the gallery

Run these commands in a Python 3.10 or newer virtual environment. The release wheel installs PySide6 as a dependency.

```sh
python -m pip install https://github.com/SangeethsivanSivakumar/lyra-qt/releases/download/v0.5.0/shadcn_qt_widgets-0.5.0-py3-none-any.whl
lyra-qt gallery
```

Select a collection, search by name and choose **Copy usage** for the current example. The gallery runs offline. The import name is `shadcn_qt`. Existing apps can continue using `python -m shadcn_qt gallery`.

| Collection | Entries | Try |
| --- | ---: | --- |
| Components | 66 | `data-table`, `dropdown-menu`, `dialog` |
| Blocks | 27 | `dashboard-01`, `login-01`, `sidebar-09` |
| Charts | 68 | `chart-bar-multiple`, `chart-pie-interactive` |
| Typeset | 5 | `typeset-article`, `typeset-docs`, `typeset-notes` |

## Add a widget to an app

From your application directory, install the two entries this example uses.

```sh
lyra-qt add data-table button
```

Save this example as `app.py` and run `python app.py`. Type into the filter to find a row. **Clear filter** restores the full table.

```python
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from ui import apply_theme, create

app = QApplication([])
window = QWidget()
window.setWindowTitle("Projects")
layout = QVBoxLayout(window)
apply_theme(window, "light")

table = create(
    "data-table",
    headers=["Project", "Status"],
    rows=[["Atlas", "Active"], ["Field notes", "Archived"]],
    parent=window,
)
clear = create("button", text="Clear filter", variant="outline", parent=window)
clear.clicked.connect(table.search.clear)
layout.addWidget(table)
layout.addWidget(clear)

window.resize(520, 320)
window.show()
app.exec()
```

In an existing app, reuse its `QApplication` and layout. Pass a parent to give Qt ownership of the widget. Add inline widgets to a layout, call `.open()` on dialogs and call `.show()` on toasts.

## Work with the source

`add` creates the local Python package `ui/`. It copies the selected entries' implementation modules, their dependencies, theme assets and licence notices. Related entries can share a module. The local registry exposes the entries you selected. The app needs PySide6 and runs independently of the Lyra Qt CLI.

```sh
lyra-qt add dropdown-menu login-01 --dry-run
lyra-qt add dropdown-menu login-01
lyra-qt diff button
lyra-qt gallery dropdown-menu
```

Use `--path local_ui` on `add` and `diff` to choose a different package name. Add entries with the release that created the package. To compare your local files with a newer release, run the newer CLI's `diff` command. It prints local changes to standard output.

Use `lyra-qt show button` to find the factory in `ui/inputs.py`. Edit it and restart the app. Later additions preserve the file. Theme colours live in `ui/assets/preset.json` and the Qt stylesheets are in the same directory. Keep your local package in version control.

### Copy the full gallery

To maintain your own catalogue, copy all four collections into a new package. This includes the SQLite database, gallery and catalogue builder.

```sh
lyra-qt init full_ui
python -m full_ui gallery
```

Register additional factories with the existing `@component` decorator in a registered module. Run `python -m full_ui.build_catalog` to update the local database.

### Ship the copied package

If you build your application with setuptools, include the catalogue, theme assets and notices in its wheel. Add this table to the application's `pyproject.toml`. Replace `ui` with your copied package's import name. Other packagers also need these files.

```toml
[tool.setuptools.package-data]
ui = ["assets/*", "assets/icons/*.svg", "LICENSE", "THIRD_PARTY.md"]
```

## Blocks, charts and readers

Blocks use the same factory as individual widgets. A login block validates its fields and emits `submitted` with the form values. Connect the signal to your app's sign-in handler. A sidebar accepts a widget through its `content` argument. To run the chart and reader example, add both entries to the same local package.

```sh
lyra-qt add chart-bar-multiple typeset-docs
```

In your app, add the following before the window is shown.

```python
chart = create(
    "chart-bar-multiple",
    data=[
        {"month": "January", "desktop": 34, "mobile": 18},
        {"month": "February", "desktop": 48, "mobile": 27},
    ],
    parent=window,
)
reader = create("typeset-docs", markdown="# Release notes\n\n- Added search", parent=window)
layout.addWidget(chart)
layout.addWidget(reader)
```

Use `lyra-qt list radar --collection Charts` to search a collection. Use `lyra-qt show chart-bar-multiple` for its arguments, sample call, implementation and upstream reference. The [public JSON catalogue](https://sangeethsivansivakumar.github.io/lyra-qt/catalog.json) lists each entry’s collection, Qt type, example arguments, documentation and upstream reference. Python apps can query the same catalogue offline.

```python
from shadcn_qt import components

for entry in components("radar", collection="Charts"):
    print(entry.slug, entry.source_url)
```

## Develop and test

```sh
git clone https://github.com/SangeethsivanSivakumar/lyra-qt.git
cd lyra-qt
python -m pip install -e .
python -m shadcn_qt.build_catalog
python -m unittest discover -s tests
```

To regenerate the public reference from the installed checkout, run `python scripts/build_docs.py`. Run `python scripts/render_previews.py docs/previews` after a visual change. Pass `--slug dropdown-menu` to render a single entry.

For headless tests, set `QT_QPA_PLATFORM=offscreen`. On Windows, also set `QT_QPA_FONTDIR` to your Windows Fonts directory so the offscreen renderer can find a fixed-width font. Minimal Ubuntu hosts need the Qt runtime libraries listed in the [test workflow](.github/workflows/test.yml). For contributions, include the upstream reference for a design adaptation and an example that can be tried in the gallery.

## Licence

The original Python code uses the MIT licence. The font, icons, photographs and adapted samples have their own credits and terms. [Project licence](LICENSE) · [Third-party notices](THIRD_PARTY.md)

The gallery, dashboard and Cartesian charts use Qt Charts. Qt offers that module under GPLv3 or a commercial licence. Core controls and the painted polar charts can run without loading Qt Charts. Check the terms for the Qt modules you distribute with your app. [Qt Charts licensing](https://doc.qt.io/qt-6/qtcharts-index.html#licenses) · [Qt for Python licensing](https://doc.qt.io/qtforpython-6/licenses.html)
