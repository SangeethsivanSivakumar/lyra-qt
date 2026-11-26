import unittest
from unittest.mock import patch

from PySide6.QtCore import QAbstractTableModel, QDate, QPoint, Qt
from PySide6.QtGui import QColor, QKeySequence, QTextCharFormat
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QLineEdit,
    QRadioButton,
    QTableView,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from shadcn_qt import apply_theme, create


class FormRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def host(self, *widgets):
        host = QWidget()
        self.addCleanup(host.close)
        layout = QVBoxLayout(host)
        for widget in widgets:
            layout.addWidget(widget)
        apply_theme(host)
        host.resize(420, host.sizeHint().height())
        host.show()
        self.app.processEvents()
        return host

    def test_otp_echo_modes_and_current_selection_anchor(self):
        otp = create("input-otp")
        self.host(otp)
        otp.clearFocus()
        otp.setText("123456")
        plain = otp.grab().toImage()
        otp.setEchoMode(QLineEdit.EchoMode.Password)
        masked = otp.grab().toImage()
        self.assertNotEqual(plain, masked)
        otp.setText("987654")
        self.assertEqual(masked, otp.grab().toImage())
        otp.setEchoMode(QLineEdit.EchoMode.PasswordEchoOnEdit)
        self.assertEqual(masked, otp.grab().toImage())
        otp.setEchoMode(QLineEdit.EchoMode.NoEcho)
        otp.selectAll()
        hidden = otp.grab().toImage()
        otp.clear()
        self.assertEqual(hidden, otp.grab().toImage())
        self.assertNotEqual(hidden, masked)
        otp.setEchoMode(QLineEdit.EchoMode.Normal)
        otp.setText("123456")
        QTest.keySequence(otp, QKeySequence(QKeySequence.StandardKey.MoveToStartOfLine))
        QTest.keySequence(otp, QKeySequence(QKeySequence.StandardKey.MoveToEndOfLine))
        QTest.mouseClick(
            otp,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.ShiftModifier,
            QPoint(40, 16),
        )
        self.assertEqual(otp.selectedText(), "23456")
        otp.setSelection(5, -3)
        QTest.mouseClick(
            otp,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.ShiftModifier,
            QPoint(40, 16),
        )
        self.assertEqual(otp.selectedText(), "2345")

    def test_checkbox_and_radio_indicator_states(self):
        checkbox = create("checkbox")
        radio = QRadioButton()
        host = self.host(checkbox, radio)
        checkbox.setTristate()
        for mode in ("light", "dark"):
            apply_theme(host, mode)
            for widget, states in (
                (checkbox, list(Qt.CheckState)),
                (radio, (False, True)),
            ):
                images = []
                for enabled in (True, False):
                    for state in states:
                        widget.setEnabled(enabled)
                        if widget is checkbox:
                            checkbox.setCheckState(state)
                        else:
                            radio.setChecked(state)
                        widget.clearFocus()
                        pixmap = widget.grab()
                        scale = pixmap.devicePixelRatio()
                        indicator = pixmap.toImage().copy(
                            0, 0, round(20 * scale), pixmap.height()
                        )
                        self.assertNotIn(
                            indicator, images, (mode, widget, enabled, state)
                        )
                        images.append(indicator)

    def test_adjacent_date_format_and_cell_targets(self):
        picker = create("date-picker", value="2026-11-15")
        standalone = create("calendar")
        host = self.host(standalone, picker)
        QTest.mouseClick(
            picker,
            Qt.MouseButton.LeftButton,
            pos=QPoint(picker.width() - 7, picker.height() // 2),
        )
        self.app.processEvents()
        self.assertTrue(picker.calendarWidget().isVisible())
        for calendar in (standalone, picker.calendarWidget()):
            calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
            calendar.setCurrentPage(2026, 11)
            view = calendar.findChild(QTableView, "qt_calendar_calendarview")
            for mode in ("dark", "light"):
                apply_theme(host, mode)
                self.app.processEvents()
                self.assertTrue(calendar.rect().contains(view.geometry()))
                for col in range(view.model().columnCount()):
                    self.assertEqual(view.columnWidth(col), 28)
                for row in range(view.model().rowCount()):
                    self.assertEqual(view.rowHeight(row), 28)
                    self.assertEqual(view.rowViewportPosition(row), row * 28)
                self.assertEqual(view.viewport().height(), 28 * view.model().rowCount())
            before = view.viewport().grab().toImage()
            fmt = QTextCharFormat()
            fmt.setBackground(QColor("#fe13dd"))
            fmt.setForeground(QColor("#14fc10"))
            calendar.setDateTextFormat(QDate(2026, 10, 29), fmt)
            after = view.viewport().grab().toImage()
            self.assertNotEqual(before, after)
            cell = view.visualRect(view.model().index(1, 3))  # October 29, Thursday
            scale = after.devicePixelRatio()
            pixels = [
                after.pixelColor(x, y)
                for y in range(
                    round(cell.top() * scale), round((cell.bottom() + 1) * scale)
                )
                for x in range(
                    round(cell.left() * scale), round((cell.right() + 1) * scale)
                )
            ]
            self.assertIn(QColor("#fe13dd"), pixels)
            self.assertTrue(any(p.green() > 180 and p.red() < 80 for p in pixels))
        QTest.keyClick(picker.calendarWidget(), Qt.Key.Key_Escape)

    def test_questionnaire_full_row_hit_targets(self):
        form = create(
            "questionnaire",
            questions=[
                {"id": "one", "title": "One", "type": "single", "options": ["A", "B"]},
                {
                    "id": "many",
                    "title": "Many",
                    "type": "multiple",
                    "options": ["C", "D"],
                },
            ],
        )
        self.host(form)
        for radio in form.findChildren(QRadioButton):
            QTest.mouseClick(
                radio,
                Qt.MouseButton.LeftButton,
                pos=QPoint(radio.width() - 4, radio.height() // 2),
            )
            self.assertEqual(form.answers()["one"], radio.text())
        form.next.click()
        for check in form.findChildren(QCheckBox):
            QTest.mouseClick(
                check,
                Qt.MouseButton.LeftButton,
                pos=QPoint(check.width() - 4, check.height() // 2),
            )
        self.assertEqual(form.answers(), {"one": "B", "many": ["C", "D"]})

    def test_table_construction_leaves_source_rows_unread(self):
        class Counted(QAbstractTableModel):
            reads = 0

            def rowCount(self, parent):
                return 0 if parent.isValid() else 10000

            def columnCount(self, parent):
                return 12

            def data(self, index, role):
                self.reads += 1
                return index.row() if role == Qt.ItemDataRole.DisplayRole else None

        model = Counted()
        frame = create("data-table", model=model)
        self.addCleanup(frame.close)
        self.assertEqual(model.reads, 0)
        self.assertTrue(frame.view.isSortingEnabled())
        self.assertEqual(frame.proxy.rowCount(), 10000)

    def test_chart_hover_reads_live_axis_and_checks_bounds(self):
        names = ["A"]
        chart = create("chart", categories=names, series={"Total": [15]})
        self.addCleanup(chart.close)
        bars = chart.chart().series()[0]
        values = bars.barSets()[0]
        axis = chart.chart().axes(Qt.Orientation.Horizontal)[0]
        names.clear()
        axis.replace("A", "Updated")
        with (
            patch.object(QToolTip, "showText") as shown,
            patch.object(QToolTip, "hideText") as hidden,
        ):
            bars.hovered.emit(True, 0, values)
            self.assertEqual(shown.call_args.args[1], "Updated · Total: 15")
            for index in (-1, 1):
                bars.hovered.emit(True, index, values)
            self.assertEqual(shown.call_count, 1)
            self.assertEqual(hidden.call_count, 2)

    def test_toggle_variants_and_track_height(self):
        default = create("toggle", text="Pin", checked=False)
        outline = create("toggle", text="Pin", checked=False, variant="outline")
        group = create("toggle-group", items=["A", "B"], variant="outline")
        track = create("progress", value=40)
        self.host(default, outline, group, track)
        default.clearFocus()
        outline.clearFocus()
        self.assertNotEqual(default.grab().toImage(), outline.grab().toImage())
        unchecked = default.grab().toImage()
        default.setChecked(True)
        self.assertNotEqual(unchecked, default.grab().toImage())
        self.assertEqual(
            [button.property("variant") for button in group.group.buttons()],
            ["outline", "outline"],
        )
        self.assertEqual(track.height(), 4)
