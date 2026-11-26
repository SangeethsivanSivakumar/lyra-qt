"""Composed native navigation layouts for the shadcn sidebar blocks."""

import json

from PySide6.QtCore import QEvent, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QBoxLayout,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLayout,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from .common import ReturnAction, action_icon, label_text, panel, role, valid_email
from .inputs import button, calendar, input_, select, switch
from .navigation import dropdown_menu
from .theme import ASSETS, icon

FIXTURES = json.loads((ASSETS / "blocks.json").read_text(encoding="utf-8"))
ICON_NAMES = {
    "TerminalIcon": "terminal-window",
    "FileTextIcon": "file-text",
    "GearIcon": "gear-six",
    "SquaresFourIcon": "squares-four",
    "ChartBarIcon": "chart-bar",
    "TrayIcon": "tray",
    "StackIcon": "stack",
    "MagnifyingGlassIcon": "magnifying-glass",
    "BookOpenIcon": "file-text",
    "MapTrifoldIcon": "layout",
    "PaperPlaneTiltIcon": "arrow-up-right",
    "CalendarIcon": "rows",
    "CommandIcon": "squares-four",
    "FolderIcon": "stack",
}


def workspace_placeholder():
    """Upstream block pages leave replaceable content panels in the main area."""
    tiles = panel(horizontal=True)
    for _ in range(3):
        tile = role(QFrame(), "block-placeholder")
        tile.setMinimumHeight(54)
        tiles.layout().addWidget(tile)
    sheet = role(QFrame(), "block-placeholder")
    frame = panel(tiles, sheet, padding=14)
    frame.layout().setStretch(1, 1)
    return frame


