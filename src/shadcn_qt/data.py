from PySide6.QtCore import (
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QStandardItem,
    QStandardItemModel,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QFrame,
    QHeaderView,
    QLabel,
    QRadioButton,
    QStackedWidget,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from .common import component, label_text, panel, role
from .inputs import button, input_

_TABLE_EXAMPLE = {
    "headers": ["Register", "Owner", "Entries"],
    "rows": [
        ["Payroll", "Accounts", 24],
        ["Orders", "Operations", 18],
        ["Canteen", "Purchasing", 11],
        ["Dispatch", "Logistics", 8],
    ],
}


def _style_table(view):
    role(view, "register-table")
    view.setMouseTracking(True)
    view.setShowGrid(False)
    view.setWordWrap(False)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.verticalHeader().hide()
    view.verticalHeader().setDefaultSectionSize(34)
    header = view.horizontalHeader()
    header.setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    header.setFixedHeight(40)
    header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    header.setStretchLastSection(False)
    header.setHighlightSections(False)
    # Header-only sizing keeps external and lazy models untouched until display.
    for col in range(header.count()):
        view.setColumnWidth(col, max(header.sectionSizeHint(col) + 10, 86))
    header.setStretchLastSection(True)


@component("Data", **_TABLE_EXAMPLE)
def table(headers=(), rows=()):
    """Read-only table. Use setItem() to update individual cells."""
    widget = QTableWidget(len(rows), len(headers))
    widget.setHorizontalHeaderLabels(headers)
    for index, row in enumerate(rows):
        if len(row) != len(headers):
            raise ValueError("Row length must match the headers")
        for col, value in enumerate(row):
            cell = QTableWidgetItem()
            cell.setData(Qt.ItemDataRole.DisplayRole, value)
            if isinstance(value, (int, float)):
                cell.setTextAlignment(
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                )
            widget.setItem(index, col, cell)
    for col in range(len(headers)):
        if rows and all(isinstance(row[col], (int, float)) for row in rows):
            widget.horizontalHeaderItem(col).setTextAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
    _style_table(widget)
    return widget


class _TableSummary(QLabel):
    def __init__(self, proxy):
        super().__init__()
        self.proxy = proxy
        role(self, "table-summary")
        source = proxy.sourceModel()
        for model in (proxy, source):
            for signal in (model.rowsInserted, model.rowsRemoved, model.modelReset):
                signal.connect(self.refresh)
        self.refresh()

    def refresh(self, *args):
        source = self.proxy.sourceModel()
        total = source.rowCount(QModelIndex()) if source is not None else 0
        shown = self.proxy.rowCount()
        noun = "row" if total == 1 else "rows"
        self.setText(
            f"{shown} of {total} {noun}" if shown != total else f"{total} {noun}"
        )


@component("Data", **_TABLE_EXAMPLE)
def data_table(headers=(), rows=(), model=None):
    """Searchable, sortable view. Pass an existing QAbstractItemModel or headers and rows."""
    view = QTableView()
    if model is None:
        rows = tuple(rows)
        model = QStandardItemModel(0, len(headers), view)
        model.setHorizontalHeaderLabels(headers)
        for row in rows:
            if len(row) != len(headers):
                raise ValueError("Row length must match the headers")
            items = []
            for value in row:
                cell = QStandardItem()
                cell.setData(value, Qt.ItemDataRole.DisplayRole)
                if isinstance(value, (int, float)):
                    cell.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                items.append(cell)
            model.appendRow(items)
        for col in range(len(headers)):
            if rows and all(isinstance(row[col], (int, float)) for row in rows):
                model.setHeaderData(
                    col,
                    Qt.Orientation.Horizontal,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    Qt.ItemDataRole.TextAlignmentRole,
                )
    proxy = QSortFilterProxyModel(view)
    proxy.setSourceModel(model)
    proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    proxy.setFilterKeyColumn(-1)
    view.setModel(proxy)
    _style_table(view)
    view.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
    view.setSortingEnabled(True)
    search = input_(placeholder="Filter rows…")
    search.setAccessibleName("Filter table rows")
    search.setClearButtonEnabled(True)
    search.textChanged.connect(proxy.setFilterFixedString)
    summary = _TableSummary(proxy)
    frame = panel(search, view, summary)
    frame.layout().setSpacing(10)
    frame.layout().setStretch(1, 1)
    frame.search, frame.view, frame.model, frame.proxy = search, view, model, proxy
    return frame


@component(
    "Data",
    categories=["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"],
    series={
        "Received": [24, 38, 31, 44, 40, 52],
        "Dispatched": [20, 30, 28, 35, 33, 48],
    },
    title="Monthly orders",
)
def chart(categories=(), series=None, title=""):
    """Grouped bar chart. Supply category labels and a mapping of series names to numbers."""
    from .bar_chart import grouped_bars

    return grouped_bars(categories, series, title)


class _ChoiceRow:
    def hitButton(self, pos):
        return self.rect().contains(pos)


class _SingleChoice(_ChoiceRow, QRadioButton):
    pass


class _MultipleChoice(_ChoiceRow, QCheckBox):
    pass


class Questionnaire(QFrame):
    submitted = Signal(dict)

    def __init__(self, questions):
        super().__init__()
        role(self, "questionnaire")
        self.questions = list(questions)
        self.step = label_text("", "muted")
        self.readers = []
        self.pages = QStackedWidget()
        self.previous = button("Back", "outline")
        self.next = button("Next")
        self.previous.clicked.connect(
            lambda: self.pages.setCurrentIndex(self.pages.currentIndex() - 1)
        )
        self.next.clicked.connect(self._advance)
        for q in self.questions:
            page = panel(label_text(q["title"], "title"))
            kind = q.get("type", "text")
            if kind == "text":
                editor = input_()
                editor.textChanged.connect(self._refresh)
                reader = editor.text
            elif kind == "single":
                editor = panel()
                editor.group = QButtonGroup(editor)
                for title in q["options"]:
                    option = role(_SingleChoice(title), "answer-row")
                    editor.group.addButton(option)
                    editor.layout().addWidget(option)
                editor.group.buttonToggled.connect(self._refresh)

                def reader(group=editor.group):
                    return group.checkedButton().text() if group.checkedButton() else ""
            elif kind == "multiple":
                choices = [role(_MultipleChoice(v), "answer-row") for v in q["options"]]
                for choice in choices:
                    choice.toggled.connect(self._refresh)
                editor = panel(*choices)

                def reader(items=choices):
                    return [v.text() for v in items if v.isChecked()]
            else:
                raise ValueError(f"Unknown question type {kind!r}")
            page.layout().addWidget(editor)
            self.pages.addWidget(page)
            self.readers.append(reader)
        keys = [q["id"] for q in self.questions]
        if len(keys) != len(set(keys)):
            raise ValueError("Question IDs must be unique")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        layout.addWidget(self.step)
        layout.addWidget(self.pages)
        navigation = panel(horizontal=True)
        navigation.layout().addWidget(self.previous)
        navigation.layout().addStretch()
        navigation.layout().addWidget(self.next)
        layout.addWidget(navigation)
        self.pages.currentChanged.connect(self._refresh)
        self._refresh()

    def answers(self):
        return {q["id"]: read() for q, read in zip(self.questions, self.readers)}

    def _refresh(self, *unused):
        index = self.pages.currentIndex()
        self.step.setText(
            f"Question {index + 1} of {len(self.questions)}" if index >= 0 else ""
        )
        self.previous.setEnabled(index > 0)
        self.next.setText("Submit" if index == len(self.questions) - 1 else "Next")
        self.next.setEnabled(
            index >= 0
            and (
                self.questions[index].get("optional", False)
                or bool(self.readers[index]())
            )
        )

    def _advance(self):
        index = self.pages.currentIndex()
        if index + 1 < self.pages.count():
            self.pages.setCurrentIndex(index + 1)
        else:
            self.submitted.emit(self.answers())


@component(
    "Forms",
    questions=[
        {
            "id": "shift",
            "title": "Choose a shift",
            "type": "single",
            "options": ["Day", "Night"],
        },
        {"id": "note", "title": "Any notes?", "optional": True},
    ],
)
def questionnaire(questions=()):
    """Multi-step text, single- or multiple-choice form. Connect submitted(dict)."""
    return Questionnaire(questions)
