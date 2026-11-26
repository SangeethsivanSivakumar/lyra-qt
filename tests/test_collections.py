import unittest

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from shadcn_qt import apply_theme, components, create
from shadcn_qt.gallery import Gallery


class CollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_inventory_and_normal_gallery_entry_points(self):
        self.assertEqual(len(components()), 66)
        gallery = Gallery()
        gallery.show()
        self.addCleanup(gallery.close)
        for group in ("Blocks", "Charts", "Typeset"):
            entries = components(collection=group)
            self.assertEqual(
                len(entries), {"Blocks": 27, "Charts": 68, "Typeset": 5}[group]
            )
            gallery.collection.setCurrentText(group)
            self.assertEqual(gallery.listing.count(), len(entries))
            for index in range(len(entries)):
                gallery.listing.setCurrentRow(index)
                self.app.processEvents()
                entry = gallery.entry
                with self.subTest(slug=entry.slug):
                    self.assertTrue(gallery.demo.isVisible())
                    self.assertFalse(gallery.demo.grab().isNull())
                    self.assertIn(repr(entry.slug), gallery.usage.toPlainText())
                    self.assertTrue(
                        entry.source_url.startswith("https://ui.shadcn.com/")
                    )
                QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            gallery.search.setText(entries[-1].slug)
            self.assertEqual(gallery.entry.slug, entries[-1].slug)
            gallery.search.clear()
        self.assertEqual(len(components(collection="Components")), len(components()))

    def test_auth_form_signals_and_password_fields(self):
        form = create("login-01")
        self.assertEqual(
            form.fields["password"].echoMode(), QLineEdit.EchoMode.Password
        )
        spy = QSignalSpy(form.submitted)
        form.submit.click()
        self.assertEqual(spy.count(), 0)
        form.fields["email"].setText("reader@example.org")
        form.fields["password"].setText("example-password")
        form.submit.click()
        self.assertEqual(spy.count(), 1)
        signup = create("signup-05")
        self.assertEqual(set(signup.fields), {"email"})

    def test_sidebar_disclosure_and_selected_destination(self):
        block = create("sidebar-07")
        block.show()
        self.addCleanup(block.close)
        self.app.processEvents()
        original = block.rail.width()
        block.trigger.click()
        self.app.processEvents()
        self.assertLess(block.rail.width(), original)
        block.trigger.click()
        self.app.processEvents()
        self.assertEqual(block.rail.width(), original)

    def test_custom_chart_data_and_interactive_series(self):
        rows = [
            {"month": "May", "desktop": 8, "mobile": 3},
            {"month": "June", "desktop": 6, "mobile": 4},
        ]
        card = create("chart-bar-multiple", data=rows)
        self.assertEqual(card.data, rows)
        interactive = create("chart-pie-interactive")
        picker = interactive.findChild(QComboBox)
        self.assertIsNotNone(picker)
        interactive.show()
        self.addCleanup(interactive.close)
        self.app.processEvents()
        before = interactive.grab().toImage()
        picker.setCurrentIndex(1)
        self.app.processEvents()
        self.assertNotEqual(before, interactive.grab().toImage())
        with self.assertRaises(ValueError):
            create("chart-bar-multiple", data=[{"month": "May", "desktop": "bad"}])

    def test_typeset_rhythm_preserves_document_structure(self):
        content = "# Dispatch\n\nA paragraph with **bold** text.\n\n- First\n- Second"
        doc = create("typeset-docs", markdown=content, size=17, leading=1.8, flow=1.4)
        self.assertIn("Dispatch", doc.toPlainText())
        self.assertGreater(doc.document().blockCount(), 2)
        self.assertEqual(doc.document().begin().blockFormat().headingLevel(), 1)
        self.assertGreater(doc.document().begin().next().blockFormat().topMargin(), 0)
        apply_theme(doc, "dark")
        self.assertIn("Second", doc.toPlainText())

    def test_typeset_settings_update_preview_and_recipe(self):
        gallery = Gallery()
        self.addCleanup(gallery.close)
        gallery.collection.setCurrentText("Typeset")
        gallery.type_settings.click()
        dialog = gallery.findChild(QDialog)
        dialog.rhythm["size"].setCurrentText("18")
        dialog.accept()
        self.assertEqual(gallery.demo.size_px, 18)
        self.assertIn("size=18", gallery.usage.toPlainText())

    def test_auth_preview_and_mail_search(self):
        gallery = Gallery()
        self.addCleanup(gallery.close)
        gallery.show()
        gallery.collection.setCurrentText("Blocks")
        gallery._go("login-04")
        self.app.processEvents()
        self.assertGreater(gallery.demo.fields["email"].width(), 200)
        gallery.demo.providerRequested.emit("Apple")
        self.assertIn("Apple", gallery.event.text())
        gallery.demo.navigationRequested.emit("signup-04")
        self.assertEqual(gallery.entry.slug, "signup-04")
        custom = QWidget()
        inbox = create("sidebar-09", content=custom)
        self.assertTrue(inbox.isAncestorOf(custom))
        message = inbox.mail_list.item(1)
        inbox.rail.search.setText(message.data(Qt.ItemDataRole.UserRole)["subject"])
        self.assertIs(inbox.mail_list.currentItem(), message)

    def test_chart_reference_geometry_and_ranges(self):
        area = create("chart-area-interactive")
        self.assertEqual(area.shown[0], area.data[0])
        area.picker.setCurrentIndex(2)
        self.assertEqual(len(area.shown), 8)
        smooth = create("chart-area-default")
        self.assertGreater(
            smooth.plot.chart().series()[0].upperSeries().count(), len(smooth.data)
        )
        bars = create("chart-bar-horizontal")
        bars.show()
        self.addCleanup(bars.close)
        self.app.processEvents()
        self.assertLess(bars.plot._point(0).y(), bars.plot._point(1).y())

    def test_dashboard_sections_and_reorder_with_filter(self):
        items = [
            {"header": title}
            for title in ("Blue One", "Other", "Blue Two", "Blue Three")
        ]
        board = create("dashboard-01", rows=items)
        self.assertEqual(board.traffic.accessibleName(), "Total Visitors")
        self.assertEqual(board.sections.count(), 4)
        records = board.records
        records.search.setText("Blue")
        records.move_rows([2], 0)
        self.assertEqual(
            [row["header"] for row in records.rows],
            ["Blue Three", "Other", "Blue One", "Blue Two"],
        )
        self.assertEqual(records.table.item(0, 0).text(), "Blue Three")

    def test_recipes_from_database_can_be_embedded(self):
        owner = QWidget()
        layout = QVBoxLayout(owner)
        for group in ("Blocks", "Charts", "Typeset"):
            entry = components(collection=group)[0]
            bindings = {"create": create, "layout": layout, "window": owner}
            exec(entry.snippet(), bindings)  # noqa: S102 (exercise the bundled public recipe)
            self.assertIs(bindings["widget"].parentWidget(), owner)
