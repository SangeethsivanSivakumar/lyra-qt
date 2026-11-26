import ast
import unittest

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QLabel

from shadcn_qt import components
from shadcn_qt.gallery import Gallery
from shadcn_qt.showcase import VARIANTS


class GalleryExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.gallery = Gallery()
        self.gallery.show()
        self.addCleanup(self.gallery.close)

    def test_named_gallery_entry_switches_collection(self):
        for group, slug in (
            ("Blocks", "login-01"),
            ("Charts", "chart-area-default"),
            ("Typeset", "typeset-docs"),
            ("Components", "button"),
        ):
            self.gallery.open_entry(slug)
            self.assertEqual(self.gallery.collection.currentText(), group)
            self.assertEqual(self.gallery.entry.slug, slug)

    def test_variant_and_copied_example_agree(self):
        g = self.gallery
        for slug, variants in VARIANTS.items():
            g._go(slug)
            for index, (_, options) in enumerate(variants):
                with self.subTest(slug=slug, index=index):
                    g.variant.setCurrentIndex(index)
                    call = ast.parse(g.usage.toPlainText()).body[0].value
                    self.assertEqual(ast.literal_eval(call.args[0]), slug)
                    values = {
                        arg.arg: ast.literal_eval(arg.value)
                        for arg in call.keywords
                        if arg.arg != "parent"
                    }
                    self.assertEqual(values, options)
        g.copy.click()
        self.assertEqual(self.app.clipboard().text(), g.usage.toPlainText())

    def test_overview_and_search_navigation(self):
        g = self.gallery
        self.assertIs(g.pages.currentWidget(), g.overview)
        g.overview.navigate.emit("data-table")
        self.assertEqual(g.entry.slug, "data-table")
        self.assertIn("data-table", [c.slug for c in components("Data Table")])
        g.search.setText("no-such-component")
        self.assertFalse(g.pages.isVisible())
        g.home.click()
        self.assertTrue(g.pages.isVisible())
        self.assertEqual(g.search.text(), "")
        self.assertEqual(g.listing.count(), len(g.entries))
        g.overview.save.click()
        self.assertEqual(g.overview.feedback.text(), "Saved")
        g.overview.shift.setCurrentIndex(1)
        self.assertEqual(g.overview.feedback.text(), "")

    def test_narrow_previews_are_reachable_and_wide_previews_centered(self):
        from PySide6.QtCore import QPoint

        g = self.gallery
        for width in (500, 1160):
            g.resize(width, 650)
            for slug in (
                "data-table",
                "code-block",
                "chart",
                "button",
                "input-otp",
                "spinner",
                "skeleton",
                "bubble",
            ):
                with self.subTest(width=width, slug=slug):
                    g._go(slug)
                    self.app.processEvents()
                    widget = g.demo
                    if slug == "bubble":
                        label = widget.findChild(QLabel)
                        self.assertGreaterEqual(
                            label.height(), label.heightForWidth(label.width())
                        )
                    viewport = g.scroll.viewport()
                    bar = g.scroll.horizontalScrollBar()
                    bar.setValue(bar.minimum())
                    self.assertGreaterEqual(widget.mapTo(viewport, QPoint()).x(), 0)
                    bar.setValue(bar.maximum())
                    right = widget.mapTo(viewport, widget.rect().topRight()).x()
                    self.assertLess(right, viewport.width())
                    if width == 1160:
                        center = widget.mapTo(g.stage, widget.rect().center()).x()
                        self.assertLessEqual(
                            abs(center - g.stage.rect().center().x()), 2
                        )

    def test_separator_keeps_factory_constraints_in_preview(self):
        g = self.gallery
        g._go("separator")
        g.variant.setCurrentText("Vertical")
        self.app.processEvents()
        self.assertEqual((g.demo.width(), g.demo.height()), (1, 76))
        g.variant.setCurrentText("Horizontal")
        self.app.processEvents()
        self.assertEqual(g.demo.height(), 1)
        self.assertGreater(g.demo.width(), 1)

    def test_discarded_previews_outlive_neither_gallery_nor_event_turn(self):
        from shiboken6 import isValid

        retired = []
        for gallery in (self.gallery, Gallery()):
            gallery.show()
            for slug in ("button", "chart", "input-otp", "button", "alert-dialog"):
                gallery._go(slug)
                retired.append(gallery.demo)
                self.app.processEvents()
            gallery._home()
            gallery.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertFalse(any(isValid(widget) for widget in retired))