class NavigationRail(QFrame):
    selected = Signal(str)
    subscribed = Signal(str)

    def __init__(self, slug, fixture):
        super().__init__()
        self.slug = slug
        self.fixture = fixture
        role(self, "block-rail")
        self.setFixedWidth(202)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(9, 10, 9, 10)
        self.box.setSpacing(6)
        self.tree = role(QTreeWidget(), "block-tree")
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.setAccessibleName("Navigation")
        self.tree.setUniformRowHeights(True)
        self.tree.currentItemChanged.connect(self._current)
        self.icons = []
        self.search = None
        self.header_widgets = []
        choices = fixture.get("teams") or fixture.get("versions")
        if choices:
            labels = [x if isinstance(x, str) else x["name"] for x in choices]
            self.workspace = select(labels)
            self.workspace.setAccessibleName(
                "Version" if "versions" in fixture else "Workspace"
            )
            self.workspace.currentTextChanged.connect(self.selected)
            self._header(self.workspace)
        else:
            title = {
                "sidebar-09": "Mail",
                "sidebar-11": "Files",
                "sidebar-12": "Calendar",
                "sidebar-13": "Settings",
                "dashboard-01": "Acme Inc.",
            }.get(slug, "Acme Inc." if fixture.get("user") else "Documentation")
            self._header(label_text(title, "card-heading"))
        if slug in (
            "sidebar-01",
            "sidebar-02",
            "sidebar-05",
            "sidebar-09",
            "sidebar-14",
        ):
            self.search = input_(placeholder="Search…")
            self.search.setAccessibleName(
                "Search messages" if slug == "sidebar-09" else "Filter navigation"
            )
            if slug != "sidebar-09":
                self.search.textChanged.connect(self._filter)
            self._header(self.search)
        if "calendars" in fixture:
            self.calendar = calendar()
            self.calendar.selectionChanged.connect(
                lambda: self.selected.emit(
                    self.calendar.selectedDate().toString(Qt.DateFormat.ISODate)
                )
            )
            self._header(self.calendar)
            self.setFixedWidth(228)
        self.box.addWidget(self.tree, 1)
        sections = (
            ("navMain", ""),
            ("projects", "Projects"),
            ("documents", "Documents"),
            ("navSecondary", ""),
            ("navClouds", "Cloud"),
            ("favorites", "Favorites"),
            ("workspaces", "Workspaces"),
            ("nav", ""),
        )
        for key, section in sections:
            if key in fixture:
                parent = self._node(section) if section else None
                for item in fixture[key]:
                    self._add(item, parent)
        if "tree" in fixture:
            changes = self._node("Changes")
            for row in fixture["changes"]:
                self._node(row["file"] + "   " + row["state"], changes)
            changes.setExpanded(True)
            files = self._node("Files")
            files.setExpanded(True)
            for item in fixture["tree"]:
                self._file(item, files)
        for group in fixture.get("calendars", []):
            root = self._node(group["name"])
            root.setExpanded(True)
            for name in group["items"]:
                child = self._node(name, root)
                child.setCheckState(0, Qt.CheckState.Checked)
        if slug in ("sidebar-01", "sidebar-03", "sidebar-04", "sidebar-14"):
            self.tree.expandAll()
            self.tree.setItemsExpandable(False)
            self.tree.setRootIsDecorated(False)
        if slug == "sidebar-02":
            self.tree.expandAll()
        if slug == "sidebar-05":
            self.tree.topLevelItem(1).setExpanded(True)
        if slug == "sidebar-06":
            self.tree.setRootIsDecorated(False)
            self.tree.setItemsExpandable(False)
            self.tree.setColumnCount(2)
            self.tree.header().setStretchLastSection(False)
            self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
            self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
            self.tree.setColumnWidth(1, 17)
            for node, _ in self.icons:
                if node.childCount():
                    node.setText(1, "›")
            self.tree.itemClicked.connect(self._submenu)
            self.tree.itemActivated.connect(self._submenu)
            email = input_(placeholder="Email address")
            email.setAccessibleName("Subscription email")
            subscribe = button("Subscribe")
            subscribe.setEnabled(False)
            email.textChanged.connect(
                lambda value: subscribe.setEnabled(valid_email(value.strip()))
            )
            subscribe.clicked.connect(
                lambda: self.subscribed.emit(email.text().strip())
            )
            ReturnAction(email, subscribe.click)
            self._header(
                panel(
                    label_text("Subscribe to updates", "field-label"), email, subscribe
                )
            )
        if "calendars" in fixture:
            add = button("New Calendar", "outline", "sm")
            add.clicked.connect(self._new_calendar)
            self._header(add)
        if fixture.get("user"):
            profile = dropdown_menu(
                fixture["user"]["name"], ["Account", "Notifications", "Sign out"]
            )
            profile.menu().triggered.connect(lambda act: self.selected.emit(act.text()))
            self._header(profile)
        self.mini = QListWidget()
        self.mini.setAccessibleName("Collapsed navigation")
        self.mini.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for i in range(self.tree.topLevelItemCount()):
            node = self.tree.topLevelItem(i)
            item = QListWidgetItem(node.icon(0), "", self.mini)
            item.setData(Qt.ItemDataRole.UserRole, node.text(0))
            item.setToolTip(node.text(0))
            item.setData(Qt.ItemDataRole.AccessibleTextRole, node.text(0))
        self.mini.currentItemChanged.connect(self._mini_select)
        self.box.addWidget(self.mini)
        self.mini.hide()
        self.regular_width = self.width()

    def _new_calendar(self):
        dialog = QInputDialog(self)
        dialog.setWindowTitle("New Calendar")
        dialog.setLabelText("Calendar name")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        def add_calendar(name):
            if name.strip():
                group = self.tree.topLevelItem(0)
                node = self._node(name.strip(), group)
                node.setCheckState(0, Qt.CheckState.Checked)
                group.setExpanded(True)
                self.tree.setCurrentItem(node)

        dialog.textValueSelected.connect(add_calendar)
        dialog.open()

    def _header(self, widget):
        self.box.addWidget(widget)
        self.header_widgets.append(widget)

    def _node(self, text, parent=None, glyph="file-text"):
        node = QTreeWidgetItem(self.tree if parent is None else parent, [text])
        self.icons.append((node, glyph))
        node.setIcon(0, icon(glyph, self.palette().windowText().color()))
        return node

    def _add(self, item, parent):
        node = self._node(
            item.get("title") or item["name"],
            parent,
            ICON_NAMES.get(
                item.get("icon"),
                "stack" if item.get("items") or item.get("pages") else "file-text",
            ),
        )
        for child in item.get("items", item.get("pages", [])):
            self._add(child, node)
        node.setExpanded(bool(item.get("isActive")))

    def _file(self, entry, parent):
        if isinstance(entry, str):
            node = self._node(entry, parent)
            if entry == "button.tsx":
                self.tree.setCurrentItem(node)
        else:
            node = self._node(entry[0], parent, "stack")
            node.setExpanded(entry[0] in ("components", "ui"))
            for child in entry[1:]:
                self._file(child, node)

    def _current(self, item, previous):
        if item is not None and not (self.slug == "sidebar-06" and item.childCount()):
            self.selected.emit(item.text(0))

    def _submenu(self, item, column):
        if not item.childCount():
            return
        menu = QMenu(self)
        for i in range(item.childCount()):
            menu.addAction(item.child(i).text(0))
        menu.triggered.connect(lambda act: self.selected.emit(act.text()))
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.popup(
            self.tree.viewport().mapToGlobal(
                self.tree.visualItemRect(item).bottomLeft()
            )
        )

    def _mini_select(self, current, previous):
        if current:
            self.tree.setCurrentItem(self.tree.topLevelItem(self.mini.row(current)))

    def _filter(self, query):
        def visit(item):
            match = query.casefold() in item.text(0).casefold()
            children = [visit(item.child(i)) for i in range(item.childCount())]
            visible = match or any(children)
            item.setHidden(not visible)
            if any(children) and query:
                item.setExpanded(True)
            return visible

        for i in range(self.tree.topLevelItemCount()):
            visit(self.tree.topLevelItem(i))

    def collapse(self, on):
        if on and self.tree.currentItem() is not None:
            node = self.tree.currentItem()
            while node.parent():
                node = node.parent()
            with QSignalBlocker(self.mini):
                self.mini.setCurrentRow(self.tree.indexOfTopLevelItem(node))
        for item in [self.tree, *self.header_widgets]:
            item.setVisible(not on)
        self.mini.setVisible(on)
        self.setFixedWidth(54 if on else self.regular_width)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "icons"):
            for node, glyph in self.icons:
                node.setIcon(0, icon(glyph, self.palette().windowText().color()))
            if hasattr(self, "mini"):
                for i in range(self.mini.count()):
                    self.mini.item(i).setIcon(self.tree.topLevelItem(i).icon(0))


