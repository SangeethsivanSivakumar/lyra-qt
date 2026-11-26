"""Cartesian series, axes and interaction built with Qt Charts."""

from datetime import date
from functools import lru_cache
from html import escape
from itertools import pairwise
from math import ceil

from PySide6.QtCharts import (
    QAreaSeries,
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QHorizontalBarSeries,
    QHorizontalStackedBarSeries,
    QLineSeries,
    QStackedBarSeries,
    QValueAxis,
)
from PySide6.QtCore import QBuffer, QIODevice, QMargins, QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QLabel

from .common import role
from .inputs import _ink, _tokens
from .theme import contrasting_ink, icon


@lru_cache(maxsize=16)
def tooltip_icon(name, colour):
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    icon(name, colour).pixmap(24, 24).save(buffer, "PNG")
    encoded = bytes(buffer.data().toBase64()).decode("ascii")
    return f'<img width="12" height="12" src="data:image/png;base64,{encoded}">'


def sampled_line(values, curve):
    """Sample the curve because Qt Charts joins area boundary points with straight segments."""
    line = QLineSeries()
    points = [QPointF(0, values[0])]
    n = len(values)
    # Solve the tridiagonal system for a natural cubic spline with unit x spacing.
    curvature = [0.0] * n
    upper = [0.0] * n
    if curve == "natural":
        for i in range(1, n - 1):
            pivot = 4 - upper[i - 1]
            upper[i] = 1 / pivot
            curvature[i] = (
                6 * (values[i + 1] - 2 * values[i] + values[i - 1]) - curvature[i - 1]
            ) / pivot
        for i in range(n - 2, 0, -1):
            curvature[i] -= upper[i] * curvature[i + 1]
    tangents = [0.0] * n
    if curve == "monotone" and n > 1:
        slopes = [b - a for a, b in pairwise(values)]
        tangents[0], tangents[-1] = slopes[0], slopes[-1]
        for i, (left, right) in enumerate(pairwise(slopes), 1):
            if left * right > 0:
                tangents[i] = 2 * left * right / (left + right)
    for i in range(1, n):
        a, b = values[i - 1 : i + 1]
        if curve == "step":
            points.extend((QPointF(i - 0.5, a), QPointF(i - 0.5, b)))
        elif curve == "monotone":
            for k in range(1, 10):
                t = k / 10
                u = 1 - t
                y = u * u * ((1 + 2 * t) * a + t * tangents[i - 1]) + t * t * (
                    (3 - 2 * t) * b - u * tangents[i]
                )
                points.append(QPointF(i - 1 + t, y))
        elif curve == "natural":
            for k in range(1, 10):
                t = k / 10
                u = 1 - t
                y = (
                    u * a
                    + t * b
                    + ((u**3 - u) * curvature[i - 1] + (t**3 - t) * curvature[i]) / 6
                )
                points.append(QPointF(i - 1 + t, y))
        points.append(QPointF(i, b))
    line.replace(points)
    return line


