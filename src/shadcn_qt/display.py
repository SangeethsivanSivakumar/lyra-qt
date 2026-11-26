"""Lyra display primitives for compact labels, grouped content and conversations."""

import keyword
import math

from PySide6.QtCore import (
    QElapsedTimer,
    QEvent,
    QRect,
    QRectF,
    QRegularExpression,
    Qt,
    QTimer,
)
from PySide6.QtGui import (
    QPainter,
    QPainterPath,
    QPixmap,
    QSyntaxHighlighter,
    QTextCharFormat,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
)

from .common import (
    Glyph,
    action_icon,
    component,
    content,
    label_text,
    monospace_family,
    panel,
    role,
)
from .inputs import progress
from .theme import icon

Align = Qt.AlignmentFlag
Policy = QSizePolicy.Policy


def _text(value, surface, *, inline=False):
    widget = label_text(value, surface)
    widget.setWordWrap(not inline)
    widget.setSizePolicy(
        Policy.Maximum if inline else Policy.Preferred, Policy.Preferred
    )
    return widget


def _description(value):
    return (
        _text(value, "display-description")
        if isinstance(value, str)
        else content(value)
    )


def _compact(frame):
    frame.setSizePolicy(Policy.Preferred, Policy.Maximum)
    return frame


def _cover_image(path, size, ratio):
    original = QPixmap(str(path))
    if original.isNull():
        return None
    pixels = round(size * ratio)
    scaled = original.scaled(
        pixels,
        pixels,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    output = QPixmap(pixels, pixels)
    output.fill(Qt.GlobalColor.transparent)
    painter = QPainter(output)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    mask = QPainterPath()
    mask.addEllipse(QRectF(0, 0, pixels, pixels))
    painter.setClipPath(mask)
    painter.drawPixmap(
        (pixels - scaled.width()) // 2, (pixels - scaled.height()) // 2, scaled
    )
    painter.end()
    output.setDevicePixelRatio(ratio)
    return output


@component("Text", text="Payment reference")
def label(text="", buddy=None):
    """Label a control. Set buddy to move focus with a mnemonic."""
    widget = _text(text, "display-label")
    if buddy is not None:
        widget.setBuddy(buddy)
    return widget


@component("Text", text="Payment summary", style="heading")
def typography(text="", style="body"):
    """Set the type hierarchy with heading, subheading, lead, body, muted or small text."""
    if style not in ("heading", "subheading", "lead", "body", "muted", "small"):
        raise ValueError("Unknown typography style")
    return _text(text, "type-" + style)


@component("Text", text="Approved")
def badge(text="", variant="default"):
    """Compact status badge. Choose default, secondary, outline, destructive, ghost or link."""
    if variant not in (
        "default",
        "secondary",
        "outline",
        "destructive",
        "ghost",
        "link",
    ):
        raise ValueError("Unknown badge variant")
    widget = _text(text, "status-badge", inline=True)
    widget.setProperty("variant", variant)
    widget.setFixedHeight(20)
    widget.setAlignment(Align.AlignCenter)
    return widget


@component("Text", text="Ctrl + S")
def kbd(text=""):
    """Display the key or chord for a keyboard shortcut."""
    widget = _text(text, "key-cap", inline=True)
    widget.setAlignment(Align.AlignCenter)
    widget.setFixedHeight(20)
    widget.setMinimumWidth(20)
    return widget


@component("Display", name="Alex Kim")
def avatar(name="", image_path=None, size=32):
    """Circular profile image with an initials fallback."""
    if size < 1:
        raise ValueError("size must be positive")
    initials = "".join(s[0] for s in name.split()[:2]).upper()
    widget = _text(initials, "profile-avatar", inline=True)
    widget.setFixedSize(size, size)
    widget.setAlignment(Align.AlignCenter)
    widget.setAccessibleName(name)
    widget.setToolTip(name)
    widget.setStyleSheet(
        f'QLabel[surface="profile-avatar"] {{ border-radius: {size // 2}px; }}'
    )
    if image_path:
        pixmap = _cover_image(image_path, size, widget.devicePixelRatioF())
        if pixmap is not None:
            widget.setPixmap(pixmap)
    return widget


@component(
    "Display",
    title="Payroll review",
    description="November 2026",
    body="24 employees are included in this pay run.",
    footer="Prepared by Accounts",
)
def card(title="", body="", action=None, description="", footer=None):
    """Group a heading, description and content. Supply an action or a separated footer."""
    frame = _compact(panel(kind="display-card"))
    layout = frame.layout()
    layout.setSpacing(0)
    main = QHBoxLayout()
    main.setContentsMargins(16, 16, 16, 16)
    main.setSpacing(16)
    column = panel()
    column.layout().setSpacing(4)
    if title:
        column.layout().addWidget(_text(title, "card-heading"))
    if description:
        column.layout().addWidget(_description(description))
    if body:
        if title or description:
            column.layout().addSpacing(10)
        column.layout().addWidget(
            _text(body, "display-body") if isinstance(body, str) else content(body)
        )
    main.addWidget(column, 1)
    if action is not None:
        main.addWidget(action, 0, Align.AlignTop)
    layout.addLayout(main)
    if footer is not None:
        layout.addWidget(separator())
        footer_widget = (
            _text(footer, "display-description")
            if isinstance(footer, str)
            else content(footer)
        )
        footer_row = panel(footer_widget)
        footer_row.layout().setContentsMargins(16, 12, 16, 12)
        layout.addWidget(footer_row)
    return frame


@component(
    "Feedback",
    title="Approval required",
    body="Two payments are waiting for a second review.",
)
def alert(title="", body="", variant="default", action=None):
    """Inline status with an icon, description and optional action."""
    if variant not in ("default", "destructive"):
        raise ValueError("Unknown alert variant")
    frame = _compact(panel(horizontal=True, kind="alert-box"))
    frame.setProperty("variant", variant)
    frame.layout().setContentsMargins(10, 8, 10, 8)
    frame.layout().setSpacing(8)
    glyph = Glyph("info" if variant == "default" else "warning-circle")
    frame.layout().addWidget(glyph, 0, Align.AlignTop)
    column = panel()
    column.layout().setSpacing(2)
    if title:
        column.layout().addWidget(_text(title, "display-label"))
    if body:
        column.layout().addWidget(
            _text(body, "display-description")
            if isinstance(body, str)
            else content(body)
        )
    frame.layout().addWidget(column, 1)
    if action is not None:
        frame.layout().addWidget(action, 0, Align.AlignTop)
    frame.setAccessibleName(title)
    return frame


@component(
    "Display",
    title="No payments yet",
    body="Posted payments will appear in this register.",
)
def empty(title="", body="", action=None):
    """Empty state with an inset icon, centered copy and optional action."""
    frame = _compact(panel(kind="empty-box", padding=24))
    frame.layout().setSpacing(8)
    icon_box = role(Glyph("tray", 18, 32), "empty-icon")
    frame.layout().addWidget(icon_box, 0, Align.AlignHCenter)
    if title:
        heading = _text(title, "card-heading")
        heading.setAlignment(Align.AlignCenter)
        frame.layout().addWidget(heading)
    if body:
        body_widget = (
            _text(body, "display-description")
            if isinstance(body, str)
            else content(body)
        )
        if isinstance(body_widget, QLabel):
            body_widget.setAlignment(Align.AlignCenter)
        frame.layout().addWidget(body_widget)
    if action is not None:
        frame.layout().addSpacing(4)
        frame.layout().addWidget(action, 0, Align.AlignHCenter)
    return frame


@component(
    "Display",
    title="Canteen order",
    description="Ready for collection",
    variant="outline",
)
def item(title="", description="", action=None, media=None, variant="default"):
    """Content row with optional leading media and trailing action."""
    if variant not in ("default", "outline", "muted"):
        raise ValueError("Unknown item variant")
    frame = _compact(panel(kind="display-item", horizontal=True))
    frame.setProperty("variant", variant)
    frame.layout().setContentsMargins(12, 10, 12, 10)
    frame.layout().setSpacing(10)
    if media is not None:
        frame.layout().addWidget(content(media), 0, Align.AlignVCenter)
    column = panel()
    column.layout().setSpacing(4)
    if title:
        column.layout().addWidget(_text(title, "display-label"))
    if description:
        column.layout().addWidget(_description(description))
    frame.layout().addWidget(column, 1)
    if action is not None:
        frame.layout().addWidget(action, 0, Align.AlignVCenter)
    return frame


@component(
    "Conversation", filename="payroll-register.pdf", detail="PDF document · 128 KB"
)
def attachment(filename="", detail="", percent=None, action=None):
    """File row with open_button.clicked and optional upload progress."""
    frame = _compact(panel(horizontal=True, kind="attachment-box", padding=6))
    frame.layout().setSpacing(8)
    frame.setMinimumWidth(160)
    frame.open_button = role(
        action_icon("file-text", f"Open {filename}"), "attachment-icon"
    )
    frame.open_button.setFixedSize(36, 36)
    frame.layout().addWidget(frame.open_button)
    col = panel(_text(filename, "display-label"), _description(detail))
    col.layout().setSpacing(2)
    if percent is not None:
        frame.progress = progress(value=percent)
        col.layout().addWidget(frame.progress)
    frame.layout().addWidget(col, 1)
    if action is not None:
        frame.layout().addWidget(action)
    return frame


@component("Conversation", text="The revised register is ready to review.")
def bubble(text="", variant="default"):
    """Message bubble with default, secondary, muted, outline or ghost treatment."""
    if variant not in ("default", "secondary", "muted", "outline", "ghost"):
        raise ValueError("Unknown bubble variant")
    frame = _compact(panel(kind="chat-bubble"))
    frame.setProperty("variant", variant)
    x, y = (0, 0) if variant == "ghost" else (10, 8)
    frame.layout().setContentsMargins(x, y, x, y)
    frame.layout().addWidget(
        _text(text, "bubble-text") if isinstance(text, str) else content(text)
    )
    return frame


@component(
    "Conversation",
    author="Alex Kim",
    body="The November payroll register is ready.",
    timestamp="10:42",
)
def message(author="", body="", outgoing=False, timestamp=""):
    """Compose an avatar, author, aligned bubble and optional timestamp."""
    frame = _compact(panel(horizontal=True))
    frame.layout().setSpacing(8)
    column = panel()
    column.layout().setSpacing(4)
    edge = Align.AlignRight if outgoing else Align.AlignLeft
    if outgoing:
        frame.layout().addStretch(1)
    elif author:
        frame.layout().addWidget(avatar(author), 0, Align.AlignTop)
    if author:
        column.layout().addWidget(_text(author, "message-meta", inline=True), 0, edge)
    column.layout().addWidget(bubble(body, "default" if outgoing else "secondary"))
    if timestamp:
        column.layout().addWidget(
            _text(timestamp, "message-meta", inline=True), 0, edge
        )
    frame.layout().addWidget(column)
    if not outgoing:
        frame.layout().addStretch(1)
    return frame


@component("Conversation", text="Today")
def marker(text=""):
    """Conversation separator with a centered date or status."""
    row = _compact(
        panel(
            separator(),
            _text(text, "display-description", inline=True),
            separator(),
            horizontal=True,
        )
    )
    row.layout().setSpacing(12)
    row.layout().setStretch(0, 1)
    row.layout().setStretch(2, 1)
    return row


@component("Layout")
def separator(vertical=False):
    """A one-pixel rule that follows the available width or height."""
    line = role(QFrame(), "display-rule")
    if vertical:
        line.setFixedWidth(1)
        line.setMinimumHeight(12)
        line.setSizePolicy(Policy.Fixed, Policy.Expanding)
    else:
        line.setFixedHeight(1)
        line.setMinimumWidth(12)
        line.setSizePolicy(Policy.Expanding, Policy.Fixed)
    return line


class ActivityGlyph(QFrame):
    """Advance only while the loading indicator is visible."""

    def __init__(self):
        super().__init__()
        self.clock = QElapsedTimer()
        self.timer = QTimer(self, interval=40)
        self.timer.timeout.connect(self.update)
        self.setAccessibleName("Loading")

    def showEvent(self, event):
        super().showEvent(event)
        self.clock.start()
        self.timer.start()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)


