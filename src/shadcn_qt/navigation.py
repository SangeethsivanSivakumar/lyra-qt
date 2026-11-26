from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMenuBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSplitter,
    QSplitterHandle,
    QStackedWidget,
    QStyledItemDelegate,
    QTabWidget,
    QToolBox,
    QToolButton,
    QVBoxLayout,
)

from .common import AspectFrame, Glyph, action_icon, component, content, panel, role
from .display import label, message
from .inputs import input_
from .theme import icon


@component("Layout", ratio=1.777778, child="16 : 9")
def aspect_ratio(ratio=16 / 9, child=""):
    """Keep a child centered inside a fixed aspect ratio as its container resizes."""
    if isinstance(child, str):
        child = role(label(child), "ratio-content")
        child.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return AspectFrame(ratio, child)


@component("Layout", child="رقم الفاتورة  ٠٠٢٤", rtl=True)
def direction(child="", rtl=False):
    """Set the layout direction of a widget subtree."""
    item = content(child)
    if isinstance(child, str):
        item.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter)
    frame = panel(item)
    frame.setLayoutDirection(
        Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight
    )
    return frame


class Grip(QSplitterHandle):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.translate(self.rect().center())
        if self.orientation() == Qt.Orientation.Vertical:
            painter.rotate(90)
        icon("dots-six-vertical", self.palette().windowText().color()).paint(
            painter, -5, -7, 10, 14
        )


class Splitter(QSplitter):
    def createHandle(self):
        return Grip(self.orientation(), self)


@component("Layout", items=["Register", "Preview"])
def resizable(items=(), vertical=False):
    """Draggable split panes. Read sizes() or connect splitterMoved."""
    split = role(
        Splitter(Qt.Orientation.Vertical if vertical else Qt.Orientation.Horizontal),
        "split",
    )
    split.setHandleWidth(11)
    for item in items:
        pane = content(item)
        if isinstance(item, str):
            role(pane, "split-pane")
            pane.setMinimumSize(40, 54)
            pane.setAlignment(Qt.AlignmentFlag.AlignCenter)
        split.addWidget(pane)
    return split


@component(
    "Layout",
    child="January statements\n\nFebruary statements\n\nMarch statements\n\nApril statements\n\nMay statements\n\nJune statements\n\nJuly statements\n\nAugust statements\n\nSeptember statements\n\nOctober statements\n\nNovember statements\n\nDecember statements",
)
def scroll_area(child=""):
    """Scrollable viewport that resizes its child."""
    area = role(QScrollArea(), "scroll-panel")
    area.setWidgetResizable(True)
    item = content(child)
    if isinstance(child, str):
        item.setMargin(12)
        item.setAlignment(Qt.AlignmentFlag.AlignTop)
    area.setWidget(item)
    item.setAutoFillBackground(False)
    area.viewport().setAutoFillBackground(False)
    area.setMinimumHeight(135)
    return area


class MessageScroller(QScrollArea):
    def __init__(self, items):
        super().__init__()
        self.setWidgetResizable(True)
        role(self, "message-scroller")
        self.setMinimumHeight(150)
        self.body = panel(kind="message-thread", padding=10)
        self.body.layout().setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(self.body)
        self.body.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        bar = self.verticalScrollBar()
        self.follow = True
        bar.rangeChanged.connect(self._range_changed)
        bar.valueChanged.connect(self._moved)
        for value in items:
            self.append(value)

    def _moved(self, position):
        self.follow = position >= self.verticalScrollBar().maximum() - 1

    def _range_changed(self, minimum, maximum):
        if self.follow:
            self.verticalScrollBar().setValue(maximum)

    def append(self, value):
        widget = message(**value) if isinstance(value, dict) else content(value)
        self.body.layout().addWidget(widget)
        return widget


@component(
    "Conversation",
    items=[
        {
            "author": "Me",
            "body": "Are the November statements ready?",
            "outgoing": True,
        },
        {"author": "Accounts", "body": "Yes. The signed copies are in the register."},
    ],
)
def message_scroller(items=()):
    """Append widgets or messages. Follow the latest message while pinned to the bottom."""
    return MessageScroller(items)


