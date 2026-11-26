import unittest

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QKeySequence,
    QPixmap,
    qt_set_sequence_auto_mnemonic,
)
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QLabel,
    QListWidgetItem,
    QPushButton,
)

from shadcn_qt import apply_theme, create
from shadcn_qt.theme import colors


class NavigationRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_accordion_preserves_page_identity_icon_and_insertion_behavior(self):
        mnemonic_enabled = not QKeySequence.mnemonic("&Test").isEmpty()
        qt_set_sequence_auto_mnemonic(True)
        self.addCleanup(qt_set_sequence_auto_mnemonic, mnemonic_enabled)
        supplied = create("card", title="Nested surface")
        accordion = create(
            "accordion", sections=[("&First", "First body"), ("&Second", supplied)]
        )
        inserted = QLabel("Inserted")
        accordion.insertItem(0, inserted, "&Third")
        accordion.resize(370, 230)
        apply_theme(accordion, "dark")
        accordion.show()
        self.addCleanup(accordion.close)
        self.app.processEvents()
        self.assertIs(accordion.widget(0), inserted)
        self.assertEqual(accordion.indexOf(supplied), 2)
        accordion.setCurrentWidget(supplied)
        self.assertIs(accordion.currentWidget(), supplied)
        self.assertEqual(
            supplied.grab().toImage().pixelColor(5, 5), QColor(colors("dark")["card"])
        )
        headers = {
            w.text(): w
            for w in accordion.findChildren(
                QAbstractButton, options=Qt.FindChildOption.FindDirectChildrenOnly
            )
        }
        self.assertEqual(headers["&Third"].focusPolicy(), Qt.FocusPolicy.StrongFocus)
        self.assertGreaterEqual(headers["&Third"].minimumHeight(), 35)
        headers["&Third"].setFocus()
        QTest.keyClick(headers["&Third"], Qt.Key.Key_Down)
        self.assertIs(self.app.focusWidget(), headers["&First"])
        changed = QSignalSpy(accordion.currentChanged)
        QTest.keyClick(headers["&First"], Qt.Key.Key_T, Qt.KeyboardModifier.AltModifier)
        self.assertTrue(changed.count() or changed.wait(1000))
        self.assertEqual(accordion.currentIndex(), 0)
        pix = QPixmap(16, 16)
        pix.fill(QColor("#ff00ff"))
        accordion.setItemIcon(0, QIcon(pix))
        img = headers["&Third"].grab().toImage()
        self.assertTrue(
            any(
                img.pixelColor(x, y) == QColor("#ff00ff")
                for y in range(img.height())
                for x in range(img.width())
            )
        )
        accordion.removeItem(0)
        self.assertEqual(accordion.indexOf(supplied), 1)

    def test_sidebar_preserves_application_roles_and_collapse_capability(self):
        for title, icons in (
            ("", []),
            ("Text", []),
            ("", ["receipt"]),
            ("Text", ["receipt"]),
        ):
            with self.subTest(title=title, icons=icons):
                widget = create(
                    "sidebar", items=["Statement"], title=title, icons=icons
                )
                item = widget.item(0)
                item.setData(Qt.ItemDataRole.UserRole, 123)
                item.setData(int(Qt.ItemDataRole.UserRole) + 1, "application data")
                widget.addItem(QListWidgetItem("Custom row"))
                apply_theme(widget, "dark")
                self.assertEqual(item.data(Qt.ItemDataRole.UserRole), 123)
                self.assertEqual(
                    item.data(int(Qt.ItemDataRole.UserRole) + 1), "application data"
                )
                size_range = (widget.minimumWidth(), widget.maximumWidth())
                widget.toggleCollapsed()
                self.assertEqual(widget.collapsed, bool(title and icons))
                widget.toggleCollapsed()
                self.assertEqual(
                    (widget.minimumWidth(), widget.maximumWidth()), size_range
                )

    def test_carousel_keeps_arrow_ownership_and_slide_interactivity(self):
        page = QPushButton("Action")
        frame = create("carousel", pages=[page, "Second"])
        frame.resize(350, 130)
        frame.show()
        self.addCleanup(frame.close)
        self.app.processEvents()
        pager = frame.pager
        self.assertEqual(pager.pageButtons, [])
        self.assertTrue(pager.isAncestorOf(pager.next))
        pager.setEnabled(False)
        pager.next.click()
        self.assertEqual(frame.stack.currentIndex(), 0)
        self.assertTrue(page.isEnabled())
        pager.setEnabled(True)
        QTest.mouseClick(pager.next, Qt.MouseButton.LeftButton)
        self.assertEqual(frame.stack.currentIndex(), 1)
        self.assertFalse(pager.next.isEnabled())

    def test_selected_command_uses_muted_surface(self):
        for mode in ("light", "dark"):
            with self.subTest(mode=mode):
                command = create("command", items=["One", "Two"])
                apply_theme(command, mode)
                command.show()
                self.app.processEvents()
                bounds = command.results.visualItemRect(command.results.currentItem())
                image = command.results.viewport().grab().toImage()
                self.assertEqual(
                    image.pixelColor(bounds.right() - 10, bounds.center().y()),
                    QColor(colors(mode)["muted"]),
                )
                command.close()
