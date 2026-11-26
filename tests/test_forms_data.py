import unittest

from PySide6.QtCore import QDate, QPoint, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from shadcn_qt import apply_theme, create


class FormAndDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_otp_slots_keep_selection_and_native_editing(self):
        editor = create("input-otp", length=6)
        editor.show()
        editor.setFocus()
        QTest.keyClicks(editor, "128a45")
        editor.setSelection(2, 2)
        self.app.processEvents()
        editor.grab()
        QTest.keyClicks(editor, "3")
        self.assertEqual(editor.text(), "1235")
        QTest.mouseClick(editor, Qt.MouseButton.LeftButton, pos=QPoint(8, 16))
        self.assertEqual(editor.cursorPosition(), 0)
        QTest.keySequence(
            editor, QKeySequence(QKeySequence.StandardKey.MoveToEndOfLine)
        )
        QTest.keyClicks(editor, "67")
        self.assertEqual(editor.text(), "123567")
        self.assertTrue(editor.hasAcceptableInput())
        editor.close()

    def test_group_addons_and_buttons_stay_together(self):
        host = QWidget()
        layout = QVBoxLayout(host)
        group = create("input-group", prefix="₹", suffix="INR")
        other = create("input")
        buttons = create("button-group", items=["Save", "Cancel"])
        for widget in (group, other, buttons):
            layout.addWidget(widget)
        apply_theme(host, "dark")
        host.show()
        group.editor.setFocus()
        self.app.processEvents()
        self.assertTrue(group.property("editing"))
        other.setFocus()
        self.app.processEvents()
        self.assertFalse(group.property("editing"))
        left, right = [buttons.layout().itemAt(i).widget().geometry() for i in range(2)]
        self.assertEqual(left.right() + 1, right.left())
        host.close()

    def test_flat_table_headers_fit_preview(self):
        widget = create(
            "table",
            headers=["Register", "Owner", "Entries"],
            rows=[["Payroll", "Accounts", 24]],
        )
        widget.resize(550, 180)
        widget.show()
        self.app.processEvents()
        self.assertFalse(widget.showGrid())
        self.assertEqual(widget.horizontalScrollBar().maximum(), 0)
        self.assertTrue(widget.verticalHeader().isHidden())
        widget.close()

    def test_chart_scale_and_calendar_stay_legible_in_dark_mode(self):
        parent = QWidget()
        layout = QVBoxLayout(parent)
        chart = create("chart", categories=["A", "B"], series={"Orders": [98, 50]})
        chart.setFixedSize(445, 170)
        calendar = create("calendar")
        calendar.setSelectedDate(QDate(2026, 11, 26))
        layout.addWidget(chart)
        layout.addWidget(calendar)
        parent.show()
        for mode in ("light", "dark"):
            apply_theme(parent, mode)
            self.app.processEvents()
            labels = chart.chart().axes(Qt.Orientation.Vertical)[0]
            self.assertFalse(labels.labelsTruncated())
            fmt = calendar.headerTextFormat()
            self.assertGreater(
                abs(
                    fmt.background().color().lightness()
                    - fmt.foreground().color().lightness()
                ),
                60,
            )
            self.assertEqual(calendar.selectedDate(), QDate(2026, 11, 26))
        parent.close()