class Accordion(QToolBox):
    """Style the native QToolBox headers and keep its index and item APIs."""

    def sizeHint(self):
        height = self.count() * (35 + self.layout().spacing())
        body = self.currentWidget()
        if body is not None:
            width = max(160, min(350, self.width()) - 8)
            height += (
                max(body.sizeHint().height(), body.layout().heightForWidth(width)) + 8
                if body.layout()
                else body.sizeHint().height() + 8
            )
        return QSize(350, height)

    def __init__(self):
        super().__init__()
        self.currentChanged.connect(self._sync_indicators)

    def _headers(self):
        layout = self.layout()
        return [
            header
            for i in range(layout.count())
            if isinstance(header := layout.itemAt(i).widget(), QAbstractButton)
        ]

    def itemInserted(self, index):
        super().itemInserted(index)
        header = self._headers()[index]
        header.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        header.setMinimumHeight(35)
        indicator = Glyph("caret-down", 15)
        indicator.setObjectName("disclosure-indicator")
        indicator.setParent(header)
        header.installEventFilter(self)
        self._position_indicator(header, indicator)
        indicator.show()
        # QToolBox creates a scroll viewport for every page. Keep its theme local
        # so embedding a styled QFrame or scroll area preserves its own surface.
        self.widget(index).parentWidget().setAutoFillBackground(False)
        self._sync_indicators()

    def _sync_indicators(self):
        for index, header in enumerate(self._headers()):
            indicator = header.findChild(Glyph, "disclosure-indicator")
            if indicator is not None:
                name = "caret-up" if self.currentIndex() == index else "caret-down"
                if name != indicator.name:
                    indicator.name = name
                    indicator.refresh()

    @staticmethod
    def _position_indicator(header, indicator):
        x = (
            3
            if header.layoutDirection() == Qt.LayoutDirection.RightToLeft
            else header.width() - indicator.width() - 3
        )
        indicator.move(x, (header.height() - indicator.height()) // 2)

    def eventFilter(self, obj, event):
        if isinstance(obj, QAbstractButton):
            if event.type() in (QEvent.Type.Resize, QEvent.Type.LayoutDirectionChange):
                indicator = obj.findChild(Glyph, "disclosure-indicator")
                if indicator is not None:
                    self._position_indicator(obj, indicator)
            elif event.type() == QEvent.Type.KeyPress and event.key() in (
                Qt.Key.Key_Down,
                Qt.Key.Key_Up,
            ):
                headers = [header for header in self._headers() if header.isEnabled()]
                if obj in headers:
                    step = 1 if event.key() == Qt.Key.Key_Down else -1
                    headers[(headers.index(obj) + step) % len(headers)].setFocus()
                    return True
        return super().eventFilter(obj, event)


@component(
    "Layout",
    sections=[
        [
            "When are statements issued?",
            "Statements are available on the first working day of each month.",
        ],
        [
            "Which file formats are available?",
            "Download a PDF for printing or a CSV for your records.",
        ],
        [
            "Where can I find past statements?",
            "Open the register and select a previous month.",
        ],
    ],
)
def accordion(sections=()):
    """Single-expanded accordion. Supply (heading, widget or text) pairs."""
    widget = role(Accordion(), "accordion")
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
    for heading, child in sections:
        page = content(child)
        if isinstance(child, str):
            role(page, "accordion-copy")
            page.setContentsMargins(2, 0, 2, 10)
        widget.addItem(page, heading)
    return widget


class DisclosureButton(QPushButton):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        size = 16
        x = (
            4
            if self.layoutDirection() == Qt.LayoutDirection.RightToLeft
            else self.width() - size - 6
        )
        icon(
            "caret-up" if self.isChecked() else "caret-down",
            self.palette().buttonText().color(),
        ).paint(p, x, (self.height() - size) // 2, size, size)


@component(
    "Layout",
    title="Payment terms",
    body="Invoices are due within 30 days of the issue date.",
    expanded=True,
)
def collapsible(title="", body="", expanded=False):
    """Disclosure button with a content widget. Control via trigger.setChecked()."""
    trigger = role(DisclosureButton(title), "disclosure")
    trigger.setCheckable(True)
    child = content(body)
    trigger.toggled.connect(child.setVisible)
    trigger.setChecked(expanded)
    child.setVisible(expanded)
    row = panel(trigger, child)
    row.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
    row.trigger = trigger
    return row


@component(
    "Conversation",
    steps=[
        ["Read payment register", "24 entries found for November."],
        ["Reconcile payments", "All entries match the statement."],
        ["Generate summary", "Monthly summary is ready."],
    ],
)
def trace(steps=()):
    """Expandable timeline. Supply (step title, detail widget or text) pairs."""
    rows = []
    for heading, body in steps:
        step = collapsible(heading, body)
        row = panel(role(Glyph("check-circle", 15), "nav-muted"), step, horizontal=True)
        rows.append(row)
    return panel(*rows)


@component(
    "Navigation",
    pages=[
        ["Overview", "November statement\n\n24 recorded payments"],
        ["Activity", "Statement approved\n\n26 November, 09:45"],
        ["Files", "november-statement.pdf"],
    ],
)
def tabs(pages=()):
    """Tabbed pages with currentChanged(int). Pass (title, widget or text) pairs."""
    widget = role(QTabWidget(), "tabs")
    widget.setDocumentMode(True)
    widget.tabBar().setExpanding(False)
    widget.tabBar().setDrawBase(False)
    for title, child in pages:
        page = content(child)
        if isinstance(child, str):
            page.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeading)
            page.setMargin(12)
        widget.addTab(page, title)
    return widget


class Pager(QFrame):
    indexChanged = Signal(int)

    def __init__(self, count, index=0, *, numbered=True):
        super().__init__()
        if count < 0 or not 0 <= index < max(count, 1):
            raise ValueError("Invalid page count or index")
        self.count = count
        self.index = index if count else -1
        self.previous = action_icon("caret-left", "Previous page")
        self.next = action_icon("caret-right", "Next page")
        self.position = label()
        self.position.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.previous.clicked.connect(lambda: self.setIndex(self.index - 1))
        self.next.clicked.connect(lambda: self.setIndex(self.index + 1))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        if numbered:
            layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pageButtons = []
        layout.addWidget(self.previous)
        if not numbered:
            layout.addStretch()
        for _ in range(min(5, count) if numbered else 0):
            page_button = role(QPushButton(), "page")
            page_button.setFixedSize(32, 32)
            page_button.setCheckable(True)
            page_button.clicked.connect(
                lambda checked, page=page_button: self.setIndex(page.property("page"))
            )
            layout.addWidget(page_button)
            self.pageButtons.append(page_button)
        self.position.setParent(self)
        self.position.setVisible(not count)
        if not count:
            layout.addWidget(self.position)
        layout.addWidget(self.next)
        for control in (self.previous, self.next):
            role(control, "page-arrow")
            control.setFixedSize(32, 32)
        self._refresh()

    def _refresh(self):
        self.position.setText(f"{self.index + 1} / {self.count}")
        start = max(0, min(self.index - 2, self.count - len(self.pageButtons)))
        for i, page in enumerate(self.pageButtons, start):
            page.setText(str(i + 1))
            page.setAccessibleName(f"Page {i + 1}")
            page.setProperty("page", i)
            page.setChecked(i == self.index)
        self.previous.setEnabled(self.index > 0)
        self.next.setEnabled(self.index + 1 < self.count)

    def setIndex(self, index):
        if not 0 <= index < self.count:
            raise IndexError(index)
        if self.index != index:
            self.index = index
            self._refresh()
            self.indexChanged.emit(index)
        else:
            self._refresh()


@component("Navigation", count=5, index=1)
def pagination(count=1, index=0):
    """Zero-based pagination. Connect indexChanged(int) to load the selected page."""
    return Pager(count, index)


@component(
    "Navigation", pages=["January statement", "February statement", "March statement"]
)
def carousel(pages=()):
    """Paged content with previous and next controls."""
    stack = QStackedWidget()
    for child in pages:
        page = content(child)
        if isinstance(child, str):
            role(page, "slide")
            page.setMinimumHeight(112)
            page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stack.addWidget(page)
    pager = Pager(stack.count(), numbered=False)
    frame = QFrame()
    layout = QGridLayout(frame)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    layout.setColumnMinimumWidth(0, pager.previous.width())
    layout.setColumnStretch(1, 1)
    layout.setColumnMinimumWidth(2, pager.next.width())
    # Keep the slide independently interactive when callers disable the pager.
    layout.addWidget(pager, 0, 0, 1, 3)
    layout.addWidget(stack, 0, 1)
    stack.raise_()
    pager.indexChanged.connect(stack.setCurrentIndex)
    frame.pager = pager
    frame.stack = stack
    return frame


@component("Navigation", items=["Workspace", "Statements", "November"])
def breadcrumb(items=()):
    """Breadcrumb trail. Connect a preceding crumb via buttons[index].clicked."""
    frame = panel(horizontal=True)
    frame.buttons = []
    for index, title in enumerate(items):
        if index:
            frame.layout().addWidget(role(Glyph("caret-right", 13), "nav-muted"))
        if index == len(items) - 1:
            current = label(title)
            current.setWordWrap(False)
            frame.layout().addWidget(current)
        else:
            crumb = role(QPushButton(title), "crumb")
            frame.buttons.append(crumb)
            frame.layout().addWidget(crumb)
    frame.layout().addStretch()
    return frame


class SidebarDelegate(QStyledItemDelegate):
    def initStyleOption(self, options, index):
        super().initStyleOption(options, index)
        if self.parent().collapsed:
            options.text = ""


class Sidebar(QListWidget):
    def __init__(self, items, icons, title):
        super().__init__()
        if icons and len(icons) != len(items):
            raise ValueError("Provide one icon per sidebar item")
        self.collapsed = False
        self.header = None
        self.toggle = None
        self.setIconSize(QSize(16, 16))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setItemDelegate(SidebarDelegate(self))
        for i, name in enumerate(items):
            item = QListWidgetItem(name, self)
            item.setSizeHint(QSize(30, 32))
            item.setToolTip(name)
            if icons:
                item._sidebar_glyph = icons[i]
                item.setIcon(icon(icons[i], self.palette().windowText().color()))
        role(self, "nav-list")
        if title:
            self.caption = role(label(title), "sidebar-heading")
            self.header = panel(self.caption, horizontal=True)
            self.header.setParent(self)
            self.header.layout().setContentsMargins(6, 0, 6, 0)
            self.header.layout().addStretch()
            if icons:
                self.toggle = role(
                    action_icon("sidebar-simple", "Collapse sidebar"), "overlay-close"
                )
                self.toggle.setFixedSize(25, 25)
                self.toggle.clicked.connect(self.toggleCollapsed)
                self.header.layout().addWidget(self.toggle)
            self.setViewportMargins(0, 36, 0, 0)
        self.setMouseTracking(True)

    def toggleCollapsed(self):
        # Collapsing text-only navigation would remove its only visible labels.
        if self.toggle is None:
            return
        if self.collapsed:
            self.setMinimumWidth(self.expandedMin)
            self.setMaximumWidth(self.expandedMax)
        else:
            self.expandedMin, self.expandedMax = (
                self.minimumWidth(),
                self.maximumWidth(),
            )
            self.setFixedWidth(48)
        self.collapsed = not self.collapsed
        self.caption.setVisible(not self.collapsed)
        hint = "Expand sidebar" if self.collapsed else "Collapse sidebar"
        self.toggle.setAccessibleName(hint)
        self.toggle.setToolTip(hint)
        self.viewport().update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.header:
            self.header.setGeometry(2, 2, max(20, self.width() - 4), 34)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            for index in range(self.count()):
                item = self.item(index)
                name = getattr(item, "_sidebar_glyph", None)
                if name:
                    item.setIcon(icon(name, self.palette().windowText().color()))


@component(
    "Navigation",
    items=["Overview", "Transactions", "Statements", "Settings"],
    icons=["squares-four", "receipt", "file-text", "gear-six"],
    title="Workspace",
)
def sidebar(items=(), icons=(), title=""):
    """Vertical destinations with optional icons and a collapsible header. Connect currentRowChanged."""
    widget = Sidebar(items, icons, title)
    if widget.count():
        widget.setCurrentRow(0)
    return widget


def _menu(title, items, parent):
    menu = role(QMenu(title, parent), "nav-popup")
    menu.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation)
    for value in items:
        menu.addAction(value)
    return menu


