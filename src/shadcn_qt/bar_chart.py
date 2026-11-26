"""Native Qt Charts implementation of the grouped bar component."""

from PySide6.QtCharts import (
    QBarCategoryAxis,
    QBarSeries,
    QBarSet,
    QChart,
    QChartView,
    QValueAxis,
)
from PySide6.QtCore import QEvent, QMargins, Qt
from PySide6.QtGui import QCursor, QFont, QPainter, QPen
from PySide6.QtWidgets import QToolTip

from .inputs import _ink, _tokens


class BarChartView(QChartView):
    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and self.chart():
            self.styleChart()

    def styleChart(self):
        chart = self.chart()
        t = _tokens(self)
        chart.setBackgroundBrush(_ink(t["card"]))
        chart.setTitleBrush(_ink(t["foreground"]))
        chart.legend().setLabelColor(_ink(t["muted-foreground"]))
        for axis in chart.axes():
            axis.setLabelsBrush(_ink(t["muted-foreground"]))
            axis.setGridLinePen(QPen(_ink(t["border"]), 1))
            axis.setLineVisible(False)
        for series in chart.series():
            for index, bars in enumerate(series.barSets()):
                color = _ink(t[f"chart-{index % 5 + 1}"])
                bars.setColor(color)
                bars.setBorderColor(color)


def grouped_bars(categories, series, title):
    data = QChart()
    data.setTitle(title)
    data.setBackgroundRoundness(0)
    data.setMargins(QMargins(4, 4, 4, 4))
    heading_font = QFont("Inter")
    heading_font.setPixelSize(14)
    heading_font.setWeight(QFont.Weight.DemiBold)
    body_font = QFont("Inter")
    body_font.setPixelSize(11)
    data.setTitleFont(heading_font)
    data.legend().setFont(body_font)
    data.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
    bars = QBarSeries()
    bars.setBarWidth(0.70)
    values = []
    for name, numbers in (series or {}).items():
        if len(numbers) != len(categories):
            raise ValueError("Each series must have one value per category")
        group = QBarSet(name)
        group.append(list(numbers))
        bars.append(group)
        values.extend(numbers)
    data.addSeries(bars)
    x = QBarCategoryAxis()
    x.append(list(categories))
    y = QValueAxis()
    x.setGridLineVisible(False)
    x.setLabelsFont(body_font)
    y.setLabelsFont(body_font)
    low, high = min([0, *values]), max([0, *values])
    y.setRange(low, high if high > low else low + 1)
    y.applyNiceNumbers()
    y.setTickCount(3)
    y.setTruncateLabels(False)
    y.setLabelFormat("%g")
    data.addAxis(x, Qt.AlignmentFlag.AlignBottom)
    data.addAxis(y, Qt.AlignmentFlag.AlignLeft)
    bars.attachAxis(x)
    bars.attachAxis(y)
    view = BarChartView(data)
    view.setRenderHint(QPainter.RenderHint.Antialiasing)
    view.setMinimumSize(240, 160)
    view.setAccessibleName(title)

    def show_value(inside, index, bar_set):
        axis = next(
            (
                axis
                for axis in bars.attachedAxes()
                if isinstance(axis, QBarCategoryAxis)
                and axis.orientation() == Qt.Orientation.Horizontal
            ),
            None,
        )
        if (
            not inside
            or axis is None
            or not 0 <= index < min(axis.count(), bar_set.count())
        ):
            QToolTip.hideText()
            return
        QToolTip.showText(
            QCursor.pos(),
            f"{axis.at(index)} · {bar_set.label()}: {bar_set.at(index):g}",
            view,
        )

    bars.hovered.connect(show_value)
    view.styleChart()
    return view
