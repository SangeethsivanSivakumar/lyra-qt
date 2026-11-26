import inspect
import unittest

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QWidget

from shadcn_qt import apply_theme, components, create
from shadcn_qt.common import FACTORIES
from shadcn_qt.gallery import Gallery


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_all_examples_and_factory_signatures(self):
        entries = components()
        self.assertEqual({entry.slug for entry in entries}, set(FACTORIES))
        parent = QWidget()
        for entry in entries:
            with self.subTest(entry=entry.slug):
                factory = FACTORIES[entry.slug][0]
                self.assertEqual(str(inspect.signature(factory)), entry.signature)
                widget = create(entry.slug, parent=parent, **entry.example)
                self.assertIs(widget.parentWidget(), parent)
                self.assertEqual(entry.qt_type, type(widget).__name__)
                self.assertEqual(widget.isWindow(), entry.presentation != "inline")
        self.assertEqual([e.slug for e in components("DATA-TABLE")], ["data-table"])
        self.assertEqual(components("missing_xyz"), [])

    def test_signals_and_widget_composition(self):
        action = create("button", text="Save")
        calls = QSignalSpy(action.clicked)
        card = create("card", body=create("input"), action=action)
        action.click()
        self.assertEqual(calls.count(), 1)
        self.assertIs(action.parentWidget(), card)
        pager = create("pagination", count=2)
        changes = QSignalSpy(pager.indexChanged)
        pager.next.click()
        self.assertEqual(changes.at(0), [1])
        self.assertFalse(pager.next.isEnabled())

    def test_table_filter_and_numeric_sort(self):
        grid = create(
            "data-table", headers=["Name", "Qty"], rows=[["First", 10], ["Second", 2]]
        )
        grid.view.sortByColumn(1, Qt.SortOrder.AscendingOrder)
        self.assertEqual(grid.proxy.index(0, 0).data(), "Second")
        grid.search.setText("FIRST")
        self.assertEqual(grid.proxy.rowCount(), 1)
        self.assertEqual(grid.proxy.index(0, 1).data(), 10)
        grid.search.clear()
        self.assertEqual(grid.proxy.rowCount(), 2)

    def test_otp_and_questionnaire(self):
        otp = create("input-otp", length=4)
        QTest.keyClicks(otp, "3a12")
        self.assertEqual(otp.text(), "312")
        self.assertFalse(otp.hasAcceptableInput())
        QTest.keyClicks(otp, "4")
        self.assertTrue(otp.hasAcceptableInput())
        form = create(
            "questionnaire",
            questions=[
                {
                    "id": "q",
                    "title": "Choose",
                    "type": "multiple",
                    "options": ["A", "B"],
                },
                {"id": "n", "title": "Note", "optional": True},
            ],
        )
        self.assertFalse(form.next.isEnabled())
        from PySide6.QtWidgets import QCheckBox

        form.findChildren(QCheckBox)[0].setChecked(True)
        form.next.click()
        sent = QSignalSpy(form.submitted)
        form.next.click()
        self.assertEqual(sent.at(0), [{"q": ["A"], "n": ""}])

    def test_dialog_and_toast_lifecycle(self):
        parent = QWidget()
        apply_theme(parent, "dark")
        parent.show()
        dialog = create("alert-dialog", parent=parent)
        accepted = QSignalSpy(dialog.accepted)
        dialog.open()
        self.assertTrue(dialog.isVisible())
        dialog.accept()
        self.assertEqual(accepted.count(), 1)
        toast = create("toast", text="Saved", duration_ms=10, parent=parent)
        toast.show()
        self.assertTrue(toast.isVisible())
        self.assertTrue(QSignalSpy(toast.timer.timeout).wait(1000))
        self.assertFalse(toast.isVisible())
        parent.close()

    def test_gallery_renders_and_switches_modes(self):
        gallery = Gallery()
        gallery.show()
        for mode in ("Dark", "Light"):
            gallery.mode.setCurrentText(mode)
            for index in range(gallery.listing.count()):
                gallery.listing.setCurrentRow(index)
                self.app.processEvents()
                with self.subTest(
                    mode=mode, entry=gallery.listing.currentItem().text()
                ):
                    self.assertFalse(gallery.grab().isNull())
                    self.assertTrue(gallery.usage.toPlainText())
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        gallery.search.setText("no-match-found")
        self.assertIsNone(gallery.demo)
        gallery.close()