class CartesianView(QChartView):
    def __init__(self, card):
        super().__init__(QChart(), card)
        self.card = card
        self.setFrameShape(self.Shape.NoFrame)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(card.spec["title"])
        self.tip = role(QLabel(self.viewport()), "chart-tooltip")
        self.tip.setTextFormat(Qt.TextFormat.RichText)
        self.tip.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.tip.hide()
        self.index = -1

    def redraw(self):
        c, chart = self.card, self.chart()
        chart.removeAllSeries()
        for axis in chart.axes():
            chart.removeAxis(axis)
            axis.deleteLater()
        chart.legend().hide()
        chart.setBackgroundVisible(False)
        chart.setMargins(QMargins(3, 8, 3, 1))
        self.setBackgroundBrush(_ink(_tokens(c)["card"]))
        self.tip.hide()
        if not c.shown:
            return
        horizontal = c.spec["flags"]["layout_horizontal_bars"]
        is_bar = c.family in ("bar", "tooltip")
        y = QValueAxis()
        if is_bar:
            x = QBarCategoryAxis()
            # Qt requires unique categories. Tick text is drawn separately so repeated labels work.
            x.append([str(i) for i in range(len(c.shown))])
            self._bars(horizontal)
        else:
            x = QValueAxis()
            count = len(c.shown)
            x.setRange(*((-0.5, 0.5) if count == 1 else (0, count - 1)))
            self._lines()
        stacked = c.spec["flags"]["stacked"]
        values = [r[k] for r in c.shown for k in c.keys]
        top = max(
            [sum(max(r[k], 0) for k in c.keys) for r in c.shown] if stacked else values
        )
        low = min(
            [sum(min(r[k], 0) for k in c.keys) for r in c.shown] if stacked else values
        )
        if c.spec["flags"]["normalized"]:
            low, top = 0, 1
        y.setRange(min(0, low), max(top, 1))
        if c.family in ("area", "line") and not c.spec["flags"]["normalized"]:
            # Natural interpolation can peak between observations.
            curves = []
            for series in chart.series():
                curves.extend(
                    (series.upperSeries(), series.lowerSeries())
                    if isinstance(series, QAreaSeries)
                    else (series,)
                )
            heights = [point.y() for curve in curves for point in curve.points()]
            y.setRange(min(0, low, min(heights)), max(1, top, max(heights)))
            y.applyNiceNumbers()
        else:
            y.setTickCount(5)
        chart.addAxis(
            x,
            Qt.AlignmentFlag.AlignLeft if horizontal else Qt.AlignmentFlag.AlignBottom,
        )
        chart.addAxis(
            y,
            Qt.AlignmentFlag.AlignBottom if horizontal else Qt.AlignmentFlag.AlignLeft,
        )
        for series in chart.series():
            series.attachAxis(x)
            series.attachAxis(y)
        x.setVisible(False)
        y.setLineVisible(False)
        y.setGridLineVisible(c.spec["flags"]["grid"])
        y.setGridLinePen(QPen(_ink(_tokens(c)["border"])))
        y.setLabelsVisible(c.family == "area" and c.spec["flags"]["show_y"])
        y.setLabelsColor(_ink(_tokens(c)["muted-foreground"]))
        y.setLabelsFont(QFont("Inter", 8))
        chart.setMargins(
            QMargins(
                64 if horizontal and c.variant != "label-custom" else 10, 16, 22, 22
            )
        )
        self.index = min(1, len(c.shown) - 1) if c.family == "tooltip" else -1
        self.viewport().update()

    def _mark_color(self, row_index, key, series_index):
        c = self.card
        row = c.shown[row_index]
        if c.variant == "negative":
            return c.color(row[c.axis_key], int(row[key] < 0))
        if c.axis_key == "browser" or c.variant == "dots-colors":
            return c.color(row[c.axis_key], row_index)
        return c.color(key, series_index)

    def _bars(self, horizontal):
        c = self.card
        by_row = c.axis_key == "browser" or c.variant == "negative"
        rows = c.shown[::-1] if horizontal else c.shown
        if by_row:
            series = (
                QHorizontalStackedBarSeries() if horizontal else QStackedBarSeries()
            )
            key = c.keys[0]
            styles = {}
            for j, row in enumerate(rows):
                original = len(rows) - 1 - j if horizontal else j
                style = (
                    self._mark_color(original, key, 0).name(),
                    c.variant == "active" and original == 2,
                )
                if style not in styles:
                    styles[style] = [0.0] * len(rows)
                styles[style][j] = row[key]
            for (name, active), values in styles.items():
                bars = QBarSet(c.label(key))
                bars.append(values)
                color = QColor(name)
                if active:
                    bars.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
                    color.setAlphaF(0.8)
                else:
                    bars.setPen(QPen(Qt.PenStyle.NoPen))
                bars.setBrush(color)
                series.append(bars)
        else:
            series = (
                QHorizontalBarSeries()
                if horizontal
                else QStackedBarSeries()
                if c.spec["flags"]["stacked"]
                else QBarSeries()
            )
            for i, k in enumerate(c.keys):
                bars = QBarSet(c.label(k))
                bars.append([float(r[k]) for r in rows])
                bars.setColor(c.color(k, i))
                bars.setBorderColor(Qt.GlobalColor.transparent)
                series.append(bars)
        series.setBarWidth(0.74)
        self.chart().addSeries(series)

    def _lines(self):
        c = self.card
        sums = [0.0] * len(c.shown)
        curve = c.spec["flags"].get("curve")
        for i, k in enumerate(c.keys):
            values = [row[k] for row in c.shown]
            if c.spec["flags"]["normalized"]:
                totals = [sum(row[key] for key in c.keys) for row in c.shown]
                values = [
                    value / total if total else 0
                    for value, total in zip(values, totals)
                ]
            upper = [base + delta for base, delta in zip(sums, values)]
            lower = None
            if c.family == "area":
                line = sampled_line(upper, curve)
                lower = sampled_line(sums, curve)
                if len(values) == 1:
                    for edge, height in ((line, upper[0]), (lower, sums[0])):
                        edge.replace([QPointF(-0.16, height), QPointF(0.16, height)])
            else:
                line = sampled_line(values, curve)
            color = c.color(k, i)
            if lower is not None:
                series = QAreaSeries(line, lower)
                line.setParent(series)
                lower.setParent(series)
                fill = QColor(color)
                fill.setAlpha(104)
                if c.variant in ("gradient", "interactive"):
                    gradient = QLinearGradient(0, 0, 0, 1)
                    gradient.setCoordinateMode(
                        QLinearGradient.CoordinateMode.ObjectBoundingMode
                    )
                    gradient.setColorAt(0, fill)
                    fill.setAlpha(16)
                    gradient.setColorAt(1, fill)
                    series.setBrush(QBrush(gradient))
                else:
                    series.setBrush(fill)
                if c.spec["flags"]["stacked"]:
                    sums = upper
            else:
                series = line
                series.setPointsVisible(len(values) == 1)
            series.setPen(QPen(color, 2))
            self.chart().addSeries(series)

    def _point(self, index):
        c = self.card
        area = self.chart().plotArea()
        n = len(c.shown)
        if c.spec["flags"]["layout_horizontal_bars"]:
            return QPointF(
                area.center().x(), area.top() + (index + 0.5) * area.height() / n
            )
        col = (
            (index + 0.5) / n
            if c.family in ("tooltip", "bar")
            else 0.5
            if n == 1
            else index / (n - 1)
        )
        return QPointF(area.left() + area.width() * col, area.bottom())

    def drawForeground(self, p, rect):
        super().drawForeground(p, rect)
        c = self.card
        if not getattr(c, "shown", None) or not self.chart().series():
            return
        area = self.chart().plotArea()
        if area.width() < 5 or area.height() < 5:
            return
        horizontal = c.spec["flags"]["layout_horizontal_bars"]
        p.save()
        p.setFont(QFont("Inter", 8))
        p.setPen(_ink(_tokens(c)["muted-foreground"]))
        stride = max(1, ceil(len(c.shown) / (max(1, area.width() // 62))))
        for j, row in enumerate(c.shown):
            pt = self._point(j)
            label = row[c.axis_key]
            if c.axis_key == "browser":
                label = c.label(label)
            if c.axis_key == "date":
                d = date.fromisoformat(label)
                label = d.strftime("%a" if c.family == "tooltip" else "%b %d")
            elif c.axis_key == "month" and c.variant not in (
                "negative",
                "label-custom",
            ):
                label = label[:3]
            if horizontal:
                if c.variant != "label-custom":
                    p.drawText(
                        QPointF(
                            area.left() - p.fontMetrics().horizontalAdvance(label) - 5,
                            pt.y() + 4,
                        ),
                        label,
                    )
                else:
                    self._draw_bar_label(p, j, pt, label)
            elif j % stride == 0 and c.spec["flags"]["show_x"]:
                p.drawText(
                    QPointF(
                        pt.x() - p.fontMetrics().horizontalAdvance(label) / 2,
                        area.bottom() + 16,
                    ),
                    label,
                )
            if c.variant == "negative":
                mark = self.chart().mapToPosition(
                    QPointF(j, row[c.keys[0]]), self.chart().series()[0]
                )
                p.drawText(
                    QPointF(
                        pt.x() - p.fontMetrics().horizontalAdvance(label) / 2,
                        mark.y()
                        + (p.fontMetrics().height() if row[c.keys[0]] < 0 else -5),
                    ),
                    label,
                )
            if c.family == "line" and (
                c.variant in ("dots", "dots-colors", "label", "label-custom")
                or len(c.shown) == 1
            ):
                for i, key in enumerate(c.keys):
                    center = self.chart().mapToPosition(
                        QPointF(j, row[key]), self.chart().series()[i]
                    )
                    color = self._mark_color(j, key, i)
                    p.save()
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(color)
                    p.drawEllipse(center, 4, 4)
                    p.restore()
            if (
                not horizontal
                and c.family in ("line", "bar")
                and c.variant in ("label", "label-custom", "dots-custom")
            ):
                series = self.chart().series()[0]
                mark = self.chart().mapToPosition(QPointF(j, row[c.keys[0]]), series)
                if c.variant == "dots-custom":
                    p.save()
                    p.setPen(QPen(c.color(c.keys[0]), 2))
                    p.drawLine(mark - QPointF(0, 8), mark + QPointF(0, 8))
                    p.setBrush(_ink(_tokens(c)["card"]))
                    p.drawEllipse(mark, 3.5, 3.5)
                    p.restore()
                else:
                    annotation = (
                        c.label(row[c.axis_key])
                        if c.variant == "label-custom"
                        else str(row[c.keys[0]])
                    )
                    p.drawText(
                        QPointF(
                            pt.x() - p.fontMetrics().horizontalAdvance(annotation) / 2,
                            mark.y() - 7,
                        ),
                        annotation,
                    )
        p.restore()
        if self.index >= 0:
            self._show_tip()

    def _draw_bar_label(self, painter, index, point, label):
        card = self.card
        key = card.keys[0]
        value = card.shown[index][key]
        row = len(card.shown) - 1 - index
        chart = self.chart()
        origin = chart.mapToPosition(QPointF(0, row)).x()
        tip = chart.mapToPosition(QPointF(value, row)).x()
        start, end = sorted((origin, tip))
        metrics = painter.fontMetrics()
        baseline = point.y() + 4
        if end - start >= metrics.horizontalAdvance(label) + 10:
            painter.save()
            painter.setPen(contrasting_ink(self._mark_color(index, key, 0)))
            painter.drawText(QPointF(start + 5, baseline), label)
            painter.restore()
            outside = str(value)
        else:
            outside = f"{label}  {value}"
        right_room = self.viewport().width() - end - 6
        left_room = start - 6
        place_left = value < 0 and left_room > right_room
        room = left_room if place_left else right_room
        text = metrics.elidedText(
            outside, Qt.TextElideMode.ElideRight, max(1, int(room))
        )
        x = start - metrics.horizontalAdvance(text) - 4 if place_left else end + 4
        painter.drawText(QPointF(x, baseline), text)

    def _show_tip(self):
        c = self.card
        if self.index >= len(c.shown):
            return
        row = c.shown[self.index]
        key = row[c.axis_key]
        variant = c.variant if c.family == "tooltip" else "default"
        if variant == "label-custom":
            key = c.label("activities")
        elif variant == "label-formatter":
            day = date.fromisoformat(key)
            key = f"{day:%B} {day.day}, {day.year}"
        elif c.variant == "interactive" and c.axis_key == "date":
            day = date.fromisoformat(key)
            key = f"{day:%b} {day.day}"
            if c.family in ("bar", "line"):
                key += f", {day.year}"
        lines = (
            []
            if c.spec["flags"].get("hide_label")
            or variant in ("label-none", "formatter", "advanced", "icons")
            else [f"<b>{escape(key)}</b>"]
        )
        for i, k in enumerate(c.keys):
            mark = {
                "indicator-none": "",
                "indicator-line": "┃",
            }.get(variant, "■")
            mark = {"line": "┃", "dashed": "┆"}.get(
                c.spec["flags"].get("indicator"), mark
            )
            label = (
                c.label("views")
                if c.variant == "interactive" and c.family in ("bar", "line")
                else c.label(k)
            )
            configured_icon = c.spec["config"].get(k, {}).get("icon")
            mark = {"TrendingUp": "↗", "TrendingDown": "↘"}.get(configured_icon, mark)
            if configured_icon in ("Footprints", "Waves"):
                mark = tooltip_icon(
                    configured_icon.lower(), self._mark_color(self.index, k, i).name()
                )
            if c.spec["flags"].get("hide_indicator") or variant == "formatter":
                mark = ""
            extra = " kcal" if variant in ("advanced", "formatter") else ""
            lines.append(
                f'<span style="color:{self._mark_color(self.index, k, i).name()}">{mark}</span> {escape(label)} &nbsp; <b>{row[k]:,}{extra}</b>'
            )
        if variant == "advanced":
            lines.append(f"Total &nbsp; <b>{sum(row[k] for k in c.keys):,} kcal</b>")
        html = "<br>".join(lines)
        if self.tip.text() != html:
            self.tip.setText(html)
            self.tip.adjustSize()
        pt = self._point(self.index)
        center_y = (
            pt.y()
            if c.spec["flags"]["layout_horizontal_bars"]
            else self.chart().plotArea().center().y()
        )
        self.tip.move(
            max(1, min(int(pt.x() + 6), self.width() - self.tip.width() - 3)),
            max(
                2,
                min(
                    int(center_y - self.tip.height() / 2),
                    self.viewport().height() - self.tip.height() - 2,
                ),
            ),
        )
        self.tip.show()

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        c = self.card
        area = self.chart().plotArea()
        if not c.shown or not area.contains(event.position()):
            self.leaveEvent(event)
            return
        self.index = min(
            range(len(c.shown)),
            key=lambda i: (self._point(i) - event.position()).manhattanLength(),
        )
        self._show_tip()

    def leaveEvent(self, event):
        self.index = (
            min(1, len(self.card.shown) - 1) if self.card.family == "tooltip" else -1
        )
        if self.index < 0:
            self.tip.hide()
        else:
            self._show_tip()
        super().leaveEvent(event)

    def keyPressEvent(self, event):
        if self.card.shown and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            step = 1 if event.key() == Qt.Key.Key_Right else -1
            start = 0 if self.index < 0 and step < 0 else self.index
            self.index = (start + step) % len(self.card.shown)
            self._show_tip()
        else:
            super().keyPressEvent(event)