class SidebarBlock(QFrame):
    navigated = Signal(str)

    def __init__(self, slug, *, content=None):
        super().__init__()
        self.slug = slug
        data = FIXTURES[slug]
        role(self, "example-card")
        self.compact = False
        outer = QVBoxLayout(self)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        row = QHBoxLayout()
        row.setContentsMargins(
            7, 7, 7, 7
        ) if slug == "sidebar-04" else row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8 if slug in ("sidebar-04", "sidebar-08") else 0)
        self.rail = NavigationRail(slug, data)
        self.trigger = action_icon("sidebar-simple", "Toggle sidebar")
        self.trigger.setCheckable(True)
        self.trigger.toggled.connect(self._collapse)
        title = (
            "Inbox"
            if slug == "sidebar-09"
            else "Dashboard"
            if slug == "dashboard-01"
            else "Workspace"
        )
        if slug == "sidebar-11" and self.rail.tree.currentItem():
            title = self.rail.tree.currentItem().text(0)
        self.breadcrumb = label_text(title, "card-heading")
        toolbar = panel(self.trigger, self.breadcrumb, horizontal=True, padding=6)
        toolbar.layout().addStretch()
        self.toolbar = role(toolbar, "block-toolbar")
        toolbar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if slug == "sidebar-10":
            actions = [a["label"] for group in data["pageActions"] for a in group]
            pop = dropdown_menu("Page actions", actions)
            pop.menu().triggered.connect(lambda a: self._navigate(a.text()))
            toolbar.layout().addWidget(pop)
        self.body = panel()
        self.body.layout().setSpacing(0)
        if slug == "sidebar-16":
            outer.addWidget(toolbar)
        else:
            self.body.layout().addWidget(toolbar)
        self.workspace_content = (
            content if content is not None else workspace_placeholder()
        )
        self.body.layout().addWidget(self.workspace_content, 1)
        self.rail.selected.connect(self._navigate)
        if slug != "sidebar-14":
            row.addWidget(self.rail)
        row.addWidget(self.body, 1)
        if slug == "sidebar-14":
            row.addWidget(self.rail)
        if slug == "sidebar-15":
            self.secondary = NavigationRail("sidebar-12", data["right"])
            self.secondary.selected.connect(self._navigate)
            self.calendar_toggle = button("Calendar", "outline", "sm")
            self.calendar_toggle.setCheckable(True)
            self.calendar_toggle.toggled.connect(self._calendar_panel)
            toolbar.layout().addWidget(self.calendar_toggle)
            self.calendar_toggle.hide()
            self.secondary.selected.connect(
                lambda _: self.calendar_toggle.setChecked(False)
            )
            row.addWidget(self.secondary)
        outer.addLayout(row)
        self.columns = row
        self.resize(self.sizeHint())

    def _navigate(self, name):
        self.breadcrumb.setText(name)
        self.navigated.emit(name)
        if self.compact:
            self.trigger.setChecked(True)

    def sizeHint(self):
        return super().sizeHint().expandedTo(QSize(760, 460))

    def _calendar_panel(self, opened):
        self.secondary.setVisible(opened or not self.calendar_toggle.isVisibleTo(self))
        if self.compact:
            if opened:
                self.trigger.setChecked(True)
            self.workspace_content.setVisible(not opened and self.trigger.isChecked())

    def minimumSizeHint(self):
        return QSize(260, 180)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = event.size().width() < (750 if self.slug == "sidebar-15" else 620)
        if compact == self.compact:
            return
        self.compact = compact
        if compact:
            self.body.layout().insertWidget(
                0 if self.slug == "sidebar-16" else 1, self.rail, 1
            )
        else:
            self.columns.insertWidget(
                self.columns.count() if self.slug == "sidebar-14" else 0, self.rail
            )
        if hasattr(self, "secondary"):
            self.calendar_toggle.setVisible(compact)
            if compact:
                self.body.layout().insertWidget(2, self.secondary, 1)
                self.secondary.setMinimumWidth(0)
                self.secondary.setMaximumWidth(16777215)
            else:
                self.columns.addWidget(self.secondary)
                self.secondary.setFixedWidth(self.secondary.regular_width)
            self.calendar_toggle.setChecked(False)
            self.secondary.setVisible(not compact)
        self.trigger.setChecked(compact)
        self._collapse(compact)

    def _collapse(self, on):
        if self.compact:
            if hasattr(self, "calendar_toggle") and not on:
                self.calendar_toggle.setChecked(False)
            self.rail.collapse(False)
            self.rail.setMinimumWidth(0)
            self.rail.setMaximumWidth(16777215)
            self.rail.setVisible(not on)
            self.workspace_content.setVisible(on)
        elif self.slug in (
            "sidebar-07",
            "sidebar-08",
            "sidebar-09",
            "sidebar-16",
            "dashboard-01",
        ):
            self.rail.show()
            self.rail.collapse(on)
        else:
            self.rail.setFixedWidth(self.rail.regular_width)
            self.rail.setVisible(not on)
        if not self.compact:
            self.workspace_content.show()
        self.trigger.setAccessibleName("Expand sidebar" if on else "Collapse sidebar")


