"""Render each catalog entry from its public factory and example options."""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from PySide6.QtCore import QCoreApplication, QDate, QEvent, QLocale, QPoint, Qt
from PySide6.QtGui import QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QCalendarWidget, QLabel, QToolTip

from shadcn_qt import apply_theme, components, create
from shadcn_qt.catalog import COLLECTIONS
from shadcn_qt.common import role
from shadcn_qt.gallery import Preview


def settle():
    app = QApplication.instance()
    app.processEvents()
    app.processEvents()


def open_preview(widget, entry):
    slug = entry.slug
    if entry.presentation == "dialog":
        widget.open()
        return widget
    if entry.presentation == "toast":
        widget.show()
        return widget
    if slug in ("hover-card", "popover"):
        widget.openPopup()
        return widget.popup
    if slug == "context-menu":
        widget.customContextMenuRequested.emit(widget.rect().center())
        return widget.contextMenu
    if slug == "dropdown-menu":
        menu = widget.menu()
        menu.popup(widget.mapToGlobal(QPoint(0, widget.height() + 2)))
        return menu
    if slug in ("menubar", "navigation-menu"):
        action = widget.actions()[0]
        widget.setActiveAction(action)
        menu = action.menu()
        menu.popup(widget.mapToGlobal(widget.actionGeometry(action).bottomLeft()))
        return menu
    if slug in ("combobox", "select", "native-select"):
        widget.showPopup()
        return widget.view().window()
    if slug == "tooltip":
        widget.click()
        return next(
            tip
            for tip in QApplication.topLevelWidgets()
            if isinstance(tip, QLabel)
            and tip.windowType() == Qt.WindowType.ToolTip
            and tip.isVisible()
            and tip.text() == widget.toolTip()
        )
    if slug == "date-picker":
        arrow = QPoint(widget.width() - 9, widget.height() // 2)
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton, pos=arrow)
        return widget.calendarWidget().window()
    return None


def thumbnail(entry, collection):
    slug = entry.slug
    if collection != "Components":
        size = {"Blocks": (970, 610), "Charts": (580, 370), "Typeset": (745, 575)}[
            collection
        ]
        widget = create(slug, **entry.example)
        for calendar in widget.findChildren(QCalendarWidget):
            calendar.setSelectedDate(QDate(2026, 11, 12))
        widget.resize(*size)
        widget.show()
        widget.clearFocus()
        settle()
        target = widget
        if slug == "sidebar-13":
            widget.trigger.click()
            target = widget.dialog
            settle()
        shot = target.grab()
        if target is not widget:
            target.close()
        widget.close()
        widget.deleteLater()
        return shot

    stage = role(Preview(), "preview-canvas")
    # The canvas determines the coordinate system for Qt's top-level popups.
    stage.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    stage.move(12, 12)
    stage.resize(660, 300)
    stage.layout().setStretch(1, 100)
    widget = create(slug, parent=stage, **entry.example)
    if slug in ("calendar", "date-picker"):
        date = QDate(2026, 11, 12)
        if slug == "calendar":
            widget.setSelectedDate(date)
        else:
            widget.setDate(date)
    if entry.presentation == "inline":
        stage.present(widget, slug, entry.example)
    if slug == "date-picker":
        stage.resize(660, 350)
        stage.layout().setContentsMargins(22, 16, 22, 228)
    stage.show()
    stage.setFocus()
    settle()
    if slug in ("spinner", "skeleton"):
        # Capture the same animation frame on each run.
        widget.timer.stop()
        widget.clock = Mock(wraps=widget.clock)
        widget.clock.elapsed.return_value = 0
    tip = open_preview(widget, entry)
    settle()
    if tip is not None and not tip.isVisible():
        raise RuntimeError(f"{slug} popup did not open")
    shot = stage.grab()
    if tip is not None:
        origin = (
            tip.frameGeometry().topLeft()
            if entry.presentation == "dialog"
            else tip.mapToGlobal(QPoint(0, 0))
        )
        point = stage.mapFromGlobal(origin)
        if not stage.rect().contains(tip.rect().translated(point)):
            raise RuntimeError(
                f"{slug} popup {tip.rect().translated(point)} extends beyond {stage.rect()}"
            )
        painter = QPainter(shot)
        painter.drawPixmap(point, tip.grab())
        painter.end()
        if slug == "tooltip":
            QToolTip.hideText()
        tip.hide()
    stage.close()
    stage.deleteLater()
    return shot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--mode", choices=("light", "dark", "both"), default="both")
    parser.add_argument("--group", choices=COLLECTIONS)
    parser.add_argument("--slug")
    args = parser.parse_args()
    groups = (args.group,) if args.group else COLLECTIONS
    entries = [
        (collection, entry)
        for collection in groups
        for entry in components(collection=collection)
        if args.slug is None or entry.slug == args.slug
    ]
    if not entries:
        parser.error(f"No catalog entry matches {args.slug!r}")

    # At 2x scale the default offscreen display is only 400 logical pixels wide.
    # Give Qt room to position native menus below their triggers.
    os.environ["QT_SCALE_FACTOR"] = "2"
    QLocale.setDefault(QLocale("en_GB"))
    with TemporaryDirectory() as scratch:
        screen = Path(scratch) / "screen.json"
        screen.write_text(
            json.dumps(
                {"screens": [{"name": "Preview", "width": 2400, "height": 1600}]}
            ),
            encoding="utf-8",
        )
        app = QApplication(
            [
                "lyra-qt-previews",
                "-platform",
                f"offscreen:configfile={screen}",
                "-style",
                "Fusion",
            ]
        )
    app.setQuitOnLastWindowClosed(False)
    app.setCursorFlashTime(0)
    for mode in ("light", "dark") if args.mode == "both" else (args.mode,):
        apply_theme(app, mode)
        directory = args.destination / mode
        directory.mkdir(exist_ok=True, parents=True)
        for collection, entry in entries:
            shot = thumbnail(entry, collection)
            image_file = directory / f"{entry.slug}.webp"
            # The Qt WebP plugin encodes losslessly at quality 100.
            if shot.isNull() or not shot.save(str(image_file), "WEBP", 100):
                raise RuntimeError(f"Could not save {image_file}")
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            settle()
            print(mode, entry.slug, shot.width(), shot.height(), flush=True)


if __name__ == "__main__":
    main()
