"""Shared native widget composition and factory registration."""

import re

from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .theme import icon

FACTORIES = {}
WIDGET_FACTORIES = {}


def construct(factory, parent, options):
    if not isinstance(QApplication.instance(), QApplication):
        raise RuntimeError("Create a QApplication before constructing widgets.")  # noqa: TRY004
    if parent is not None and not isinstance(parent, QWidget):
        raise TypeError("parent must be a QWidget")
    widget = factory(**options)
    if parent is not None:
        if widget.isWindow() and widget.windowType() != Qt.WindowType.Window:
            widget.setParent(parent, widget.windowFlags())
        else:
            widget.setParent(parent)
    return widget


def register_factory(slug, factory):
    if slug in WIDGET_FACTORIES:
        raise ValueError(f"Duplicate component {slug}")
    WIDGET_FACTORIES[slug] = factory


def valid_email(value):
    return re.fullmatch(r"[^\s@]+@[^\s@]+", value) is not None


def component(category, **example):
    def decorate(factory):
        slug = factory.__name__.rstrip("_").replace("_", "-")
        register_factory(slug, factory)
        FACTORIES[slug] = (factory, category, example)
        return factory

    return decorate


def monospace_family():
    """Return an installed fixed-pitch font for code examples and read-only editors."""
    installed = QFontDatabase.families()
    for name in (
        "SF Mono",
        "Menlo",
        "Cascadia Mono",
        "Consolas",
        "DejaVu Sans Mono",
        *installed,
    ):
        if name in installed and QFontDatabase.isFixedPitch(name):
            return name
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()


def role(widget, name):
    widget.setProperty("surface", name)
    return widget


def label_text(text, kind=None):
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setText(text)
    label.setWordWrap(True)
    if kind:
        role(label, kind)
    return label


def content(value):
    if isinstance(value, QWidget):
        return value
    if isinstance(value, str):
        return label_text(value)
    raise TypeError("Content must be a QWidget or a string")


def panel(*children, horizontal=False, kind=None, padding=0):
    frame = QFrame()
    if kind:
        role(frame, kind)
    layout = QHBoxLayout(frame) if horizontal else QVBoxLayout(frame)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(6)
    for child in children:
        layout.addWidget(content(child))
    return frame


class ReturnAction(QObject):
    """Run a line editor's Return action once, including inside a host QDialog."""

    def __init__(self, editor, action):
        super().__init__(editor)
        editor.returnPressed.connect(action)
        editor.installEventFilter(self)

    def eventFilter(self, editor, event):
        if event.type() == QEvent.Type.KeyPress and event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
        ):
            QLineEdit.keyPressEvent(editor, event)
            event.accept()
            return True
        return super().eventFilter(editor, event)


class Glyph(QLabel):
    """A decorative Phosphor icon, centered and tinted with the current palette."""

    def __init__(self, name, extent=16, box=None):
        super().__init__()
        self.name = name
        self.extent = extent
        size = extent if box is None else box
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.refresh()

    def refresh(self):
        glyph = icon(self.name, self.palette().windowText().color())
        self.setPixmap(
            glyph.pixmap(QSize(self.extent, self.extent), self.devicePixelRatioF())
        )

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (
            QEvent.Type.PaletteChange,
            QEvent.Type.DevicePixelRatioChange,
        ):
            self.refresh()


class AspectFrame(QFrame):
    def __init__(self, ratio, child):
        super().__init__()
        if ratio <= 0:
            raise ValueError("ratio must be positive")
        self.ratio = ratio
        self.child = content(child)
        self.child.setParent(self)
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width):
        return round(width / self.ratio)

    def sizeHint(self):
        return QSize(320, self.heightForWidth(320))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        width = min(self.width(), round(self.height() * self.ratio))
        height = self.heightForWidth(width)
        self.child.setGeometry(
            (self.width() - width) // 2, (self.height() - height) // 2, width, height
        )


class IconButton(QToolButton):
    def __init__(self, name, title):
        super().__init__()
        self.icon_name = name
        self.setIcon(icon(name, self.palette().buttonText().color()))
        self.setToolTip(title)
        self.setAccessibleName(title)

    def setGlyph(self, name):
        self.icon_name = name
        self.setIcon(icon(name, self.palette().buttonText().color()))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.setIcon(icon(self.icon_name, self.palette().buttonText().color()))


def action_icon(name, title):
    return IconButton(name, title)