def _inline_menubar(bar, menus):
    bar.setNativeMenuBar(False)
    bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    # Cocoa explicitly hides new native menu bars. Restore normal layout-managed visibility.
    bar.setAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide, False)
    for title, items in menus:
        bar.addMenu(_menu(title, items, bar))
    return bar


@component("Navigation", menus=[["File", ["Open", "Save"]], ["View", ["Refresh"]]])
def menubar(menus=()):
    """Menu bar with (title, action names) pairs. Connect triggered(QAction)."""
    bar = role(QMenuBar(), "menubar")
    return _inline_menubar(bar, menus)


class NavigationMenu(QMenuBar):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        for action in self.actions():
            rect = self.actionGeometry(action)
            glyph_color = (
                self.palette().highlightedText()
                if self.activeAction() is action
                else self.palette().windowText()
            )
            icon("caret-down", glyph_color.color()).paint(
                p, rect.right() - 15, rect.center().y() - 5, 10, 10
            )


@component(
    "Navigation", menus=[["Registers", ["Payroll", "Orders"]], ["Reports", ["Monthly"]]]
)
def navigation_menu(menus=()):
    """Horizontal navigation with nested destinations and triggered(QAction)."""
    bar = NavigationMenu()
    role(bar, "navigation-menu")
    return _inline_menubar(bar, menus)


