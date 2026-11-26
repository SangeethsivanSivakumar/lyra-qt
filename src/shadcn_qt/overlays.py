from PySide6.QtCore import QEvent, QMargins, QObject, QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QPolygon, QRegion
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolTip,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from .common import Glyph, action_icon, component, content, label_text, panel, role


class SurfaceDialog(QDialog):
    """Modal surface positioned inside the owner with a matching backdrop."""

    def __init__(self, edge=None):
        super().__init__(None, Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.edge = edge
        self.shade = None
        self.owner = None
        self.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation)
        role(self, "overlay")

    def _place(self):
        if self.owner:
            bounds = self.owner.rect().translated(self.owner.mapToGlobal(QPoint(0, 0)))
            self.shade.setGeometry(self.owner.rect())
        else:
            bounds = self.screen().availableGeometry()
        width = min(384, max(1, bounds.width() - 32))
        if self.edge == "right":
            width = min(384, max(1, round(bounds.width() * 0.75)))
        elif self.edge == "bottom":
            width = bounds.width()

        layout = self.layout()
        margins = layout.contentsMargins()
        border = self.contentsMargins()
        body_width = max(
            1, width - margins.left() - margins.right() - border.left() - border.right()
        )
        fixed_height = (
            margins.top()
            + margins.bottom()
            + border.top()
            + border.bottom()
            + layout.spacing()
            + self.buttons.sizeHint().height()
        )
        page = self.scroll.widget()
        page_layout = page.layout()

        def height_for_width(available):
            if page_layout.hasHeightForWidth():
                return page_layout.totalHeightForWidth(available)
            return page_layout.sizeHint().height()

        natural = height_for_width(body_width)
        desired = natural + fixed_height
        height = min(desired, bounds.height())
        if self.edge == "right":
            height = bounds.height()
        elif self.edge == "bottom":
            height = min(bounds.height(), max(160, height))
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
            if desired > height
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        if desired > height:
            body_width -= self.scroll.verticalScrollBar().sizeHint().width()
            natural = height_for_width(max(1, body_width))
        page.setMinimumHeight(natural)
        self.resize(width, height)
        if self.edge == "right":
            self.move(bounds.right() - self.width() + 1, bounds.y())
        elif self.edge == "bottom":
            self.move(bounds.x(), bounds.bottom() - self.height() + 1)
        else:
            self.move(bounds.center() - self.rect().center())

    def showEvent(self, event):
        super().showEvent(event)
        if self.parentWidget() is not None:
            self.owner = self.parentWidget().window()
            self.shade = role(QFrame(self.owner), "overlay-shade")
            self.shade.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.destroyed.connect(self.shade.hide)
            self.destroyed.connect(self.shade.deleteLater)
            self.owner.installEventFilter(self)
            self.shade.show()
            self.shade.raise_()
        self._place()

    def eventFilter(self, obj, event):
        if (
            obj is self.owner
            and self.shade is not None
            and event.type() in (QEvent.Type.Move, QEvent.Type.Resize)
        ):
            self._place()
        if (
            event.type() == QEvent.Type.LayoutRequest
            and obj is self.scroll.widget()
            and self.isVisible()
        ):
            self._place()
        return super().eventFilter(obj, event)

    def hideEvent(self, event):
        if self.shade is not None:
            self.owner.removeEventFilter(self)
            self.shade.hide()
            self.shade.deleteLater()
            self.shade = self.owner = None
        super().hideEvent(event)


def _dialog(window, title, body, confirm=None, details=()):
    window.setWindowTitle(title)
    outer = QVBoxLayout(window)
    outer.setContentsMargins(16, 16, 16, 16)
    outer.setSpacing(10)
    window.scroll = QScrollArea()
    window.scroll.setFrameShape(QFrame.Shape.NoFrame)
    window.scroll.setWidgetResizable(True)
    window.scroll.setSizePolicy(
        QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored
    )
    window.scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    page = QWidget()
    layout = QVBoxLayout(page)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(10)
    window.scroll.setWidget(page)
    page.installEventFilter(window)
    page.setAutoFillBackground(False)
    window.scroll.viewport().setAutoFillBackground(False)
    outer.addWidget(window.scroll, 1)
    if window.edge == "bottom":
        grip = role(QFrame(), "drawer-grip")
        grip.setFixedSize(48, 4)
        layout.addWidget(grip, 0, Qt.AlignmentFlag.AlignHCenter)
    title_row = QHBoxLayout()
    title_row.addWidget(label_text(title, "overlay-title"), 1)
    if not confirm:
        close = role(action_icon("x", "Close"), "overlay-close")
        close.setFixedSize(24, 24)
        close.clicked.connect(window.reject)
        title_row.addWidget(close)
    layout.addLayout(title_row)
    child = content(body)
    if isinstance(body, str):
        role(child, "overlay-body")
    layout.addWidget(child)
    for name, value in details:
        key = label_text(name, "overlay-body")
        value_widget = content(value)
        row = panel(key, value_widget, horizontal=True, kind="detail-row")
        row.layout().setContentsMargins(0, 7, 0, 2)
        row.layout().setStretch(0, 1)
        if isinstance(value, str):
            value_widget.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        layout.addWidget(row)
    layout.addStretch()
    choices = QDialogButtonBox.StandardButton
    buttons = QDialogButtonBox(
        choices.Ok | choices.Cancel if confirm else choices.Close
    )
    buttons.accepted.connect(window.accept)
    buttons.rejected.connect(window.reject)
    if confirm:
        role(buttons.button(choices.Ok), "primary")
        buttons.button(choices.Ok).setText(confirm)
        buttons.button(choices.Ok).setAutoDefault(False)
        buttons.button(choices.Cancel).setDefault(True)
    window.buttons = buttons
    outer.addWidget(buttons)
    return window


