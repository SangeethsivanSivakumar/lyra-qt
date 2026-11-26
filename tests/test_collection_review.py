import unittest

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor, QTextDocument
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QVBoxLayout

from shadcn_qt import apply_theme, create
from shadcn_qt.common import FACTORIES, component
from shadcn_qt.theme import colors


class ReviewedExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_auth_return_cannot_activate_the_host_default(self):
        host = QDialog()
        layout = QVBoxLayout(host)
        form = create("login-03")
        layout.addWidget(form)
        default = QPushButton("Host action")
        layout.addWidget(default)
        default.setDefault(True)
        actions = QSignalSpy(default.clicked)
        submissions = QSignalSpy(form.submitted)
        form.fields["email"].setText("test@example.com")
        form.fields["password"].setText("secret")
        host.show()
        QTest.keyClick(form.fields["password"], Qt.Key_Return)
        host.close()
        self.assertEqual(submissions.count(), 1)
        self.assertEqual(actions.count(), 0)

    def test_chart_points_axis_limits_and_singletons(self):
        chart = create("chart-line-default")
        axis = chart.plot.chart().axes(Qt.Orientation.Vertical)[0]
        self.assertGreater(axis.max(), max(r["desktop"] for r in chart.data))
        single = create("chart-line-default", data=[{"month": "May", "desktop": 35}])
        self.assertTrue(single.plot.chart().series()[0].pointsVisible())
        with self.assertRaises(ValueError):
            create(
                "chart-area-stacked-expand",
                data=[{"month": "A", "other": 1, "mobile": 4, "desktop": -3}],
            )

    def test_chart_tooltip_matches_bar_colour_and_footer_uses_fixture_only(self):
        chart = create("chart-bar-active")
        chart.plot.index = 2
        chart.plot._show_tip()
        self.assertIn(chart.color("firefox", 2).name(), chart.plot.tip.text())

        def has_trend(widget):
            return any("5.2%" in label.text() for label in widget.findChildren(QLabel))

        self.assertTrue(has_trend(chart))
        self.assertFalse(has_trend(create("chart-bar-active", data=chart.data)))

    def test_code_block_background_and_article_figure(self):
        doc = create("typeset-chat")
        apply_theme(doc, "dark")
        block = doc.document().find("NEXT_TURBOPACK_TRACING").block()
        self.assertEqual(
            block.blockFormat().background().color().name(), colors("dark")["muted"]
        )
        article = create("typeset-article")
        heading = article.document().find("What the metal knows").block()
        self.assertNotIn("\ufffc", heading.text())
        self.assertIn("\ufffc", heading.next().text())

    def test_typeset_preserves_authored_colours_and_native_edits(self):
        ink = colors("light")["muted-foreground"]
        widget = create(
            "typeset-docs", html=f'<p style="color:{ink}">Author colour</p>'
        )
        apply_theme(widget, "light")
        cursor = widget.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(" edited")
        apply_theme(widget, "dark")
        fragment = widget.document().begin().begin().fragment()
        self.assertEqual(fragment.charFormat().foreground().color().name(), ink)
        self.assertEqual(widget.toPlainText(), "Author colour edited")

    def test_replacing_document_keeps_host_content_across_theme_changes(self):
        reader = create("typeset-notes")
        document = QTextDocument(reader)
        document.setPlainText("Supplied by host")
        reader.setDocument(document)
        apply_theme(reader, "dark")
        self.assertIs(reader.document(), document)
        self.assertEqual(document.toPlainText(), "Supplied by host")

    def test_resizing_sidebars_preserves_selected_destination(self):
        block = create("sidebar-09")
        block.resize(820, 500)
        block.show()
        self.addCleanup(block.close)
        block.rail.tree.setCurrentItem(block.rail.tree.topLevelItem(1))
        block.trigger.click()
        self.assertEqual(block.rail.mini.currentRow(), 1)
        block.rail.mini.setCurrentRow(2)
        block.trigger.click()
        self.assertEqual(block.rail.tree.currentItem().text(0), "Sent")
        for slug in ("sidebar-09", "sidebar-10", "sidebar-15"):
            with self.subTest(slug=slug):
                w = create(slug)
                w.resize(375, 510)
                w.show()
                self.app.processEvents()
                self.assertLessEqual(w.width(), 375)
                w.close()

    def test_component_cannot_shadow_registered_example(self):
        try:
            with self.assertRaises(ValueError):

                @component("Display")
                def chart_area_default():
                    return QLabel()
        finally:
            FACTORIES.pop("chart-area-default", None)
