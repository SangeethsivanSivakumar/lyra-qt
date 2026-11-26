# Lyra Qt

Build native Python desktop apps with 66 PySide6 components, 27 blocks, 68 chart examples and five Typeset readers. Open the gallery to try a widget, or copy the Python implementation into your app and edit it.

Lyra Qt is an independent adaptation of shadcn/ui. The gallery uses its Lyra preset with light and dark themes. Each catalogue entry links to its upstream design. [shadcn/ui](https://ui.shadcn.com/docs) · [Design preset](https://ui.shadcn.com/init?preset=b3lCc2wXI) · [Credits and licences](THIRD_PARTY.md)

![Lyra Qt gallery showing the dashboard block](docs/gallery.png)

## Install and open the gallery

Run these commands in a Python 3.10 or newer virtual environment. The release wheel installs PySide6 as a dependency.

```sh
python -m pip install https://github.com/SangeethsivanSivakumar/lyra-qt/releases/download/v0.4.0/shadcn_qt_widgets-0.4.0-py3-none-any.whl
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

Save this example as `app.py` and run `python app.py`. Type into the filter to find a row. **Clear filter** restores the full table.

```python
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget
from shadcn_qt import apply_theme, create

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

## Own the source in your project

From your app directory, copy the toolkit into a new Python package.

```sh
lyra-qt init ui
python -m ui show button
```

Change the example import to `from ui import apply_theme, create`. Commit the `ui/` directory with your app and keep PySide6 in its dependencies. The copy includes the implementations, fixtures, SQLite catalogue, theme assets and licence notices. It runs independently of the installed Lyra Qt package.

The command copies all four collections together because they share widget factories, styles and assets. It requires a new destination. Future Lyra Qt releases leave your local edits intact.

Use `python -m ui show button` to locate its implementation in `ui/inputs.py`. Edit the factory and restart your app to see the change. If you add a factory, use the existing `@component` decorator in a registered module. Rebuild your local catalogue to list the new entry in the gallery.

```sh
python -m ui.build_catalog
python -m ui gallery
```

### Ship the copied package

If you build your application with setuptools, include the catalogue, theme assets and notices in its wheel. Add this table to the application's `pyproject.toml`. Replace `ui` with your copied package's import name. Other packagers also need these files.

```toml
[tool.setuptools.package-data]
ui = ["assets/*", "assets/icons/*.svg", "LICENSE", "THIRD_PARTY.md"]
```

## Blocks, charts and readers

Blocks use the same factory as individual widgets. A login block validates its fields and emits `submitted` with the form values. Connect the signal to your app's sign-in handler. A sidebar accepts a widget through its `content` argument.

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

Use `lyra-qt list radar --collection Charts` to search a collection. Use `lyra-qt show chart-bar-multiple` for its arguments, sample call, implementation and upstream reference. Python apps can query the same offline catalogue.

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

For headless tests, set `QT_QPA_PLATFORM=offscreen`. For contributions, include the upstream reference for a design adaptation and an example that can be tried in the gallery.

## Licence

The original Python code uses the MIT licence. The font, icons, photographs and adapted samples have their own credits and terms. [Project licence](LICENSE) · [Third-party notices](THIRD_PARTY.md)

The gallery, dashboard and Cartesian charts use Qt Charts. Qt offers that module under GPLv3 or a commercial licence. Core controls and the painted polar charts can run without loading Qt Charts. Check the terms for the Qt modules you distribute with your app. [Qt Charts licensing](https://doc.qt.io/qt-6/qtcharts-index.html#licenses) · [Qt for Python licensing](https://doc.qt.io/qtforpython-6/licenses.html)