@component(
    "Overlays",
    title="Statement details",
    body="November statement · 24 payments\nReference 0247",
)
def dialog(title="Details", body=""):
    """Native dialog. Use open(), accepted, rejected and finished(int)."""
    return _dialog(SurfaceDialog(), title, body)


@component(
    "Overlays",
    title="Archive this statement?",
    body="The November statement will move to the archive. You can restore it from the register.",
    confirm="Archive",
)
def alert_dialog(title="Confirm", body="", confirm="Continue"):
    """Confirmation dialog. Run the requested action on accepted."""
    return _dialog(SurfaceDialog(), title, body, confirm)


@component(
    "Overlays",
    title="Statement details",
    body="November 2026",
    details=[["Register", "Payroll"], ["Payments", "24"], ["Status", "Approved"]],
)
def sheet(title="Details", body="", details=()):
    """Right-edge dialog anchored to its owner window. Open with open()."""
    return _dialog(SurfaceDialog("right"), title, body, details=details)


@component(
    "Overlays",
    title="Payment summary",
    body="November payroll",
    details=[["Ready for review", "24 payments"]],
)
def drawer(title="Details", body="", details=()):
    """Bottom-edge dialog anchored to its owner window. Open with open()."""
    return _dialog(SurfaceDialog("bottom"), title, body, details=details)


class PopoverButton(QPushButton):
    def __init__(self, title, body, hover):
        super().__init__(title)
        self.popup = role(QMenu(self), "popover")
        self.popup.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation)
        action = QWidgetAction(self.popup)
        body = content(body)
        card = panel(body, padding=10)
        card.setMinimumWidth(230)
        candidates = [body, *body.findChildren(QWidget)]
        focus_target = next(
            (
                w
                for w in candidates
                if w.isEnabled() and w.focusPolicy() & Qt.FocusPolicy.TabFocus
            ),
            None,
        )
        self.focus_target = focus_target
        if focus_target is not None:
            card.setFocusProxy(focus_target)
            card.setFocusPolicy(focus_target.focusPolicy())
        action.setDefaultWidget(card)
        self.popup.addAction(action)
        self.clicked.connect(lambda: self.openPopup(focus_editor=True))
        self.hover = hover
        self.delay = QTimer(self, singleShot=True, interval=250)
        self.delay.timeout.connect(self.openPopup)
        self.close_delay = QTimer(self, singleShot=True, interval=200)
        self.close_delay.timeout.connect(self._close_if_outside)
        self.popup.installEventFilter(self)
        if self.focus_target is not None:
            self.focus_target.installEventFilter(self)
        self.restore_focus = False
        self.popup.aboutToHide.connect(self._return_focus)

    def openPopup(self, focus_editor=False):
        if not self.popup.isVisible():
            self.popup.popup(self.mapToGlobal(QPoint(0, self.height() + 4)))
        self.restore_focus = False
        if focus_editor and self.focus_target is not None:
            self.popup.setActiveAction(self.popup.actions()[0])
            self.focus_target.setFocus(Qt.FocusReason.PopupFocusReason)

    def _return_focus(self):
        if self.restore_focus:
            QTimer.singleShot(0, self, self._focus_trigger)
        self.restore_focus = False

    def _focus_trigger(self):
        if self.isVisible() and QApplication.activeWindow() in (None, self.window()):
            self.window().activateWindow()
            self.setFocus(Qt.FocusReason.PopupFocusReason)

    def _close_if_outside(self):
        if not self.underMouse() and not self.popup.underMouse():
            self.popup.hide()

    def enterEvent(self, event):
        super().enterEvent(event)
        if self.hover:
            self.delay.start()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.delay.stop()
        if self.hover:
            self.close_delay.start()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.restore_focus = True
        if self.hover and obj is self.popup and event.type() == QEvent.Type.Leave:
            self.close_delay.start()
        return super().eventFilter(obj, event)


