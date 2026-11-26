"""Live compositions for the catalog's overview and example selector."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QVBoxLayout

from .catalog import create
from .common import action_icon, label_text, role

# Maximum width and optional height of the gallery holder, in logical pixels.
# Intrinsically sized controls keep their own size hints inside the holder.
PREVIEW_SIZES = {
    "bubble": (200, None),
    "table": (580, None),
    "data-table": (580, None),
    "code-block": (580, None),
    "chart": (580, 240),
    "carousel": (580, 140),
    "resizable": (580, 140),
    "tabs": (580, None),
    "sidebar": (230, None),
    "scroll-area": (370, 175),
    "message-scroller": (370, 155),
    "vertical-separator": (1, 76),
}


def text(value, style):
    return role(label_text(value), style)


def row(*widgets, spacing=8):
    box = QFrame()
    layout = QHBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for widget in widgets:
        layout.addWidget(widget)
    return box


def column(parent, margin, gap):
    layout = QVBoxLayout(parent)
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(gap)
    return layout


def section(title, slug, navigate):
    box = role(QFrame(), "overview-card")
    layout = column(box, 18, 12)
    heading = text(title, "example-title")
    open_button = role(action_icon("arrow-up-right", f"Open {slug}"), "example-link")
    open_button.setAccessibleName(f"Open {slug} component")
    open_button.clicked.connect(lambda: navigate.emit(slug))
    header = row(heading, open_button)
    header.layout().setStretch(0, 1)
    layout.addWidget(header)
    return box


class Overview(QFrame):
    navigate = Signal(str)

    def __init__(self):
        super().__init__()
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(14)
        chart = section("Order volume", "chart", self.navigate)
        series = {
            "Canteen": [49, 71, 54, 88, 70, 98],
            "Stores": [36, 48, 45, 61, 53, 76],
        }
        metric = text(str(sum(s[-1] for s in series.values())), "metric")
        metric_line = row(metric, text("orders in November", "example-caption"))
        metric_line.layout().addStretch()
        chart.layout().addWidget(metric_line)
        self.chart = create(
            "chart",
            categories=["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"],
            series=series,
        )
        self.chart.setMinimumHeight(170)
        self.chart.setMaximumHeight(220)
        chart.layout().addWidget(self.chart, 1)

        form = section("Register preferences", "field", self.navigate)
        self.shift = create("select", items=["Day shift", "Night shift"])
        self.notifications = create("switch", text="Entry notifications", checked=True)
        form.layout().addWidget(
            create(
                "field",
                title="Default shift",
                editor=self.shift,
                description="Used for new register entries.",
            )
        )
        form.layout().addWidget(self.notifications)
        form.layout().addSpacing(4)
        self.save = create("button", text="Save preferences")
        self.saved_preferences = (
            self.shift.currentText(),
            self.notifications.isChecked(),
        )
        self.revert = create("button", text="Revert", variant="ghost")
        self.revert.setEnabled(False)
        self.feedback = text("", "example-caption")
        actions = row(self.save, self.revert, self.feedback)
        actions.layout().addStretch()
        form.layout().addWidget(actions)
        form.layout().addStretch()
        self.save.clicked.connect(self._save)
        self.revert.clicked.connect(self._restore)
        self.shift.currentTextChanged.connect(self._edited)
        self.notifications.toggled.connect(self._edited)

        register = section("Payment register", "data-table", self.navigate)
        table = create(
            "data-table",
            headers=["Reference", "Register", "Entries"],
            rows=[
                ["REG-1024", "Payroll", 24],
                ["REG-1025", "Canteen", 11],
                ["REG-1026", "Stores", 18],
            ],
        )
        table.setFixedHeight(216)
        register.layout().addWidget(table)

        identity = section("Verification code", "input-otp", self.navigate)
        identity.layout().addWidget(
            text("Enter the six-digit code.", "example-caption")
        )
        identity.layout().addSpacing(8)
        editor = create("input-otp", length=6)
        identity.layout().addWidget(editor, 0, Qt.AlignmentFlag.AlignLeft)
        result = text("0 of 6 digits", "example-caption")
        editor.textChanged.connect(
            lambda value: result.setText(
                "Code complete" if len(value) == 6 else f"{len(value)} of 6 digits"
            )
        )
        editor.setText("172")
        identity.layout().addWidget(result)
        identity.layout().addStretch()

        self.tiles = (chart, form, register, identity)
        self.wide = None
        self._arrange(True)

    def _edited(self):
        self.feedback.clear()
        self.revert.setEnabled(
            self.saved_preferences
            != (self.shift.currentText(), self.notifications.isChecked())
        )

    def _restore(self):
        shift, notify = self.saved_preferences
        self.shift.setCurrentText(shift)
        self.notifications.setChecked(notify)
        self.feedback.setText("Restored")

    def _save(self):
        self.saved_preferences = (
            self.shift.currentText(),
            self.notifications.isChecked(),
        )
        self.revert.setEnabled(False)
        self.feedback.setText("Saved")
        self.feedback.setAccessibleName("Preferences saved for this preview")

    def _arrange(self, wide):
        if wide == self.wide:
            return
        self.wide = wide
        for index, widget in enumerate(self.tiles):
            self.grid.removeWidget(widget)
            self.grid.addWidget(
                widget, index // 2 if wide else index, index % 2 if wide else 0
            )
        self.grid.setColumnStretch(0, 5 if wide else 1)
        self.grid.setColumnStretch(1, 4 if wide else 0)

    def resizeEvent(self, event):
        self._arrange(event.size().width() >= 610)
        super().resizeEvent(event)


# Optional gallery configurations use exactly the same public factory API as host applications.
VARIANTS = {
    "button": [
        (
            v.title(),
            {
                "text": "Save changes" if v != "destructive" else "Remove entry",
                "variant": v,
            },
        )
        for v in ("default", "outline", "secondary", "ghost", "destructive", "link")
    ],
    "toggle": [
        ("On", {"text": "Pin entry", "checked": True}),
        ("Off", {"text": "Pin entry", "checked": False}),
    ],
    "switch": [
        ("On", {"text": "Entry notifications", "checked": True}),
        ("Off", {"text": "Entry notifications", "checked": False}),
    ],
    "progress": [
        (v, {"value": n})
        for v, n in (("In progress", 65), ("Complete", 100), ("Starting", 5))
    ],
    "badge": [
        (v.title(), {"variant": v, "text": s})
        for v, s in (
            ("default", "Approved"),
            ("secondary", "Pending"),
            ("outline", "Draft"),
            ("destructive", "Overdue"),
        )
    ],
    "bubble": [
        (v.title(), {"variant": v, "text": "The register is ready to review."})
        for v in ("default", "secondary", "muted", "outline", "ghost")
    ],
    "message": [
        (
            v,
            {
                "author": "Alex Kim",
                "body": "The November payroll register is ready.",
                "timestamp": "10:42",
                "outgoing": flag,
            },
        )
        for v, flag in (("Incoming", False), ("Outgoing", True))
    ],
    "separator": [("Horizontal", {}), ("Vertical", {"vertical": True})],
    "typography": [
        (v.title(), {"text": "Payment summary", "style": v})
        for v in ("heading", "body", "muted")
    ],
    "input-otp": [("6 digits", {"length": 6}), ("4 digits", {"length": 4})],
    "direction": [
        ("Right to left", {"child": "مرحبا", "rtl": True}),
        ("Left to right", {"child": "Welcome", "rtl": False}),
    ],
}
