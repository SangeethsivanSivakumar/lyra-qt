from PySide6.QtCore import QDate, QEvent, QRectF, QRegularExpression, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
    QRegularExpressionValidator,
    QTextCharFormat,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCalendarWidget,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListView,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QSlider,
    QTableView,
    QToolButton,
    QWidget,
)

from .common import component, content, label_text, panel, role
from .theme import colors, icon


@component("Actions", text="Save", variant="default")
def button(text="Button", variant="default", size="default"):
    """Trigger an action. Connect clicked to your handler."""
    variants = {
        "default": "primary",
        "outline": "outline",
        "secondary": "secondary",
        "ghost": "ghost",
        "destructive": "destructive",
        "link": "link",
    }
    if variant not in variants:
        raise ValueError(f"variant must be one of {', '.join(variants)}")
    heights = {"xs": 24, "sm": 28, "default": 32, "lg": 36}
    if size not in heights:
        raise ValueError(f"size must be one of {', '.join(heights)}")
    widget = role(QPushButton(text), variants[variant])
    widget.setProperty("controlSize", size)
    widget.setFixedHeight(heights[size])
    widget.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return widget


@component("Actions", items=["Save", "Cancel"])
def button_group(items=()):
    """Place adjacent action buttons in one row. Pass buttons to keep their signals."""
    row = panel(
        *(button(v, "outline") if isinstance(v, str) else v for v in items),
        horizontal=True,
    )
    row.layout().setAlignment(
        Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter
    )
    row.layout().setSpacing(0)
    for i in range(1, row.layout().count()):
        row.layout().itemAt(i).widget().setProperty("joined", True)
    row.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return row


@component("Forms", placeholder="Employee name")
def input_(text="", placeholder=""):
    """Single-line text editor. Read text() or connect textChanged."""
    editor = QLineEdit(text)
    editor.setFixedHeight(32)
    editor.setPlaceholderText(placeholder)
    return editor


@component("Forms", placeholder="Enter notes")
def textarea(text="", placeholder=""):
    """Multiline plain text editor with textChanged and toPlainText()."""
    editor = QPlainTextEdit()
    editor.setPlainText(text)
    editor.setMinimumHeight(72)
    editor.setPlaceholderText(placeholder)
    return editor


@component("Forms", text="Include archived")
def checkbox(text="", checked=False):
    """Checkbox with a boolean toggled signal."""
    widget = QCheckBox(text)
    widget.setChecked(checked)
    return widget