class Skeleton(ActivityGlyph):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setOpacity(
            0.55 + 0.45 * (0.5 + 0.5 * math.cos(self.clock.elapsed() * math.tau / 1900))
        )
        painter.fillRect(self.rect(), self.palette().windowText().color())


@component("Feedback", width=180, height=14)
def skeleton(width=160, height=16):
    """Animated placeholder for loading content."""
    frame = role(Skeleton(), "loading-placeholder")
    frame.setFixedSize(width, height)
    return frame


class Spinner(ActivityGlyph):
    def __init__(self):
        super().__init__()
        self.setFixedSize(20, 20)
        self.glyph = icon("circle-notch", self.palette().windowText().color())

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.glyph = icon("circle-notch", self.palette().windowText().color())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.translate(self.width() / 2, self.height() / 2)
        painter.rotate(self.clock.elapsed() * 0.36)
        self.glyph.paint(painter, QRect(-8, -8, 16, 16))


@component("Feedback")
def spinner():
    """Indeterminate rotating Phosphor indicator."""
    return Spinner()


class PythonCodeHighlighter(QSyntaxHighlighter):
    # A single expression keeps keywords inside quoted strings and comments together.
    tokens = QRegularExpression(
        r"""(?<literal>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?<comment>\#.*)|"""
        + r"(?<keyword>\b(?:"
        + "|".join(keyword.kwlist)
        + r")\b)"
    )

    def __init__(self, editor):
        super().__init__(editor.document())
        self.editor = editor
        editor.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.PaletteChange:
            self.rehighlight()
        return super().eventFilter(obj, event)

    def highlightBlock(self, text):
        matches = self.tokens.globalMatch(text)
        while matches.hasNext():
            match = matches.next()
            fmt = QTextCharFormat()
            if match.captured("literal"):
                fmt.setForeground(self.editor.palette().placeholderText())
            elif match.captured("comment"):
                fmt.setForeground(self.editor.palette().placeholderText())
                fmt.setFontItalic(True)
            else:
                fmt.setFontWeight(700)
            self.setFormat(match.capturedStart(), match.capturedLength(), fmt)


