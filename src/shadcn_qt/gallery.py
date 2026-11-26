"""Interactive native gallery for the Lyra component catalog."""

from dataclasses import replace

from PySide6.QtCore import QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QWidget,
)

from .auth_blocks import AuthBlock
from .catalog import COLLECTIONS, components, create
from .common import monospace_family, role
from .display import PythonCodeHighlighter
from .showcase import PREVIEW_SIZES, VARIANTS, Overview, column, row, text
from .sidebar_blocks import SettingsBlock, SidebarBlock
from .theme import apply_theme, colors, icon, load_font
from .typeset import TypesetSettings

CENTER = Qt.AlignmentFlag.AlignCenter

CATEGORY_ICONS = {
    "Forms": "sliders-horizontal",
    "Actions": "cursor-click",
    "Layout": "layout",
    "Display": "rectangle",
    "Navigation": "rows",
    "Data": "chart-bar",
    "Conversation": "chat-circle",
    "Text": "text-t",
    "Feedback": "circle-half",
    "Overlays": "stack",
}


def name_of(slug):
    return slug.replace("-", " ").title().replace("Otp", "OTP")


class Preview(QFrame):
    """A quiet dot pattern distinguishes the preview from the widget's own chrome."""

    def __init__(self):
        super().__init__()
        self.holder = QWidget(self)
        self.content = column(self.holder, 0, 0)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(0)
        layout.addStretch()
        layout.addWidget(self.holder, 1, Qt.AlignmentFlag.AlignVCenter)
        layout.addStretch()
        self.setMinimumHeight(245)

    def present(self, widget, slug, options, collection="Components"):
        key = (
            "vertical-separator"
            if slug == "separator" and options.get("vertical")
            else slug
        )
        sizes = {"Blocks": (940, 510), "Charts": (600, 400), "Typeset": (750, 495)}
        width, height = sizes.get(collection, PREVIEW_SIZES.get(key, (370, None)))
        self.holder.setMaximumWidth(width)
        self.holder.setMinimumHeight(height or 0)
        self.holder.setMaximumHeight(height if height is not None else 16777215)
        natural = (
            widget.minimumWidth() == widget.maximumWidth()
            or isinstance(widget, QAbstractButton)
            or widget.sizePolicy().horizontalPolicy()
            in (QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        )
        self.content.addWidget(
            widget, 0, Qt.AlignmentFlag.AlignHCenter if natural else Qt.AlignmentFlag(0)
        )

    def paintEvent(self, event):
        super().paintEvent(event)
        color = self.palette().windowText().color()
        color.setAlpha(30)
        painter = QPainter(self)
        painter.setPen(color)
        for y in range(10, self.height(), 16):
            for x in range(10, self.width(), 16):
                painter.drawPoint(QPoint(x, y))


class Gallery(QMainWindow):
    def __init__(self):
        super().__init__()
        load_font()
        self.setWindowTitle("Lyra Qt · Component gallery")
        self.resize(1160, 790)
        self.entries = {entry.slug: entry for entry in components()}
        self.entry = self.demo = self.launch = None
        self.color_mode = "light"

        sidebar = role(QFrame(), "rail")
        self.sidebar = sidebar
        sidebar.setFixedWidth(224)
        side = column(sidebar, 14, 10)
        self.brand = text("", "brand-icon")
        self.brand.setFixedSize(34, 34)
        self.brand.setAlignment(CENTER)
        name = text("Lyra", "brand-title")
        subtitle = text("Qt Widgets", "rail-caption")
        brand_text = QFrame()
        titles = column(brand_text, 0, 0)
        titles.addWidget(name)
        titles.addWidget(subtitle)
        side.addWidget(row(self.brand, brand_text))
        side.addSpacing(10)
        self.collection = QComboBox()
        self.collection.setAccessibleName("Library collection")
        self.collection.addItems(COLLECTIONS)
        side.addWidget(self.collection)
        self.search = QLineEdit(placeholderText="Find component…")
        self.search.setAccessibleName("Find a component")
        self.search.setClearButtonEnabled(True)
        self.find_action = self.search.addAction(
            icon("magnifying-glass", "#777"), QLineEdit.ActionPosition.LeadingPosition
        )
        side.addWidget(self.search)
        self.home = role(QPushButton("Overview"), "rail-home")
        self.home.clicked.connect(self._home)
        side.addWidget(self.home)
        side.addSpacing(4)
        self.count = text("", "rail-caption")
        side.addWidget(self.count)
        self.listing = role(QListWidget(), "gallery-list")
        self.listing.setAccessibleName("Components")
        self.listing.setIconSize(QSize(15, 15))
        self.listing.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.listing.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        side.addWidget(self.listing, 1)

        main = QWidget()
        main_layout = column(main, 0, 0)
        toolbar = role(QFrame(), "toolbar")
        bar = QHBoxLayout(toolbar)
        bar.setContentsMargins(25, 8, 24, 8)
        self.breadcrumb = text("", "crumb")
        bar.addWidget(self.breadcrumb, 1)
        self.mode = QComboBox()
        self.mode.setAccessibleName("Color mode")
        self.mode.addItems(["Light", "Dark"])
        self.mode.setMinimumWidth(90)
        bar.addWidget(self.mode)
        main_layout.addWidget(toolbar)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        page = role(QFrame(), "gallery-page")
        body = column(page, 26, 9)
        self.page_layout = body
        self.heading = text("", "page-title")
        self.description = text("", "page-description")
        body.addWidget(self.heading)
        body.addWidget(self.description)
        body.addSpacing(10)
        self.pages = QStackedWidget()
        self.overview = Overview()
        self.pages.addWidget(self.overview)
        self.detail = QFrame()
        detail = column(self.detail, 0, 0)
        self.variant = QComboBox()
        self.variant.setAccessibleName("Preview variant")
        self.event = text("", "example-caption")
        self.typeset_options = {}
        self.settings_dialog = None
        self.type_settings = role(QPushButton("Reading settings"), "open-example")
        self.type_settings.clicked.connect(self._edit_typeset)
        controls = role(
            row(
                text("Preview", "section-title"),
                self.event,
                self.variant,
                self.type_settings,
            ),
            "preview-top",
        )
        controls.setFixedHeight(46)
        controls.layout().setContentsMargins(14, 5, 12, 5)
        controls.layout().setStretch(1, 1)
        self.event.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        detail.addWidget(controls)
        self.stage = role(Preview(), "preview-canvas")
        detail.addWidget(self.stage)
        detail.addSpacing(18)
        self.copy = role(QPushButton("Copy usage"), "open-example")
        self.copy.clicked.connect(self._copy)
        self.usage = QPlainTextEdit()
        self.usage.setAccessibleName("Python usage")
        self.usage.setReadOnly(True)
        self.usage.setStyleSheet(f'font-family: "{monospace_family()}";')
        self.usage.highlighter = PythonCodeHighlighter(self.usage)
        self.usage.setProperty("surface", "snippet")
        self.usage.setMinimumHeight(135)
        self.usage.setMaximumHeight(205)
        source = role(
            row(text("Python usage", "section-title"), self.copy), "source-top"
        )
        source.setFixedHeight(40)
        source.layout().setContentsMargins(14, 4, 12, 4)
        source.layout().setStretch(0, 1)
        detail.addWidget(source)
        detail.addWidget(self.usage)
        detail.addStretch()
        self.pages.addWidget(self.detail)
        body.addWidget(self.pages)
        body.addStretch()
        self.scroll.setWidget(page)
        main_layout.addWidget(self.scroll)
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(sidebar)
        layout.addWidget(main, 1)
        self.setCentralWidget(container)
        self.listing.currentItemChanged.connect(self._select)
        self.search.textChanged.connect(self._filter)
        self.collection.currentTextChanged.connect(self._change_collection)
        self.mode.currentTextChanged.connect(self._theme)
        self.variant.currentIndexChanged.connect(self._render)
        self.overview.navigate.connect(self._go)
        shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        shortcut.activated.connect(self.search.setFocus)
        self._filter("")
        self._theme("Light")
        self._home()

    def resizeEvent(self, event):
        compact = event.size().width() < 760
        self.sidebar.setFixedWidth(160 if compact else 224)
        margin = 12 if compact else 26
        self.page_layout.setContentsMargins(margin, margin, margin, margin)
        super().resizeEvent(event)

    def _theme(self, name):
        self.color_mode = name.lower()
        apply_theme(self, self.color_mode)
        t = colors(self.color_mode)
        self.brand.setPixmap(
            icon("squares-four", t["primary-foreground"]).pixmap(24, 24)
        )
        self.find_action.setIcon(icon("magnifying-glass", t["muted-foreground"]))
        self.home.setIcon(icon("squares-four", t["foreground"]))
        self.mode.setItemIcon(0, icon("sun", t["foreground"]))
        self.mode.setItemIcon(1, icon("moon", t["foreground"]))
        self.copy.setIcon(icon("copy", t["foreground"]))
        icons = {}
        for i in range(self.listing.count()):
            item = self.listing.item(i)
            category = self.entries[item.data(Qt.ItemDataRole.UserRole)].category
            if category not in icons:
                icons[category] = icon(
                    CATEGORY_ICONS.get(category, "cube"), t["muted-foreground"]
                )
            item.setIcon(icons[category])

    def _copy(self):
        QApplication.clipboard().setText(self.usage.toPlainText())
        self.copy.setText("Copied")
        QTimer.singleShot(1000, self, lambda: self.copy.setText("Copy usage"))

    def _home(self):
        if self.collection.currentText() != "Components":
            self.collection.setCurrentText("Components")
            return
        self.listing.setCurrentRow(-1)
        self._discard()
        self.entry = None
        if self.search.text():
            self.search.clear()
        self.pages.show()
        self.breadcrumb.setText("Library   /   Overview")
        self.heading.setText("Component library")
        self.description.setText(
            f"{len(self.entries)} native Qt components   ·   Lyra preset"
        )
        self.pages.setCurrentWidget(self.overview)
        self._size_page()
        self.scroll.verticalScrollBar().setValue(0)

    def _size_page(self):
        for page in (self.overview, self.detail):
            vertical = (
                QSizePolicy.Policy.Preferred
                if page is self.pages.currentWidget()
                else QSizePolicy.Policy.Ignored
            )
            page.setSizePolicy(QSizePolicy.Policy.Ignored, vertical)
        active = self.pages.currentWidget()
        self.pages.setMinimumWidth(
            active.minimumSizeHint().width() if active is self.detail else 0
        )
        self.pages.updateGeometry()

    def _change_collection(self, group):
        self.entries = {entry.slug: entry for entry in components(collection=group)}
        self.listing.setAccessibleName(group)
        self.search.setPlaceholderText("Search " + group.lower())
        self.search.setAccessibleName("Search " + group.lower())
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._filter("")

    def _filter(self, query):
        self.listing.blockSignals(True)
        self.listing.clear()
        icons = {}
        muted = colors(self.color_mode)["muted-foreground"]
        group = self.collection.currentText()
        entries = components(query, collection=group)
        for entry in entries:
            if entry.category not in icons:
                icons[entry.category] = icon(
                    CATEGORY_ICONS.get(entry.category, "cube"), muted
                )
            item = QListWidgetItem(icons[entry.category], name_of(entry.slug))
            item.setData(Qt.ItemDataRole.UserRole, entry.slug)
            item.setSizeHint(QSize(1, 30))
            self.listing.addItem(item)
        self.listing.blockSignals(False)
        self.count.setText(f"{group}   {len(entries)}")
        if entries and (query or group != "Components"):
            self.listing.setCurrentRow(0)
        elif not query:
            self._home()
        else:
            self._discard()
            self.entry = None
            self.heading.setText(
                "No matching "
                + group.lower()
                + (" entries" if group == "Typeset" else "")
            )
            self.description.setText("Try another name or category.")
            self.breadcrumb.setText("Library   /   Search")
            self.pages.hide()
        self.pages.setVisible(bool(entries))

    def open_entry(self, slug):
        """Select an entry from any gallery collection."""
        for group in COLLECTIONS:
            if any(entry.slug == slug for entry in components(slug, collection=group)):
                self.collection.setCurrentText(group)
                self._go(slug)
                return
        raise ValueError(f"Unknown gallery entry {slug!r}.")

    def _go(self, slug):
        self.search.clear()
        for i in range(self.listing.count()):
            if self.listing.item(i).data(Qt.ItemDataRole.UserRole) == slug:
                self.listing.setCurrentRow(i)
                return

    def _discard(self):
        for widget in (self.demo, self.launch):
            if widget is not None:
                self.stage.content.removeWidget(widget)
                widget.hide()
                if isinstance(widget, (AuthBlock, SidebarBlock, SettingsBlock)):
                    # A closed gallery can be collected before Qt disposes these nested blocks.
                    widget.setParent(None)
                widget.deleteLater()
        self.demo = self.launch = None

    def _select(self, selected, previous):
        if selected is None:
            return
        self.entry = self.entries[selected.data(Qt.ItemDataRole.UserRole)]
        self.pages.show()
        self.pages.setCurrentWidget(self.detail)
        self.breadcrumb.setText(f"Library   /   {self.entry.category}")
        self.heading.setText(name_of(self.entry.slug))
        self.description.setText(self.entry.description)
        self.variant.blockSignals(True)
        self.variant.clear()
        for label, options in VARIANTS.get(
            self.entry.slug, [("Default", self.entry.example)]
        ):
            self.variant.addItem(label)
        self.variant.blockSignals(False)
        self.variant.setVisible(self.variant.count() > 1)
        self._render()
        self.scroll.verticalScrollBar().setValue(0)

    def _render(self, *unused):
        if self.entry is None:
            return
        self._discard()
        slug = self.entry.slug
        options = (
            VARIANTS[slug][self.variant.currentIndex()][1]
            if slug in VARIANTS
            else self.entry.example
        )
        is_typeset = self.collection.currentText() == "Typeset"
        self.type_settings.setVisible(is_typeset)
        if is_typeset:
            options = self.typeset_options
        self.event.clear()
        self.copy.setText("Copy usage")
        self.usage.setPlainText(replace(self.entry, example=options).snippet())
        self.demo = create(slug, parent=self.stage, **options)
        widget = self.demo
        if self.entry.presentation != "inline":
            self.launch = create("button", text="Show " + name_of(slug))
            self.launch.clicked.connect(
                widget.open if self.entry.presentation == "dialog" else widget.show
            )
            widget = self.launch
        if self.entry.presentation == "dialog":
            self.demo.finished.connect(self._dialog_finished)
        elif isinstance(widget, QAbstractButton):
            widget.clicked.connect(self._button_clicked)
        if isinstance(widget, AuthBlock):
            widget.submitted.connect(lambda _: self.event.setText("Form submitted"))
            widget.providerRequested.connect(
                lambda provider: self.event.setText(f"{provider} sign-in requested")
            )
            widget.navigationRequested.connect(self._auth_link)
        if slug == "sidebar-06":
            widget.rail.subscribed.connect(
                lambda _: self.event.setText("Subscription requested")
            )
        self.stage.present(widget, slug, options, self.collection.currentText())
        self._size_page()

    def _auth_link(self, target):
        if target in self.entries:
            self._go(target)
        else:
            self.event.setText(
                {
                    "privacy": "Privacy policy requested",
                    "terms": "Terms of service requested",
                    "reset-password": "Password reset requested",
                }[target]
            )

    def _edit_typeset(self):
        if self.settings_dialog is None:
            self.settings_dialog = TypesetSettings(self)
            self.settings_dialog.accepted.connect(self._apply_typeset)
        self.settings_dialog.set_options(self.typeset_options)
        self.settings_dialog.open()

    def _apply_typeset(self):
        self.typeset_options = self.settings_dialog.options()
        self._render()

    def _dialog_finished(self, result):
        self.event.setText("Accepted" if result else "Closed")

    def _button_clicked(self, checked):
        trigger = self.sender()
        if trigger.isCheckable():
            self.event.setText("On" if checked else "Off")
        else:
            self.event.setText("Clicked")


def run(slug=None):
    app = QApplication([])
    gallery = Gallery()
    if slug:
        gallery.open_entry(slug)
    gallery.show()
    gallery.raise_()
    gallery.activateWindow()
    return app.exec()