@component(
    "Overlays",
    title="Payment details",
    body="Payment received\nReference 0247 · Bank transfer",
)
def popover(title="Open", body=""):
    """Button opening anchored, dismissible custom content."""
    return PopoverButton(title, body, False)


@component(
    "Overlays",
    title="Accounts team",
    body="Accounts team\nManages payroll, statements and reconciliation.",
)
def hover_card(title="Details", body=""):
    """Open a content card on hover, click or keyboard activation."""
    return PopoverButton(title, body, True)


class TooltipAnchor(QObject):
    """Decorate Qt's native tooltip and keep its timeout and accessible text."""

    def __init__(self, trigger):
        super().__init__(trigger)
        self.trigger = trigger
        trigger.installEventFilter(self)

    def show(self):
        trigger = self.trigger
        text = trigger.toolTip()
        if not text:
            return
        anchor = trigger.mapToGlobal(trigger.rect().center())
        QToolTip.showText(anchor, text, trigger, trigger.rect())
        # Qt can reuse the same visible tooltip when moving between triggers.
        for tip in QApplication.topLevelWidgets():
            if (
                tip.windowType() == Qt.WindowType.ToolTip
                and isinstance(tip, QLabel)
                and tip.isVisible()
                and tip.text() == text
            ):
                self._place(tip, anchor)
                break

    def _place(self, tip, anchor):
        self._restore(tip)
        tip.original_tip_shape = (tip.contentsMargins(), tip.mask(), tip.margin())
        tip.setMargin(1)
        tip.adjustSize()
        screen = self.trigger.screen().availableGeometry()
        top = self.trigger.mapToGlobal(QPoint(0, 0)).y()
        arrow = 5
        above = top - tip.height() - arrow - 4 >= screen.top()
        extra = QMargins(0, 0, 0, arrow) if above else QMargins(0, arrow, 0, 0)
        tip.setContentsMargins(tip.contentsMargins() + extra)
        tip.adjustSize()
        x = max(
            screen.left(),
            min(anchor.x() - tip.width() // 2, screen.right() - tip.width() + 1),
        )
        y = top - 4 - tip.height() if above else top + self.trigger.height() + 4
        y = max(screen.top(), min(y, screen.bottom() - tip.height() + 1))
        tip.move(x, y)
        center = max(arrow, min(anchor.x() - x, tip.width() - arrow))
        base_y = tip.height() - arrow if above else arrow
        point_y = tip.height() if above else 0
        point = QPolygon(
            [
                QPoint(center - arrow, base_y),
                QPoint(center, point_y),
                QPoint(center + arrow, base_y),
            ]
        )
        body = QRect(0, 0 if above else arrow, tip.width(), tip.height() - arrow)
        tip.setMask(QRegion(body).united(QRegion(point)))
        tip.installEventFilter(self)

    def _restore(self, tip):
        original = getattr(tip, "original_tip_shape", None)
        if original is not None:
            tip.removeEventFilter(self)
            del tip.original_tip_shape
            tip.setContentsMargins(original[0])
            tip.setMask(original[1])
            tip.setMargin(original[2])

    def eventFilter(self, obj, event):
        if obj is self.trigger and event.type() == QEvent.Type.ToolTip:
            self.show()
            return True
        if obj is not self.trigger and event.type() in (
            QEvent.Type.Hide,
            QEvent.Type.Move,
        ):
            self._restore(obj)
        return super().eventFilter(obj, event)


@component("Overlays", child="Reference number", text="Shown on the payment receipt")
def tooltip(child="", text=""):
    """Attach an anchored tooltip to a widget or create a keyboard-accessible trigger."""
    widget = QPushButton(child) if isinstance(child, str) else content(child)
    widget.setToolTip(text)
    widget.setAccessibleDescription(text)
    presenter = TooltipAnchor(widget)
    if isinstance(child, str):
        widget.clicked.connect(presenter.show)
    return widget


class Toast(QFrame):
    def __init__(self, text, duration_ms):
        super().__init__(None, Qt.WindowType.ToolTip)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_WindowPropagation)
        role(self, "toast")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)
        layout.addWidget(Glyph("check-circle", 16))
        layout.addWidget(label_text(text))
        self.setMinimumWidth(220)
        if duration_ms < 1:
            raise ValueError("duration_ms must be positive")
        self.timer = QTimer(self, singleShot=True, interval=duration_ms)
        self.timer.timeout.connect(self.hide)

    def showEvent(self, event):
        super().showEvent(event)
        parent = self.parentWidget()
        if parent is not None:
            corner = parent.mapToGlobal(parent.rect().bottomRight())
        else:
            corner = self.screen().availableGeometry().bottomRight()
        self.move(corner - QPoint(self.width() + 12, self.height() + 12))
        self.timer.start()


@component("Feedback", text="Changes saved", duration_ms=3000)
def toast(text="", duration_ms=3000):
    """Transient non-focus-stealing notification. Display with show()."""
    return Toast(text, duration_ms)
