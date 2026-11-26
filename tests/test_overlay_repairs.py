import unittest

from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt
from PySide6.QtGui import QHelpEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QLineEdit,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from shadcn_qt import apply_theme, create
from shadcn_qt.theme import colors


class OverlayRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def host(self, mode, width=800, height=600):
        owner = QWidget()
        owner.move(80, 80)
        owner.resize(width, height)
        apply_theme(owner, mode)
        owner.show()
        self.addCleanup(owner.close)
        self.app.processEvents()
        return owner

    def test_wrapped_body_scrolls_only_when_necessary_and_footer_stays_visible(self):
        for mode in ("light", "dark"):
            for slug in ("dialog", "alert-dialog", "sheet", "drawer"):
                with self.subTest(mode=mode, slug=slug):
                    owner = self.host(mode)
                    text = "Term and condition. " * 20
                    dialog = create(slug, body=text, parent=owner)
                    dialog.open()
                    self.app.processEvents()
                    body = next(
                        w for w in dialog.findChildren(QLabel) if w.text() == text
                    )
                    self.assertGreaterEqual(
                        body.height(), body.heightForWidth(body.width())
                    )
                    self.assertFalse(dialog.scroll.verticalScrollBar().isVisible())
                    owner.resize(320, 180)
                    body.setText(text * 5)
                    self.app.processEvents()
                    self.app.processEvents()
                    self.assertLessEqual(dialog.height(), owner.height())
                    self.assertGreaterEqual(
                        body.height(), body.heightForWidth(body.width())
                    )
                    bar = dialog.scroll.verticalScrollBar()
                    self.assertTrue(bar.isVisible())
                    bar.setValue(bar.maximum())
                    end = body.mapTo(dialog.scroll.viewport(), body.rect().bottomLeft())
                    self.assertLess(end.y(), dialog.scroll.viewport().height())
                    self.assertTrue(dialog.rect().contains(dialog.buttons.geometry()))
                    dialog.close()
                    owner.close()

    def test_deleting_visible_surface_scrubs_owner_backdrop(self):
        for slug in ("dialog", "alert-dialog", "sheet", "drawer"):
            with self.subTest(slug=slug):
                owner = self.host("dark")
                dialog = create(slug, parent=owner)
                dialog.open()
                self.app.processEvents()
                shade = next(
                    w
                    for w in owner.findChildren(QFrame)
                    if w.property("surface") == "overlay-shade"
                )
                self.assertTrue(shade.isVisible())
                dialog.deleteLater()
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
                self.assertFalse(
                    any(
                        w.isVisible() and w.property("surface") == "overlay-shade"
                        for w in owner.findChildren(QFrame)
                    )
                )
                owner.close()

    def test_keyboard_popup_edits_supplied_content_then_restores_focus(self):
        for mode in ("light", "dark"):
            for slug in ("hover-card", "popover"):
                with self.subTest(mode=mode, slug=slug):
                    owner = self.host(mode)
                    body = QWidget()
                    layout = QVBoxLayout(body)
                    editor = QLineEdit()
                    layout.addWidget(QLabel("Reference"))
                    layout.addWidget(editor)
                    trigger = create(slug, parent=owner, body=body)
                    QVBoxLayout(owner).addWidget(trigger)
                    trigger.show()
                    owner.activateWindow()
                    trigger.setFocus()
                    self.app.processEvents()
                    self.assertTrue(trigger.hasFocus())
                    QTest.keyClick(trigger, Qt.Key.Key_Space)
                    self.app.processEvents()
                    self.assertTrue(trigger.popup.isVisible())
                    self.assertTrue(editor.hasFocus())
                    QTest.keyClicks(self.app.focusWidget(), "REF247")
                    self.assertEqual(editor.text(), "REF247")
                    QTest.keyClick(self.app.focusWidget(), Qt.Key.Key_Escape)
                    QTest.qWait(20)
                    self.assertFalse(trigger.popup.isVisible())
                    self.assertTrue(trigger.hasFocus())
                    owner.close()

    def test_tooltip_follows_each_trigger_with_inverse_palette_and_arrow(self):
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                owner = self.host(mode, 420, 180)
                layout = QVBoxLayout(owner)
                button = create("tooltip", child="Archive", text="Archive account")
                field = create("tooltip", child=QLineEdit(), text="Enter a reference")
                layout.addWidget(button)
                layout.addWidget(field)
                self.app.processEvents()
                for trigger in (button, field):
                    if trigger is button:
                        button.click()
                    else:
                        anchor = field.rect().center()
                        self.app.sendEvent(
                            field,
                            QHelpEvent(
                                QEvent.Type.ToolTip, anchor, field.mapToGlobal(anchor)
                            ),
                        )
                    self.app.processEvents()
                    self.assertEqual(QToolTip.text(), trigger.toolTip())
                    tip = next(
                        w
                        for w in self.app.topLevelWidgets()
                        if isinstance(w, QLabel)
                        and w.windowType() == Qt.WindowType.ToolTip
                        and w.isVisible()
                        and w.text() == trigger.toolTip()
                    )
                    self.assertEqual(
                        tip.palette().toolTipBase().color().name(),
                        colors(mode)["foreground"],
                    )
                    self.assertEqual(
                        tip.palette().toolTipText().color().name(),
                        colors(mode)["background"],
                    )
                    self.assertLessEqual(
                        tip.geometry().bottom(), trigger.mapToGlobal(QPoint(0, 0)).y()
                    )
                    y = tip.height() - 2
                    self.assertTrue(tip.mask().contains(QPoint(tip.width() // 2, y)))
                    self.assertFalse(tip.mask().contains(QPoint(0, y)))
                tip.hide()
                owner.close()
