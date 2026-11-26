import unittest

from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from shadcn_qt import apply_theme, create


class DisplayWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_code_copy_preserves_original_and_uses_fixed_pitch(self):
        source = 'if approved:\n    status = "ready"\n'
        frame = create("code-block", code=source, language="Python")
        apply_theme(frame)
        frame.show()
        self.app.processEvents()
        metrics = QFontMetrics(frame.editor.font())
        self.assertEqual(
            metrics.horizontalAdvance("WWWWW"), metrics.horizontalAdvance("iiiii")
        )
        frame.copy_button.click()
        self.assertEqual(self.app.clipboard().text(), source)
        self.assertEqual(frame.copy_button.icon_name, "check")
        frame.close()

    def test_display_widgets_keep_intrinsic_dimensions(self):
        window = QWidget()
        layout = QVBoxLayout(window)
        badges = ("default", "secondary", "outline", "destructive")
        for variant in badges:
            layout.addWidget(create("badge", text="Ready", variant=variant))
        face = create("avatar", name="Alex Kim", size=40)
        layout.addWidget(face)
        title = create(
            "alert", title="Needs approval", body="Please review the pending order."
        )
        layout.addWidget(title)
        layout.addStretch()
        apply_theme(window)
        window.resize(600, 500)
        window.show()
        self.app.processEvents()
        for i in range(len(badges)):
            widget = layout.itemAt(i).widget()
            self.assertLess(widget.width(), window.width() // 2)
            self.assertEqual(widget.height(), 20)
        self.assertEqual((face.width(), face.height(), face.text()), (40, 40, "AK"))
        for element in title.findChildren(QLabel):
            self.assertTrue(element.isVisibleTo(window))
            self.assertGreater(element.height(), 0)
        window.close()

    def test_indicator_timer_follows_visibility(self):
        widget = create("spinner")
        self.assertFalse(widget.timer.isActive())
        widget.show()
        self.app.processEvents()
        self.assertTrue(widget.timer.isActive())
        widget.hide()
        self.assertFalse(widget.timer.isActive())

    def test_widget_descriptions_keep_identity_and_content(self):
        for slug, key in (("item", "description"), ("attachment", "detail")):
            with self.subTest(slug=slug):
                description = QLabel("Editable by the host")
                widget = create(slug, **{key: description})
                self.assertTrue(widget.isAncestorOf(description))
                description.setText("Updated")
                self.assertEqual(widget.findChildren(QLabel).count(description), 1)
                self.assertEqual(description.text(), "Updated")

    def test_destructive_badge_matches_button_fill(self):
        from PySide6.QtCore import QPoint

        window = QWidget()
        layout = QVBoxLayout(window)
        badge = create("badge", text="Overdue", variant="destructive")
        button = create("button", text="Remove", variant="destructive")
        layout.addWidget(badge)
        layout.addWidget(button)
        window.show()
        for mode in ("light", "dark"):
            apply_theme(window, mode)
            self.app.processEvents()
            image = window.grab().toImage()
            pixels = [
                image.pixelColor(
                    w.mapTo(window, QPoint(3, 3)) * image.devicePixelRatio()
                )
                for w in (badge, button)
            ]
            self.assertEqual(*pixels)
            self.assertNotEqual(pixels[0], window.palette().window().color())
        window.close()
