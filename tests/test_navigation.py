import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QFrame, QVBoxLayout

from shadcn_qt import apply_theme, create


class NavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_keyboard_command_selection_with_filtered_results(self):
        palette = create(
            "command", items=["Open statement", "Settings", "Export statement"]
        )
        palette.search.setText("statement")
        activated = QSignalSpy(palette.activated)
        QTest.keyClick(palette.search, Qt.Key.Key_Down)
        QTest.keyClick(palette.search, Qt.Key.Key_Return)
        self.assertEqual(activated.at(0), ["Export statement"])
        transitions = []
        palette.results.currentItemChanged.connect(
            lambda current, previous: transitions.append(
                (
                    current is None or not current.isHidden(),
                    previous is None or not previous.isHidden(),
                )
            )
        )
        palette.search.setText("no command")
        QTest.keyClick(palette.search, Qt.Key.Key_Return)
        self.assertEqual(activated.count(), 1)
        self.assertEqual(palette.results.currentRow(), -1)
        palette.search.setText("export")
        palette.search.setText("settings")
        self.assertEqual(palette.results.currentRow(), 1)
        self.assertEqual(transitions, [(True, True)] * 3)

    def test_inline_menu_bars_appear_in_visible_layouts(self):
        for slug in ("menubar", "navigation-menu"):
            with self.subTest(slug=slug):
                host = QFrame()
                layout = QVBoxLayout(host)
                host.resize(440, 260)
                host.show()
                self.addCleanup(host.close)
                bar = create(slug, menus=[["File", ["Open"]]], parent=host)
                layout.addWidget(bar)
                self.app.processEvents()
                self.assertTrue(bar.isVisible())
                self.assertFalse(bar.grab().isNull())
                self.assertEqual(bar.height(), bar.sizeHint().height())
                spy = QSignalSpy(bar.triggered)
                bar.actions()[0].menu().actions()[0].trigger()
                self.assertEqual(spy.count(), 1)

    def test_dark_scroll_surfaces_in_themed_subtree(self):
        host = QFrame()
        host.resize(400, 360)
        layout = QVBoxLayout(host)
        transcript = create("message-scroller", items=["Test"])
        area = create("scroll-area", child="Test")
        layout.addWidget(transcript)
        layout.addWidget(area)
        apply_theme(host, "dark")
        host.show()
        self.app.processEvents()
        for widget in (area, transcript):
            with self.subTest(widget=type(widget).__name__):
                image = widget.viewport().grab().toImage()
                self.assertLess(image.pixelColor(4, image.height() - 4).lightness(), 90)
        host.close()

    def test_sheet_tracks_owner_and_cleans_up_backdrop(self):
        owner = QFrame()
        owner.resize(640, 380)
        owner.show()
        sheet = create("sheet", parent=owner, title="Details")
        sheet.open()
        self.app.processEvents()
        shade = sheet.shade
        self.assertTrue(shade.isVisible())
        owner.resize(680, 410)
        self.app.processEvents()
        self.assertEqual(sheet.height(), owner.height())
        QTest.keyClick(sheet, Qt.Key.Key_Escape)
        self.assertFalse(sheet.isVisible())
        self.assertIsNone(sheet.shade)
        owner.close()
