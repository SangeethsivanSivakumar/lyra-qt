"""Convert the published OKLCH palette to sRGB for Qt."""

import json
import math
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QPainter,
    QPalette,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).with_name("assets")


def _srgb(value):
    values = value.removeprefix("oklch(").removesuffix(")").split()
    lightness, chroma, hue = map(float, values[:3])
    a = chroma * math.cos(math.radians(hue))
    b = chroma * math.sin(math.radians(hue))
    l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (lightness - 0.0894841775 * a - 1.291485548 * b) ** 3
    linear = (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
    )

    def channel(v):
        v = max(0, min(1, v))
        return round(
            255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)
        )

    red, green, blue = map(channel, linear)
    if len(values) > 3:
        alpha = round(255 * float(values[4].rstrip("%")) / 100)
        return f"rgba({red},{green},{blue},{alpha})"
    return f"#{red:02x}{green:02x}{blue:02x}"


@lru_cache(maxsize=2)
def colors(mode):
    if mode not in ("light", "dark"):
        raise ValueError("mode must be light or dark")
    tokens = json.loads((ASSETS / "preset.json").read_text(encoding="utf-8"))[
        "cssVars"
    ][mode]
    palette = {k: _srgb(v) for k, v in tokens.items() if v.startswith("oklch(")}
    palette["field-fill"] = "rgba(0,0,0,0)"
    if mode == "dark":
        # Lyra applies its translucent input color at 30% opacity.
        channels = palette["input"].removeprefix("rgba(").removesuffix(")").split(",")
        red, green, blue, alpha = map(int, channels)
        palette["field-fill"] = f"rgba({red},{green},{blue},{round(alpha * 0.3)})"
    return palette


def contrasting_ink(background):
    """Pick the black or white text colour with greater relative-luminance contrast."""
    channels = [background.redF(), background.greenF(), background.blueF()]
    linear = [
        v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels
    ]
    luminance = sum(v * weight for v, weight in zip(linear, (0.2126, 0.7152, 0.0722)))
    return QColor("black" if luminance > 0.179 else "white")


def icon(name, color):
    return QIcon(_cached_icon(name, QColor(color).name()))


@lru_cache(maxsize=192)
def _cached_icon(name, color):
    svg = (ASSETS / "icons" / (name + ".svg")).read_bytes()
    svg = svg.replace(b"currentColor", color.encode())
    renderer = QSvgRenderer(QByteArray(svg))
    glyph = QIcon()
    for size in (16, 24, 32, 48, 64):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        glyph.addPixmap(pixmap)
    return glyph


def load_font():
    if "Inter" not in QFontDatabase.families():
        QFontDatabase.addApplicationFont(str(ASSETS / "Inter.ttf"))


def apply_theme(target, mode="light"):
    """Style a QApplication or a single QWidget subtree, including its native controls."""
    t = colors(mode)
    load_font()
    font = QFont("Inter")
    font.setPixelSize(13)
    if target.property("shadcnMode") is not None:
        target.setStyleSheet("")
    target.setFont(font)
    target.setProperty("shadcnMode", mode)
    palette = QPalette(target.palette())
    roles = {
        "Window": "background",
        "WindowText": "foreground",
        "Base": "background",
        "AlternateBase": "muted",
        "Text": "foreground",
        "Button": "secondary",
        "ButtonText": "secondary-foreground",
        "Highlight": "accent",
        "HighlightedText": "accent-foreground",
        "PlaceholderText": "muted-foreground",
        "ToolTipBase": "foreground",
        "ToolTipText": "background",
        "Link": "primary",
    }
    for key, token in roles.items():
        palette.setColor(getattr(QPalette.ColorRole, key), QColor(t[token]))
    target.setPalette(palette)
    if hasattr(target, "setAutoFillBackground"):
        target.setAutoFillBackground(True)
    style = "\n".join(
        path.read_text(encoding="utf-8") for path in sorted(ASSETS.glob("*.qss"))
    )
    accent = QColor(t["primary"])
    destructive = QColor(t["destructive"])

    def tint(color, alpha):
        return f"rgba({color.red()}, {color.green()}, {color.blue()}, {alpha})"

    t = {
        **t,
        "primary-hover": tint(accent, 215),
        "destructive-tint": tint(destructive, 28 if mode == "light" else 50),
        "destructive-hover": tint(destructive, 52 if mode == "light" else 76),
    }
    style = style.replace(
        "@caret", (ASSETS / "icons" / f"caret-down-{mode}.svg").as_posix()
    )
    style = style.replace(
        "@check", (ASSETS / "icons" / "check-foreground.svg").as_posix()
    )
    style = style.replace(
        "@minus", (ASSETS / "icons" / "minus-foreground.svg").as_posix()
    )
    for key in sorted(t, key=len, reverse=True):
        style = style.replace("$" + key, t[key])
    target.setStyleSheet(style)