class MailBlock(SidebarBlock):
    def __init__(self, *, content=None):
        pane = panel(horizontal=True, padding=8)
        super().__init__("sidebar-09", content=pane)
        data = FIXTURES["sidebar-09"]
        self.mail_folders = [item["title"] for item in data["navMain"]]
        self.folder_index = 0
        self.unreads = switch("Unreads")
        self.toolbar.layout().addWidget(self.unreads)
        self.mail_list = QListWidget()
        self.mail_list.setAccessibleName("Messages")
        self.mail_list.setMaximumWidth(230)
        self.message_text = label_text("")
        self.message_text.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.message_text.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        for mail in data["mails"]:
            item = QListWidgetItem(
                mail["name"] + "\n" + mail["subject"], self.mail_list
            )
            item.setData(Qt.ItemDataRole.UserRole, mail)
        self.mail_list.currentItemChanged.connect(self._read_mail)
        self.mail_list.setCurrentRow(0)
        reader = content if content is not None else self.message_text
        if content is not None:
            self.message_text.setParent(self)
            self.message_text.hide()
        pane.layout().addWidget(self.mail_list)
        pane.layout().addWidget(reader, 1)
        self.rail.search.textChanged.connect(self._filter_mail)
        self.unreads.toggled.connect(
            lambda _: self._filter_mail(self.rail.search.text())
        )

    def _filter_mail(self, query):
        matches = []
        hidden = []
        for index in range(self.mail_list.count()):
            item = self.mail_list.item(index)
            mail = item.data(Qt.ItemDataRole.UserRole)
            visible = any(
                query.casefold() in mail[key].casefold()
                for key in ("name", "email", "subject", "teaser")
            )
            # The upstream demo samples messages for each folder. Keep samples stable on revisit.
            if self.folder_index:
                visible &= (index + self.folder_index) % len(self.mail_folders) in (
                    0,
                    1,
                )
            if self.unreads.isChecked():
                visible &= index % 2 == 0
            if visible:
                item.setHidden(False)
                matches.append(item)
            else:
                hidden.append(item)
        first = next(iter(matches), None)
        self.mail_list.setCurrentItem(first)
        for item in hidden:
            item.setHidden(True)
        if first is None:
            self.message_text.clear()

    def _read_mail(self, item, previous):
        if item:
            m = item.data(Qt.ItemDataRole.UserRole)
            self.message_text.setText(
                f"{m['subject']}\n\n{m['name']} <{m['email']}>\n{m['date']}\n\n{m['teaser']}"
            )

    def _navigate(self, name):
        if name in self.mail_folders:
            self.folder_index = self.mail_folders.index(name)
            self._filter_mail(self.rail.search.text())
        super()._navigate(name)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "mail_list"):
            self.workspace_content.layout().setDirection(
                QBoxLayout.Direction.TopToBottom
                if self.compact
                else QBoxLayout.Direction.LeftToRight
            )
            self.mail_list.setMaximumWidth(16777215 if self.compact else 230)


class SettingsBlock(QFrame):
    def __init__(self, *, content=None):
        super().__init__()
        self.dialog = QDialog(self)
        self.dialog.setWindowTitle("Settings")
        self.dialog.resize(680, 445)
        self.dialog.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation)
        row = QHBoxLayout(self.dialog)
        rail = NavigationRail("sidebar-13", FIXTURES["sidebar-13"])
        heading = label_text("Messages & media", "card-heading")
        rail.selected.connect(heading.setText)
        rail.tree.setCurrentItem(
            rail.tree.findItems(heading.text(), Qt.MatchFlag.MatchExactly)[0]
        )
        row.addWidget(rail)
        main = panel(
            heading,
            content if content is not None else workspace_placeholder(),
            padding=12,
        )
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.dialog.reject)
        main.layout().addWidget(close)
        row.addWidget(main, 1)
        layout = QVBoxLayout(self)
        self.trigger = button("Open settings", "outline")
        self.trigger.clicked.connect(self.dialog.open)
        layout.addWidget(self.trigger, 0, Qt.AlignmentFlag.AlignCenter)
