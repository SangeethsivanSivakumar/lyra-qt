import unittest

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLineEdit,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from shadcn_qt import apply_theme, create
from shadcn_qt.theme import colors


def sample(image, point):
    ratio = image.devicePixelRatio()
    return image.pixelColor(round(point.x() * ratio), round(point.y() * ratio)).name()


class ThemeRepairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.host = QWidget()
        self.host.resize(420, 390)
        self.layout = QVBoxLayout(self.host)
        self.addCleanup(self.host.close)

    def test_theme_switch_repaints_plain_window(self):
        self.host.show()
        for mode in ("light", "dark", "light"):
            apply_theme(self.host, mode)
            self.app.processEvents()
            color = sample(self.host.grab().toImage(), QPoint(1, 1))
            self.assertEqual(color, colors(mode)["background"])

    def test_open_dark_choice_popup_edges(self):
        for slug in ("select", "combobox", "native-select"):
            with self.subTest(slug=slug):
                box = create(slug, items=["First", "Second", "Third"])
                self.layout.addWidget(box)
                apply_theme(self.host, "dark")
                self.host.show()
                self.host.activateWindow()
                self.app.processEvents()
                box.showPopup()
                self.app.processEvents()
                popup = box.view().window()
                self.assertTrue(popup.isVisible())
                image = popup.grab().toImage()
                for y in (2, popup.height() - 3):
                    self.assertEqual(
                        sample(image, QPoint(popup.width() // 2, y)),
                        colors("dark")["popover"],
                    )
                box.hidePopup()
                box.hide()

    def test_focus_ring_on_keyboard_focused_views(self):
        other = QLineEdit()
        self.layout.addWidget(other)
        self.host.show()
        self.host.activateWindow()
        QTest.qWaitForWindowActive(self.host)
        for mode in ("light", "dark"):
            apply_theme(self.host, mode)
            for slug in ("table", "data-table", "calendar"):
                with self.subTest(mode=mode, slug=slug):
                    control = create(slug)
                    self.layout.addWidget(control)
                    view = (
                        control
                        if isinstance(control, QTableView)
                        else control.findChild(QTableView)
                    )
                    other.setFocus()
                    self.app.processEvents()
                    probe = QPoint(0, view.height() // 2)
                    unfocused = sample(view.grab().toImage(), probe)
                    view.setFocus(Qt.FocusReason.TabFocusReason)
                    self.app.processEvents()
                    self.assertTrue(view.hasFocus())
                    self.assertEqual(
                        sample(view.grab().toImage(), probe), colors(mode)["ring"]
                    )
                    self.assertNotEqual(unfocused, colors(mode)["ring"])
                    control.hide()

    def test_dark_fields_composite_on_page_and_card(self):
        for slug in (
            "input",
            "input-group",
            "input-otp",
            "combobox",
            "select",
            "native-select",
            "textarea",
            "date-picker",
        ):
            with self.subTest(slug=slug):
                for surface, token in (
                    ("gallery-page", "background"),
                    ("display-card", "card"),
                ):
                    frame = QFrame()
                    frame.setProperty("surface", surface)
                    self.layout.addWidget(frame)
                    field = create(slug)
                    QVBoxLayout(frame).addWidget(field)
                    apply_theme(self.host, "dark")
                    self.host.show()
                    self.app.processEvents()
                    image = self.host.grab().toImage()
                    point = field.mapTo(self.host, QPoint(8, 6))
                    backdrop = QColor(colors("dark")[token])
                    fill = colors("dark")["field-fill"]
                    red, green, blue, alpha = map(int, fill[5:-1].split(","))
                    expected = QColor(
                        *(
                            round((v * alpha + b * (255 - alpha)) / 255)
                            for v, b in zip((red, green, blue), backdrop.getRgb()[:3])
                        )
                    )
                    actual = QColor(sample(image, point))
                    for a, b in zip(actual.getRgb()[:3], expected.getRgb()[:3]):
                        self.assertLessEqual(
                            abs(a - b),
                            1,
                            (slug, surface, actual.name(), expected.name()),
                        )
                    self.layout.removeWidget(frame)
                    frame.hide()
                    frame.setParent(None)
