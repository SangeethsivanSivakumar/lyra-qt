"""Document dashboard with editable local records, traffic chart and navigation."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHeaderView,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from .chart_examples import ChartCard
from .common import label_text, panel, role
from .inputs import button, input_, select
from .navigation import dropdown_menu, tabs
from .sidebar_blocks import FIXTURES, SidebarBlock

COLUMN_KEYS = ("header", "type", "status", "target", "limit", "reviewer")
HEADERS = ("Header", "Section type", "Status", "Target", "Limit", "Reviewer")


class OutlineGrid(QTableWidget):
    """Move the selected outline rows before or after the pointer's drop target."""

    orderRequested = Signal(list, int)

    def dropEvent(self, event):
        if event.source() is not self:
            event.ignore()
            return
        pos = event.position().toPoint()
        target = self.indexAt(pos)
        destination = (
            self.rowCount()
            if not target.isValid()
            else target.row() + int(pos.y() >= self.visualRect(target).center().y())
        )
        selected = sorted(index.row() for index in self.selectionModel().selectedRows())
        self.clearSelection()
        self.orderRequested.emit(selected, destination)
        event.acceptProposedAction()


class DocumentTable(QFrame):
    changed = Signal()

    def __init__(self, rows):
        super().__init__()
        self.rows = [dict(row) for row in rows]
        self.page = 0
        body = QVBoxLayout(self)
        body.setContentsMargins(0, 0, 0, 0)
        self.search = input_(placeholder="Find a section…")
        self.search.setAccessibleName("Find a section")
        self.columns = dropdown_menu("Columns")
        self.add = button("Add section", "outline")
        tools = panel(self.search, self.columns, self.add, horizontal=True)
        body.addWidget(tools)
        self.table = role(OutlineGrid(0, len(HEADERS)), "register-table")
        self.table.setAccessibleName("Document outline")
        self.table.setHorizontalHeaderLabels(HEADERS)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 145)
        self.table.setMinimumHeight(235)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setDragDropMode(QTableWidget.DragDropMode.InternalMove)
        self.table.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.table.orderRequested.connect(self.move_rows)
        body.addWidget(self.table)
        menu = self.columns.menu()
        for i, title in enumerate(HEADERS[1:], 1):
            action = menu.addAction(title)
            action.setCheckable(True)
            action.setChecked(True)
            action.toggled.connect(
                lambda on, col=i: self.table.setColumnHidden(col, not on)
            )
        self.add.clicked.connect(lambda: self._edit(None))
        self.table.cellDoubleClicked.connect(
            lambda row, _: self._edit(self.filtered[self.page * self.page_size + row])
        )
        self.page_picker = select(["10", "20", "50"])
        self.page_picker.setAccessibleName("Rows per page")
        self.page_label = label_text("", "muted")
        self.previous = button("Previous", "outline", "sm")
        self.next = button("Next", "outline", "sm")
        footer = panel(
            self.page_label, self.page_picker, self.previous, self.next, horizontal=True
        )
        footer.layout().setStretch(0, 1)
        body.addWidget(footer)
        self.previous.clicked.connect(lambda: self._turn(-1))
        self.next.clicked.connect(lambda: self._turn(1))
        self.search.textChanged.connect(self._reset)
        self.page_picker.currentTextChanged.connect(self._reset)
        self._reset()

    def _reset(self):
        self.page = 0
        self._turn(0)

    def _turn(self, step):
        term = self.search.text().casefold()
        self.filtered = [
            row
            for row in self.rows
            if any(term in str(row.get(k, "")).casefold() for k in COLUMN_KEYS)
        ]
        self.page_size = int(self.page_picker.currentText())
        last = max(0, (len(self.filtered) - 1) // self.page_size)
        self.page = max(0, min(last, self.page + step))
        window = self.filtered[
            self.page * self.page_size : (self.page + 1) * self.page_size
        ]
        self.table.setRowCount(len(window))
        for i, row in enumerate(window):
            for j, k in enumerate(COLUMN_KEYS):
                self.table.setItem(i, j, QTableWidgetItem(str(row.get(k, ""))))
        self.page_label.setText(
            f"{len(self.filtered)} sections   ·   {self.page + 1} / {last + 1}"
        )
        self.previous.setEnabled(self.page > 0)
        self.next.setEnabled(self.page < last)

    def move_rows(self, selected, destination):
        start = self.page * self.page_size
        visible = self.filtered[start : start + self.table.rowCount()]
        if not selected or destination < 0 or destination > len(visible):
            return
        selected = set(selected)
        moving = [row for i, row in enumerate(visible) if i in selected]
        kept = [row for i, row in enumerate(visible) if i not in selected]
        insert = sum(i not in selected for i in range(destination))
        reordered = iter(kept[:insert] + moving + kept[insert:])
        positions = {id(row) for row in visible}
        self.rows = [
            next(reordered) if id(row) in positions else row for row in self.rows
        ]
        self._turn(0)
        self.changed.emit()

    def _edit(self, row):
        dialog = QDialog(self)
        dialog.setWindowTitle("Edit section" if row is not None else "Add section")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QFormLayout(dialog)
        editors = {}
        for k, title in zip(COLUMN_KEYS, HEADERS):
            field = input_(str(row.get(k, "")) if row else "")
            layout.addRow(title, field)
            editors[k] = field
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        save = buttons.button(QDialogButtonBox.StandardButton.Save)
        save.setEnabled(bool(editors["header"].text().strip()))
        editors["header"].textChanged.connect(
            lambda value: save.setEnabled(bool(value.strip()))
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)

        def commit():
            entry = {key: edit.text() for key, edit in editors.items()}
            if row is None:
                self.rows.append(entry)
            else:
                row.update(entry)
            self._turn(0)
            self.changed.emit()

        dialog.accepted.connect(commit)
        dialog.open()


class Dashboard(SidebarBlock):
    def __init__(self, *, rows=None, traffic=None):
        fixture = FIXTURES["dashboard-01"]
        scroller = role(QScrollArea(), "scroll-panel")
        scroller.setFrameShape(QFrame.Shape.NoFrame)
        scroller.setWidgetResizable(True)
        main = panel(kind="dashboard-body", padding=12)
        metric_grid = QGridLayout()
        self.metrics = []
        for i, (label, value, change) in enumerate(
            (
                ("Total revenue", "$1,250.00", "+12.5%"),
                ("New customers", "1,234", "−20%"),
                ("Active accounts", "45,678", "+12.5%"),
                ("Growth rate", "4.5%", "+4.5%"),
            )
        ):
            metric = panel(
                label_text(label, "muted"),
                label_text(value, "block-metric"),
                label_text(change, "field-label"),
                kind="example-card",
                padding=12,
            )
            metric_grid.addWidget(metric, i // 2, i % 2)
            self.metrics.append(metric)
        main.layout().addLayout(metric_grid)
        chart = ChartCard(
            "chart-area-interactive",
            title="Total Visitors",
            data=traffic,
        )
        chart.setMinimumHeight(255)
        main.layout().addWidget(chart)
        records = DocumentTable(fixture["records"] if rows is None else rows)
        sections = tabs()
        sections.setUsesScrollButtons(True)
        role(records, "dashboard-body")
        sections.setAccessibleName("Document sections")
        sections.addTab(records, "Outline")
        for title in ("Past Performance", "Key Personnel", "Focus Documents"):
            sections.addTab(role(QFrame(), "block-placeholder"), title)
        main.layout().addWidget(sections)
        scroller.setWidget(main)
        super().__init__("dashboard-01", content=scroller)
        self.sections = sections
        self.records = records
        self.traffic = chart