class DropdownMenuButton(QToolButton):
    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.LayoutDirectionChange:
            # Qt caches the stylesheet's direction-dependent padding.
            self.style().unpolish(self)
            self.style().polish(self)


@component("Actions", title="Actions", items=["Rename", "Archive"])
def dropdown_menu(title="Actions", items=()):
    """Button with an action menu. Connect menu().triggered."""
    widget = role(DropdownMenuButton(), "menu-trigger")
    widget.setText(title)
    widget.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    widget.setMenu(_menu(title, items, widget))
    return widget


@component("Actions", child="Right-click for actions", items=["Copy", "Rename"])
def context_menu(child="", items=()):
    """Attach a context menu to content. Connect contextMenu.triggered."""
    widget = content(child)
    if isinstance(child, str):
        role(widget, "context-target")
        widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        widget.setMinimumHeight(78)
    menu = _menu("", items, widget)
    widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    widget.customContextMenuRequested.connect(
        lambda p: menu.popup(widget.mapToGlobal(p))
    )
    widget.contextMenu = menu
    return widget


class Command(QFrame):
    activated = Signal(str)

    def __init__(self, items):
        super().__init__()
        role(self, "command")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.search = input_(placeholder="Find a command")
        role(self.search, "command-input")
        self.search.setClearButtonEnabled(True)
        self.search.installEventFilter(self)
        self.results = role(QListWidget(), "command-list")
        self.results.addItems(items)
        search_row = panel(
            role(Glyph("magnifying-glass"), "nav-muted"),
            self.search,
            horizontal=True,
            kind="command-search",
        )
        search_row.layout().setContentsMargins(8, 0, 4, 0)
        layout.addWidget(search_row)
        self.empty = role(label("No matching commands"), "nav-muted")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.empty)
        layout.addWidget(self.results)
        self.results.itemClicked.connect(lambda item: self.activated.emit(item.text()))
        self.results.installEventFilter(self)
        self.search.returnPressed.connect(self._activate)
        self.search.textChanged.connect(self._filter)
        self._filter("")

    def _filter(self, term):
        needle = term.casefold()
        unmatched = []
        first = -1
        for index in range(self.results.count()):
            item = self.results.item(index)
            if needle not in item.text().casefold():
                unmatched.append(item)
                continue
            item.setHidden(False)
            if first < 0:
                first = index
        # Qt sends accessibility events for both rows as the selection changes.
        self.results.setCurrentRow(first)
        for item in unmatched:
            item.setHidden(True)
        self.empty.setVisible(first < 0)
        self.results.setVisible(first >= 0)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress:
            if obj is self.results and event.key() in (
                Qt.Key.Key_Return,
                Qt.Key.Key_Enter,
            ):
                self._activate()
                return True
            if obj is self.search and event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                direction = 1 if event.key() == Qt.Key.Key_Down else -1
                i = self.results.currentRow() + direction
                while 0 <= i < self.results.count():
                    if not self.results.item(i).isHidden():
                        self.results.setCurrentRow(i)
                        break
                    i += direction
                return True
        return super().eventFilter(obj, event)

    def _activate(self):
        item = self.results.currentItem()
        if item is not None and not item.isHidden():
            self.activated.emit(item.text())


@component("Actions", items=["Open register", "Export report", "Refresh"])
def command(items=()):
    """Filter actions with the keyboard. Connect activated(str)."""
    return Command(items)
