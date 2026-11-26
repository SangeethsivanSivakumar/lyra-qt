"""Native chart cards for the published shadcn chart gallery."""

import json
from datetime import date, timedelta
from html import escape
from math import isfinite

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QVBoxLayout

from .chart_polar import PolarView
from .common import label_text, role
from .inputs import _tokens
from .theme import ASSETS

registry = json.loads((ASSETS / "charts.json").read_text(encoding="utf-8"))
CHARTS = registry["charts"]


class ChartCard(QFrame):
    """Use the example data or pass rows with the same category and numeric series keys."""

    def __init__(self, slug, *, data=None, title=None):
        super().__init__()
        self.spec = CHARTS[slug]
        _, self.family, self.variant = slug.split("-", 2)
        defaults = registry["datasets"][self.spec["data"]]
        self.axis_key = next(
            k for k in defaults[0] if k in ("date", "browser", "month")
        )
        self.series = self.spec["series"]
        self.data = [dict(row) for row in (defaults if data is None else data)]
        if (
            self.family == "radial"
            and self.variant in ("text", "stacked", "shape")
            and len(self.data) > 1
        ):
            raise ValueError("This radial chart accepts one summary row")
        for row in self.data:
            if not isinstance(row.get(self.axis_key), str) or not all(
                isinstance(row.get(k), (int, float)) and isfinite(row[k])
                for k in self.series
            ):
                raise ValueError(
                    f"Expected {self.axis_key} and numeric columns {', '.join(self.series)}"
                )
            if self.axis_key == "date":
                date.fromisoformat(row["date"])
            if (
                self.family in ("pie", "radar", "radial")
                or self.spec["flags"]["normalized"]
            ) and any(row[k] < 0 for k in self.series):
                raise ValueError("This chart requires nonnegative values")
        self.setAccessibleName(title or self.spec["title"])
        role(self, "example-card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 13)
        layout.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.addWidget(label_text(self.accessibleName(), "card-heading"), 1)
        self.picker = None
        if self.variant == "interactive":
            self.picker = QComboBox()
            if self.family == "area":
                choices = ["Last 90 days", "Last 30 days", "Last 7 days"]
            elif self.family == "pie":
                choices = [self.label(r[self.axis_key]) for r in self.data]
            else:
                choices = [
                    f"{self.label(k)}  {sum(r[k] for r in self.data):,}"
                    for k in self.series
                ]
            self.picker.setAccessibleName(
                {"area": "Date range", "pie": "Active sector"}.get(
                    self.family, "Series"
                )
            )
            self.picker.addItems(choices)
            title_row.addWidget(self.picker)
        layout.addLayout(title_row)
        if self.spec["subtitle"] and data is None:
            layout.addWidget(label_text(self.spec["subtitle"], "muted"))
        if self.family in ("radar", "radial", "pie"):
            self.plot = PolarView(self)
        else:
            from .chart_cartesian import CartesianView

            self.plot = CartesianView(self)
        layout.addWidget(self.plot, 1)
        self.legend = label_text("", "chart-legend")
        self.legend.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.legend.setTextFormat(Qt.TextFormat.RichText)
        self.legend.setVisible(self.spec["flags"]["legend"])
        layout.addWidget(self.legend)
        if data is None and "footer" in self.spec:
            for text, style in zip(self.spec["footer"], ("field-label", "muted")):
                layout.addWidget(label_text(text, style))
        if self.picker is not None:
            self.picker.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def label(self, key):
        return self.spec["config"].get(key, {}).get("label", str(key))

    def color(self, key, fallback=0):
        token = self.spec["config"].get(key, {}).get("color", "")
        token = token.removeprefix("var(--").removesuffix(")")
        palette = _tokens(self)
        return QColor(palette.get(token, palette[f"chart-{1 + fallback % 5}"]))

    def refresh(self):
        self.shown = self.data
        self.keys = self.series
        self.active = self.picker.currentIndex() if self.picker is not None else 0
        if self.variant == "interactive" and self.data:
            if self.family == "area":
                since = max(
                    date.fromisoformat(r["date"]) for r in self.data
                ) - timedelta(days=(90, 30, 7)[self.active])
                self.shown = [
                    r for r in self.data if date.fromisoformat(r["date"]) >= since
                ]
            elif self.family in ("line", "bar"):
                self.keys = [self.series[self.active]]
        legend_keys = (
            [r[self.axis_key] for r in self.shown]
            if self.family == "pie"
            else self.keys
        )
        if self.spec["flags"]["legend"]:
            marks = []
            for i, k in enumerate(legend_keys):
                marker = {"TrendingUp": "↗", "TrendingDown": "↘"}.get(
                    self.spec["config"].get(k, {}).get("icon"), "■"
                )
                marks.append(
                    f'<span style="color:{self.color(k, i).name()}">{marker}</span> {escape(self.label(k))}'
                )
            self.legend.setText(" &nbsp; ".join(marks))
        self.plot.redraw()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "legend"):
            self.refresh()