class Switch(QCheckBox):
    def sizeHint(self):
        return QSize(
            45 + self.fontMetrics().horizontalAdvance(self.text()),
            max(28, self.fontMetrics().height() + 6),
        )

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = (self.height() - 18) / 2
        t = _tokens(self)
        if not self.isEnabled():
            p.setOpacity(0.5)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        x = self.width() - 35 if rtl else 2
        p.setPen(_ink(t["ring"]) if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(_ink(t["primary" if self.isChecked() else "input"]))
        p.drawRoundedRect(QRectF(x, y, 32, 18), 9, 9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(
            _ink(t["primary-foreground"]) if self.isChecked() else QColor("white")
        )
        p.drawEllipse(QRectF(x + (15 if self.isChecked() != rtl else 1), y + 1, 16, 16))
        p.setPen(_ink(t["foreground"]))
        area = (
            self.rect().adjusted(0, 0, -42, 0)
            if rtl
            else self.rect().adjusted(42, 0, 0, 0)
        )
        align = Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft
        p.drawText(area, align | Qt.AlignmentFlag.AlignVCenter, self.text())


@component("Forms", text="Enable reminders", checked=True)
def switch(text="", checked=False):
    """Two-state switch with QCheckBox keyboard behavior and toggled(bool)."""
    widget = Switch(text)
    widget.setChecked(checked)
    return widget


def _choices(items, current, editable=False, native=False):
    widget = QComboBox()
    widget.setFixedHeight(32)
    if not native:
        view = QListView()
        role(view, "choices")
        view.setUniformItemSizes(True)
        view.setTextElideMode(Qt.TextElideMode.ElideRight)
        widget.setView(view)
    widget.addItems(items)
    widget.setEditable(editable)
    if editable:
        widget.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        widget.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        widget.completer().setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    if current is not None:
        index = widget.findText(current)
        if index < 0:
            raise ValueError(f"Unknown choice {current!r}")
        widget.setCurrentIndex(index)
    return widget


@component("Forms", items=["Open", "Paid", "Void"], current="Paid")
def select(items=(), current=None):
    """Single-choice dropdown. Connect currentTextChanged."""
    return _choices(items, current)


@component("Forms", items=["Day", "Night"])
def native_select(items=(), current=None):
    """Use Qt's standard noneditable combo box for selection."""
    return _choices(items, current, native=True)


@component("Forms", items=["Accounts", "Canteen", "Payroll"])
def combobox(items=(), current=None):
    """Editable dropdown with case-insensitive substring completion."""
    return _choices(items, current, editable=True)


@component("Forms", items=["Daily", "Weekly"], current="Daily")
def radio_group(items=(), current=None):
    """Exclusive choices. Connect group.buttonClicked or read group.checkedButton()."""
    widget = panel()
    widget.layout().setSpacing(8)
    widget.group = QButtonGroup(widget)
    if current is not None and current not in items:
        raise ValueError(f"Unknown choice {current!r}")
    for value in items:
        option = QRadioButton(value)
        widget.group.addButton(option)
        widget.layout().addWidget(option)
        option.setChecked(value == current)
    return widget


def _tokens(widget):
    owner = widget
    while owner is not None:
        mode = owner.property("shadcnMode")
        if mode in ("light", "dark"):
            return colors(mode)
        owner = owner.parentWidget()
    mode = QApplication.instance().property("shadcnMode")
    if mode is None:
        mode = "dark" if widget.palette().base().color().lightness() < 128 else "light"
    return colors(mode)


def _ink(token):
    if token.startswith("rgba("):
        return QColor(*map(int, token[5:-1].split(",")))
    return QColor(token)


class OtpEdit(QLineEdit):
    """A single accessible input with visible digit slots and native editing commands."""

    def __init__(self, length):
        super().__init__()
        self.setMaxLength(length)
        self.setAccessibleName("One-time code")
        self.setAccessibleDescription(f"Enter {length} digits")
        self.setInputMethodHints(Qt.InputMethodHint.ImhDigitsOnly)
        self.setValidator(
            QRegularExpressionValidator(QRegularExpression(f"[0-9]{{{length}}}"), self)
        )
        self.setFixedSize(self.sizeHint())
        self._mouse_anchor = 0
        self._caret = True
        self._blink = QTimer(self)
        self._blink.timeout.connect(self._toggle_caret)
        self.cursorPositionChanged.connect(self._restart_blink)
        self.textChanged.connect(self.update)
        self.selectionChanged.connect(self.update)

    def _slot(self, i):
        gap = 17 if self.maxLength() == 6 and i >= 3 else 0
        return QRectF(2.5 + i * 32 + gap, 2.5, 32, 32)

    def sizeHint(self):
        return QSize(round(self._slot(self.maxLength() - 1).right()) + 3, 37)

    def _restart_blink(self):
        self._caret = True
        interval = QApplication.cursorFlashTime() // 2
        if self.hasFocus() and interval > 0:
            self._blink.start(interval)
        self.update()

    def _toggle_caret(self):
        self._caret = not self._caret
        self.update()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self._restart_blink()

    def focusOutEvent(self, event):
        self._blink.stop()
        super().focusOutEvent(event)
        self.update()

    def _position(self, point):
        return min(
            len(self.text()),
            sum(
                point.x() >= self._slot(i).center().x() for i in range(self.maxLength())
            ),
        )

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        pos = self._position(event.position())
        if event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            cursor = self.cursorPosition()
            if self.hasSelectedText():
                self._mouse_anchor = (
                    self.selectionEnd()
                    if cursor == self.selectionStart()
                    else self.selectionStart()
                )
            else:
                self._mouse_anchor = cursor
            self.setSelection(self._mouse_anchor, pos - self._mouse_anchor)
        else:
            self.setCursorPosition(pos)
            self._mouse_anchor = pos

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.setSelection(
                self._mouse_anchor,
                self._position(event.position()) - self._mouse_anchor,
            )

    def mouseDoubleClickEvent(self, event):
        self.selectAll()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = _tokens(self)
        hidden = self.echoMode() == QLineEdit.EchoMode.NoEcho
        position = 0 if hidden else self.cursorPosition()
        focused = min(position, self.maxLength() - 1) if self.hasFocus() else -1
        text = self.displayText()
        for i in range(self.maxLength()):
            slot = self._slot(i)
            selected = (
                not hidden
                and self.hasSelectedText()
                and self.selectionStart() <= i < self.selectionEnd()
            )
            p.fillRect(slot, _ink(t["accent"] if selected else t["field-fill"]))
            p.setPen(QPen(_ink(t["input"]), 1))
            p.drawRect(slot)
            if i < len(text):
                p.setPen(_ink(t["accent-foreground"] if selected else t["foreground"]))
                p.drawText(slot, Qt.AlignmentFlag.AlignCenter, text[i])
        if self.maxLength() == 6:
            midpoint = (self._slot(2).right() + self._slot(3).left()) / 2
            p.setPen(_ink(t["muted-foreground"]))
            p.drawLine(int(midpoint) - 3, 18, int(midpoint) + 3, 18)
        if focused >= 0:
            slot = self._slot(focused)
            p.setPen(QPen(_ink(t["ring"]), 2))
            p.drawRect(slot)
            if self._caret and (hidden or not self.hasSelectedText()):
                x = (
                    slot.center().x()
                    if position >= len(text) and position != self.maxLength()
                    else slot.left() + 8
                )
                if position == self.maxLength():
                    x = slot.right() - 7
                p.setPen(QPen(_ink(t["foreground"]), 1))
                p.drawLine(int(x), 12, int(x), 24)


@component("Forms", length=6)
def input_otp(length=6):
    """Segmented digit input. Paste a code or use arrows, selection and backspace."""
    if length < 1:
        raise ValueError("length must be positive")
    return OtpEdit(length)


class _InputGroup(QFrame):
    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.setProperty("editing", event.type() == QEvent.Type.FocusIn)
            self.style().unpolish(self)
            self.style().polish(self)
        return super().eventFilter(obj, event)


@component("Forms", prefix="₹", suffix="INR", placeholder="Amount")
def input_group(prefix="", suffix="", placeholder=""):
    """Text editor with adjacent units or actions. Access editor via widget.editor."""
    editor = input_(placeholder=placeholder)
    role(editor, "group-editor")
    row = role(_InputGroup(), "input-group")
    QHBoxLayout(row)
    row.setFocusProxy(editor)
    row.setFixedHeight(32)
    row.layout().setContentsMargins(9, 0, 9, 0)
    row.layout().setSpacing(6)
    for value in (prefix, editor, suffix):
        if value:
            child = (
                label_text(value, "muted") if isinstance(value, str) else content(value)
            )
            row.layout().addWidget(child, int(value is editor))
    editor.installEventFilter(row)
    row.editor = editor
    return row


@component("Forms", title="Employee name", description="As recorded on payroll.")
def field(title="", editor=None, description=""):
    """Associate a label and optional help text with a child input."""
    editor = editor if editor is not None else input_()
    heading = label_text(title, "field-label")
    heading.setBuddy(editor)
    editor.setAccessibleName(title.replace("&", ""))
    editor.setAccessibleDescription(description)
    row = panel(heading, editor)
    if description:
        row.layout().addWidget(label_text(description, "muted"))
    row.editor = editor
    return row


@component("Forms", value=35)
def slider(minimum=0, maximum=100, value=0):
    """Horizontal slider. Connect valueChanged(int)."""
    widget = role(QSlider(Qt.Orientation.Horizontal), "slider")
    widget.setMinimumHeight(24)
    widget.setRange(minimum, maximum)
    widget.setValue(value)
    return widget


@component("Feedback", value=65)
def progress(minimum=0, maximum=100, value=0):
    """Determinate progress indicator updated with setValue()."""
    widget = role(QProgressBar(), "progress")
    widget.setRange(minimum, maximum)
    widget.setValue(value)
    widget.setTextVisible(False)
    return widget


class MonthCalendar(QCalendarWidget):
    """Qt calendar with palette-aware weekday headers and month navigation."""

    def __init__(self):
        super().__init__()
        self.setVerticalHeaderFormat(self.VerticalHeaderFormat.NoVerticalHeader)
        self.setHorizontalHeaderFormat(self.HorizontalHeaderFormat.ShortDayNames)
        self.setGridVisible(False)
        self._grid = self.findChild(QTableView, "qt_calendar_calendarview")
        self._grid.setTextElideMode(Qt.TextElideMode.ElideNone)
        self._navigation = self.findChild(QWidget, "qt_calendar_navigationbar")
        self.layout().setAlignment(self._grid, Qt.AlignmentFlag.AlignHCenter)
        self.layout().setAlignment(self._navigation, Qt.AlignmentFlag.AlignHCenter)
        for header in (self._grid.horizontalHeader(), self._grid.verticalHeader()):
            header.setMinimumSectionSize(28)
            header.sectionCountChanged.connect(self._size_grid)
        self._size_grid()
        for day in (Qt.DayOfWeek.Saturday, Qt.DayOfWeek.Sunday):
            self.setWeekdayTextFormat(day, QTextCharFormat())
        self._style_header()

    def showEvent(self, event):
        super().showEvent(event)
        self._size_grid()
        self._style_header()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.PaletteChange,
            QEvent.Type.LayoutDirectionChange,
        ):
            self._style_header()

    def sizeHint(self):
        return super().sizeHint().expandedTo(self.layout().sizeHint())

    def minimumSizeHint(self):
        return super().minimumSizeHint().expandedTo(self.layout().minimumSize())

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest and hasattr(self, "_grid"):
            self._size_grid()
        return result

    def _size_grid(self):
        # Qt stretches its internal sections to fill this viewport.
        model = self._grid.model()
        border = 2 * self._grid.frameWidth()
        self._grid.setFixedSize(
            28 * model.columnCount() + border, 28 * model.rowCount() + border
        )
        self._navigation.setMinimumWidth(self._grid.width())

    def _style_header(self):
        t = _tokens(self)
        fmt = self.headerTextFormat()
        fmt.setBackground(_ink(t["background"]))
        fmt.setForeground(_ink(t["muted-foreground"]))
        self.setHeaderTextFormat(fmt)
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        for obj, name in (
            ("qt_calendar_prevmonth", "caret-right" if rtl else "caret-left"),
            ("qt_calendar_nextmonth", "caret-left" if rtl else "caret-right"),
        ):
            nav = self.findChild(QToolButton, obj)
            if nav is not None:
                nav.setArrowType(Qt.ArrowType.NoArrow)
                nav.setIcon(icon(name, t["foreground"]))
                nav.setIconSize(QSize(14, 14))

    def paintCell(self, painter, rect, date):
        system = self.calendar()
        if date.month(system) == self.monthShown() or date == self.selectedDate():
            return super().paintCell(painter, rect, date)
        fmt = self.weekdayTextFormat(Qt.DayOfWeek(date.dayOfWeek(system)))
        fmt.merge(self.dateTextFormat(date))
        painter.save()
        painter.fillRect(rect, fmt.background())
        ink = fmt.foreground()
        if ink.style() == Qt.BrushStyle.NoBrush:
            painter.setPen(_ink(_tokens(self)["muted-foreground"]))
        else:
            painter.setPen(QPen(ink, 1))
        painter.setFont(fmt.font().resolve(painter.font()))
        painter.drawText(
            rect, Qt.AlignmentFlag.AlignCenter, self.locale().toString(date.day(system))
        )
        painter.restore()


@component("Forms")
def calendar():
    """Interactive month calendar. Read selectedDate() or connect selectionChanged."""
    return MonthCalendar()


@component("Forms")
def date_picker(value=None):
    """Editable date with popup calendar. Accept a QDate or an ISO date string."""
    if isinstance(value, str):
        value = QDate.fromString(value, Qt.DateFormat.ISODate)
    if value is not None and not value.isValid():
        raise ValueError("Expected a valid date")
    widget = QDateEdit(value if value is not None else QDate.currentDate())
    widget.setCalendarPopup(True)
    widget.setCalendarWidget(calendar())
    widget.setFixedHeight(32)
    widget.setDisplayFormat("yyyy-MM-dd")
    return widget


@component("Actions", text="Pin", checked=True)
def toggle(text="", checked=False, variant="default"):
    """Checkable push button. Connect toggled(bool)."""
    if variant not in ("default", "outline"):
        raise ValueError("variant must be default or outline")
    widget = role(button(text, "outline"), "toggle")
    widget.setProperty("variant", variant)
    widget.setCheckable(True)
    widget.setChecked(checked)
    return widget


@component("Actions", items=["Day", "Week", "Month"], exclusive=True)
def toggle_group(items=(), exclusive=False, variant="default"):
    """Grouped toggle buttons. Observe group.buttonToggled(button, checked)."""
    buttons = [toggle(v, variant=variant) for v in items]
    row = button_group(buttons)
    row.group = QButtonGroup(row)
    row.group.setExclusive(exclusive)
    for item in buttons:
        row.group.addButton(item)
    return row
