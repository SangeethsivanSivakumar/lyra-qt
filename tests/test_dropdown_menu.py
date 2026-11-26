import unittest

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication

from shadcn_qt.gallery import Gallery


class DropdownMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.gallery = Gallery()
        self.gallery.show()
        self.addCleanup(self.gallery.close)

    def test_preview_label_and_chevron_are_centered_and_separated(self):
        self.gallery._go("dropdown-menu")
        button = self.gallery.demo
        for theme in ("Light", "Dark"):
            self.gallery.mode.setCurrentText(theme)
            for direction in (
                Qt.LayoutDirection.LeftToRight,
                Qt.LayoutDirection.RightToLeft,
            ):
                self.gallery.setLayoutDirection(direction)
                for title in ("Actions", "Statement actions"):
                    with self.subTest(direction=direction, theme=theme, title=title):
                        button.setText(title)
                        self.app.processEvents()
                        self.assert_trigger_content_fits(button)

    def assert_trigger_content_fits(self, button):
        image = (
            button.grab()
            .toImage()
            .scaled(
                button.size(),
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        if button.isRightToLeft():
            image = image.flipped(Qt.Orientation.Horizontal)
        background = image.pixelColor(3, 3).lightness()
        # Ignore the button border. In reading order the chevron is the last
        # contiguous group of occupied columns, separated from the label.
        pixels = [
            (x, y)
            for x in range(2, image.width() - 1)
            for y in range(2, image.height() - 1)
            if abs(image.pixelColor(x, y).lightness() - background) > 35
        ]
        columns = {x for x, _ in pixels}
        self.assertTrue(columns)
        split = max(x for x in columns if x - 1 not in columns)
        label = [(x, y) for x, y in pixels if x < split]
        arrow = [(x, y) for x, y in pixels if x >= split]
        self.assertTrue(label)
        self.assertGreaterEqual(split - max(x for x, _ in label) - 1, 4)
        self.assertGreaterEqual(image.width() - max(columns) - 1, 4)
        self.assertGreaterEqual(min(columns), 4)
        self.assertGreaterEqual(len({x for x, _ in arrow}), 5)
        for region in (label, arrow):
            ys = [y for _, y in region]
            center = (min(ys) + max(ys)) / 2
            self.assertAlmostEqual(center, (image.height() - 1) / 2, delta=2)

    def test_open_and_choose_action_with_mouse_and_keyboard(self):
        self.gallery._go("dropdown-menu")
        button = self.gallery.demo
        menu = button.menu()
        target = menu.actions()[1]
        for theme in ("Light", "Dark"):
            self.gallery.mode.setCurrentText(theme)
            button.setFocus()
            self.app.processEvents()
            for method in ("mouse", "keyboard"):
                with self.subTest(theme=theme, method=method):
                    opened = QSignalSpy(menu.aboutToShow)
                    triggered = QSignalSpy(menu.triggered)

                    def choose(method=method):
                        if not menu.isVisible():
                            return
                        if method == "mouse":
                            QTest.mouseClick(
                                menu,
                                Qt.MouseButton.LeftButton,
                                pos=menu.actionGeometry(target).center(),
                            )
                        else:
                            QTest.keyClick(menu, Qt.Key.Key_Down)
                            if menu.activeAction() is not target:
                                QTest.keyClick(menu, Qt.Key.Key_Down)
                            QTest.keyClick(menu, Qt.Key.Key_Return)

                    # InstantPopup enters a nested event loop on mouse press.
                    watchdog = QTimer(singleShot=True, interval=2000)
                    watchdog.timeout.connect(menu.hide)
                    watchdog.start()
                    QTimer.singleShot(0, menu, choose)
                    if method == "mouse":
                        QTest.mouseClick(button, Qt.MouseButton.LeftButton)
                    else:
                        QTest.keyClick(button, Qt.Key.Key_Space)
                    self.app.processEvents()
                    watchdog.stop()
                    self.assertEqual(opened.count(), 1)
                    self.assertEqual(triggered.count(), 1)
                    self.assertIs(triggered.at(0)[0], target)
                    self.assertFalse(menu.isVisible())