@component(
    "Display",
    code='from PySide6.QtWidgets import QLineEdit\n\nreference = QLineEdit()\nreference.setPlaceholderText("Project reference")',
    language="Python",
)
def code_block(code="", language=""):
    """Selectable, scrollable code panel with a language label and copy feedback."""
    frame = _compact(panel(kind="display-code"))
    frame.layout().setSpacing(0)
    editor = role(QPlainTextEdit(), "code-text")
    editor.setPlainText(code)
    editor.setReadOnly(True)
    editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
    editor.setFrameShape(QFrame.Shape.NoFrame)
    editor.setStyleSheet(f'font-family: "{monospace_family()}";')
    if language.casefold() in ("python", "py"):
        editor.highlighter = PythonCodeHighlighter(editor)
    editor.setFixedHeight(max(48, min(280, 28 + (code.count("\n") + 1) * 19)))
    copy = role(action_icon("copy", "Copy code"), "code-copy")
    copy.setFixedSize(26, 26)
    copy_timer = QTimer(copy, singleShot=True, interval=1400)

    def mark_copied():
        QApplication.clipboard().setText(editor.toPlainText())
        copy.setGlyph("check")
        copy.setToolTip("Copied")
        copy_timer.start()

    def reset():
        copy.setGlyph("copy")
        copy.setToolTip("Copy code")

    copy.clicked.connect(mark_copied)
    copy_timer.timeout.connect(reset)
    header = panel(horizontal=True)
    header.layout().setContentsMargins(12, 6, 6, 6)
    header.layout().addWidget(_text(language, "display-label"))
    header.layout().addStretch()
    header.layout().addWidget(copy)
    frame.layout().addWidget(header)
    frame.layout().addWidget(separator())
    frame.layout().addWidget(editor)
    frame.editor, frame.copy_button = editor, copy
    return frame
