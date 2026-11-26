"""Polar geometry and hit testing for the shadcn radar, pie and radial variants."""

from html import escape
from math import cos, radians, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QToolTip, QWidget

from .inputs import _ink, _tokens
from .theme import contrasting_ink


def polar(radius, angle):
    return QPointF(radius * cos(radians(angle)), -radius * sin(radians(angle)))


def circle(radius):
    return QRectF(-radius, -radius, radius * 2, radius * 2)


def sector(inner, outer, start, length):
    path = QPainterPath()
    path.arcMoveTo(circle(outer), start)
    path.arcTo(circle(outer), start, length)
    if inner > 0:
        path.lineTo(polar(inner, start + length))
        path.arcTo(circle(inner), start + length, -length)
    else:
        path.lineTo(0, 0)
    path.closeSubpath()
    return path


class PolarView(QWidget):
    def __init__(self, card):
        super().__init__(card)
        self.card = card
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName(card.spec["title"])
        self.hits = []
        self.index = -1

    def redraw(self):
        self.hits.clear()
        self.index = -1
        self.update()

    def paintEvent(self, event):
        c = self.card
        self.hits.clear()
        if not c.shown:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        self.ink = _ink(_tokens(c)["foreground"])
        self.muted = _ink(_tokens(c)["muted-foreground"])
        self.surface = _ink(_tokens(c)["card"])
        self.grid = _ink(_tokens(c)["border"])
        p.setFont(QFont("Inter", 9))
        r = max(1, min(self.width() / 2 - 48, self.height() / 2 - 21, 132))
        if c.family == "pie":
            self._pie(p, r)
        elif c.family == "radar":
            label_height = p.fontMetrics().height() * (
                2 if c.variant == "label-custom" else 1
            )
            self._radar(p, min(r, max(1, self.height() / 2 - 20 - label_height / 2)))
        else:
            self._radial(p, r)
        p.end()

    def _text(self, p, pt, text, color=None):
        p.setPen(color or self.ink)
        p.drawText(
            QRectF(pt.x() - 68, pt.y() - 18, 136, 36),
            Qt.AlignmentFlag.AlignCenter,
            str(text),
        )

    def _center(self, p, value):
        p.save()
        p.setFont(QFont("Inter", 18, QFont.Weight.Bold))
        self._text(p, QPointF(0, -6), f"{value:,}")
        p.setFont(QFont("Inter", 9))
        self._text(p, QPointF(0, 15), "Visitors", self.muted)
        p.restore()

    def _pie(self, p, r):
        c = self.card
        v = c.variant
        for layer, key in enumerate(c.keys):
            total = sum(row[key] for row in c.shown)
            start = 0
            for i, row in enumerate(c.shown):
                length = 360 * row[key] / total if total else 0
                active = (v == "interactive" and i == c.active) or (
                    v == "donut-active" and i == 0
                )
                inner = r * 0.57 if v.startswith("donut") or v == "interactive" else 0
                outer = r
                if v == "stacked":
                    inner, outer = (0, r * 0.5) if layer == 0 else (r * 0.59, r)
                color = c.color(row[c.axis_key], i)
                path = sector(inner, outer * (1.07 if active else 1), start, length)
                p.setPen(
                    Qt.PenStyle.NoPen
                    if v == "separator-none"
                    else QPen(self.surface, 2)
                )
                p.fillPath(path, color)
                p.drawPath(path)
                if active and v == "interactive":
                    ring = sector(r * 1.10, r * 1.16, start, length)
                    p.fillPath(ring, color)
                    path = path.united(ring)
                self.hits.append((path, i, key))
                mid = start + length / 2
                if v in ("label", "label-custom"):
                    if v == "label":
                        p.setPen(self.muted)
                        p.drawLine(polar(r, mid), polar(r + 9, mid))
                    self._text(p, polar(r + 15, mid), row[key])
                if v == "label-list":
                    self._text(
                        p,
                        polar(r * 0.66, mid),
                        c.label(row[c.axis_key]),
                        contrasting_ink(color),
                    )
                start += length
        if v == "donut-text":
            self._center(p, sum(row[c.keys[0]] for row in c.shown))
        if v == "interactive":
            self._center(p, c.shown[c.active][c.keys[0]])

    def _radar(self, p, r):
        c = self.card
        v = c.variant
        n = len(c.shown)
        angles = [90 - i * 360 / n for i in range(n)]
        peak = max(1, max(row[k] for row in c.shown for k in c.keys))
        grid_fill = "fill" in v
        if v != "grid-none":
            levels = (1,) if v == "grid-custom" else (1, 0.75, 0.5, 0.25)
            for factor in levels:
                p.setPen(QPen(self.grid, 1))
                tint = QColor(c.color(c.keys[0]))
                tint.setAlpha(23)
                p.setBrush(QBrush(tint) if grid_fill else Qt.BrushStyle.NoBrush)
                if "circle" in v:
                    p.drawEllipse(circle(r * factor))
                else:
                    p.drawPolygon(QPolygonF([polar(r * factor, a) for a in angles]))
            if v not in ("grid-custom", "grid-circle-no-lines", "grid-circle-fill"):
                for a in angles:
                    p.drawLine(QPointF(), polar(r, a))
        for j, a in enumerate(angles):
            row = c.shown[j]
            label = row[c.axis_key]
            if v == "label-custom":
                label = f"{row[c.keys[0]]}/{row[c.keys[1]]}\n{label}"
            anchor = polar(r + 13, a)
            width = max(
                (
                    p.fontMetrics().horizontalAdvance(line)
                    for line in label.splitlines()
                ),
                default=0,
            )
            shift = min(
                width / 2, max(0, self.width() / 2 - abs(anchor.x()) - width / 2 - 3)
            )
            if abs(anchor.x()) > 2:
                anchor.setX(anchor.x() + (shift if anchor.x() > 0 else -shift))
            self._text(p, anchor, label, self.muted)
            self.hits.append((sector(0, r + 12, a - 180 / n, 360 / n), j, None))
        for i, k in enumerate(c.keys):
            pts = QPolygonF(
                [polar(r * row[k] / peak, a) for row, a in zip(c.shown, angles)]
            )
            color = c.color(k, i)
            tint = QColor(color)
            tint.setAlpha(94)
            p.setPen(QPen(color, 2 if v == "lines-only" else 1))
            p.setBrush(Qt.BrushStyle.NoBrush if v == "lines-only" else QBrush(tint))
            p.drawPolygon(pts)
            if v == "dots":
                p.setBrush(color)
                for pt in pts:
                    p.drawEllipse(pt, 3.5, 3.5)

    def _radial(self, p, r):
        c = self.card
        v = c.variant
        if v == "stacked":
            row = c.shown[0]
            total = sum(row[k] for k in c.keys)
            start = 0
            p.translate(0, r * 0.3)
            for i, k in enumerate(c.keys):
                length = 180 * row[k] / total if total else 0
                path = sector(r * 0.72, r, start, length)
                p.fillPath(path, c.color(k, i))
                hit = path.translated(0, r * 0.3)
                self.hits.append((hit, 0, k))
                start += length
            self._center(p, total)
            return
        key = c.keys[0]
        peak = max(1, max(row[key] for row in c.shown))
        step = r * 0.74 / len(c.shown)
        for i, row in enumerate(c.shown):
            single = v in ("text", "shape")
            outer = r if single else r - i * step
            inner = outer - (
                r * (0.14 if v == "text" else 0.28) if single else step * 0.77
            )
            start = -90 if v == "label" else 0
            sweep = {"text": 250, "shape": 100, "label": 360}.get(v, 360)
            path = sector(inner, outer, start, sweep * row[key] / peak)
            if v == "grid":
                p.setPen(QPen(self.grid, 1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(circle(outer))
            else:
                p.fillPath(sector(inner, outer, 0, 360), _ink(_tokens(c)["muted"]))
            p.fillPath(path, c.color(row[c.axis_key], i))
            self.hits.append((path, i, key))
            if v == "label":
                # A solid surface keeps the entire word readable across the curved track edge.
                label = c.label(row[c.axis_key])
                baseline = (outer + inner) / 2 + p.fontMetrics().ascent() / 3
                bounds = (
                    p.fontMetrics().boundingRect(label).translated(4, round(baseline))
                )
                p.fillRect(bounds.adjusted(-2, -1, 2, 1), self.surface)
                p.setPen(self.ink)
                p.drawText(QPointF(4, baseline), label)
        if v in ("text", "shape"):
            self._center(p, c.shown[0][key])

    def _tip(self, index, key, pos):
        c = self.card
        row = c.shown[index]
        names = [key] if key else c.keys
        self.setAccessibleDescription(
            ", ".join([row[c.axis_key], *(f"{c.label(k)} {row[k]}" for k in names)])
        )
        if not c.spec["flags"]["tooltip"]:
            return
        category = row[c.axis_key]
        parts = []
        if not c.spec["flags"].get("hide_label") and not (
            c.family == "pie" and c.variant == "stacked"
        ):
            parts.append(escape(category))
        for name in names:
            label = c.label(name)
            if (
                c.family == "pie"
                and c.variant not in ("label-custom", "label-list")
                or c.family == "radial"
                and c.axis_key == "browser"
                and c.variant != "stacked"
            ):
                label = c.label(category)
            if c.family == "pie" and c.variant == "stacked":
                label = c.label(name) + " · " + c.label(category)
            parts.append(f"{escape(label)} &nbsp; <b>{row[name]:,}</b>")
        QToolTip.showText(pos, "<qt>" + "<br>".join(parts) + "</qt>", self)

    def mouseMoveEvent(self, event):
        if self.card.spec["flags"]["tooltip"]:
            pt = event.position() - QPointF(self.width() / 2, self.height() / 2)
            for path, i, key in reversed(self.hits):
                if path.contains(pt):
                    self._tip(i, key, event.globalPosition().toPoint())
                    return
            QToolTip.hideText()
        super().mouseMoveEvent(event)

    def keyPressEvent(self, event):
        if self.card.shown and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            step = 1 if event.key() == Qt.Key.Key_Right else -1
            start = 0 if self.index < 0 and step < 0 else self.index
            self.index = (start + step) % len(self.card.shown)
            self._tip(self.index, None, self.mapToGlobal(self.rect().center()))
        else:
            super().keyPressEvent(event)
