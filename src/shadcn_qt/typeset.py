"""Native rich-text adaptation of shadcn Typeset's five public reading contexts."""

import json
from math import isfinite

from PySide6.QtCore import QEvent, QUrl
from PySide6.QtGui import (
    QColor,
    QFont,
    QTextBlockFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFontComboBox,
    QFormLayout,
    QTextBrowser,
)

from .common import monospace_family
from .inputs import _ink, _tokens
from .theme import ASSETS

DOCUMENTS = json.loads((ASSETS / "typeset.json").read_text(encoding="utf-8"))
MEASURES = {60: 28, 70: 33, 80: 37, 90: 42}
CODE_SPAN = QTextFormat.Property.UserProperty + 1
QUOTE_INK = QTextFormat.Property.UserProperty + 2
LINK_INK = QTextFormat.Property.UserProperty + 3
HEADER_FILL = QTextFormat.Property.UserProperty + 4
CODE_BLOCK = QTextFormat.Property.UserProperty + 5
HEADING_SCALE = (1.75, 1.25, 1.125, 1.0, 0.875, 0.8125)


class Typeset(QTextBrowser):
    """A selectable rich document. Supply Markdown or HTML and optional rhythm and font settings."""

    def __init__(
        self,
        context,
        *,
        markdown=None,
        html=None,
        size=15,
        leading=1.75,
        flow=1.25,
        measure=80,
        body_font="Inter",
        heading_font=None,
        mono_font=None,
    ):
        super().__init__()
        if markdown is not None and html is not None:
            raise ValueError("Choose one document format")
        if measure not in MEASURES or not all(
            isfinite(v) and v > 0 for v in (size, flow, leading)
        ):
            raise ValueError("Invalid Typeset rhythm or reading measure")
        self.setProperty("surface", "typeset")
        self.setOpenLinks(False)
        self.setAccessibleName(DOCUMENTS[context]["title"])
        self.size_px, self.leading, self.flow, self.measure = (
            size,
            leading,
            flow,
            measure,
        )
        self.body_font = body_font
        self.heading_font = heading_font or body_font
        self.mono_font = mono_font or monospace_family()
        self._markdown = markdown
        self._html = DOCUMENTS[context]["html"] if html is None else html
        self._images = []
        self._render()

    def setDocument(self, document):
        self._images = []
        super().setDocument(document)

    def setMarkdown(self, markdown):
        self._markdown = markdown
        self._render()

    def setHtml(self, html):
        self._markdown = None
        self._html = html
        self._render()

    @staticmethod
    def _stylesheet(link, header):
        return f"""
            pre, code {{ font-family: monospace; }}
            blockquote {{ margin-left: 16px; }}
            th, td {{ padding: 6px; }} th {{ background-color: {header}; }}
            a {{ color: {link}; }}
        """

    def _load(self, doc):
        self._images = []
        if self._markdown is not None:
            super().setMarkdown(self._markdown)
            return None
        # Importer's colours identify CSS-owned anchors and header cells. Choose an ink
        # absent from the source formats so an explicitly authored colour remains intact.
        probe = QTextDocument()
        probe.setHtml(self._html)
        used = {
            brush.color().rgb()
            for fmt in probe.allFormats()
            for brush in (fmt.background(), fmt.foreground())
        }
        marker = QColor.fromRgb(1)
        while marker.rgb() in used:
            marker = QColor.fromRgb(marker.rgb() + 1)
        doc.setDefaultStyleSheet(self._stylesheet(marker.name(), marker.name()))
        super().setHtml(self._html)
        return marker

    def _render(self, load=True):
        doc = self.document()
        pos = self.verticalScrollBar().value()
        theme = _tokens(self)
        link_colour = (
            theme["foreground"]
            if _ink(theme["background"]).lightness() < 128
            else theme["primary"]
        )
        font = QFont(self.body_font)
        font.setPixelSize(round(self.size_px))
        doc.setDefaultFont(font)
        if load:
            doc.setBaseUrl(QUrl.fromLocalFile(str(ASSETS) + "/"))
        marker = self._load(doc) if load else None
        doc.setDefaultStyleSheet(self._stylesheet(link_colour, theme["muted"]))
        block = doc.begin()
        while block.isValid():
            cursor = QTextCursor(block)
            fmt = block.blockFormat()
            heading = fmt.headingLevel()
            inside_code = (
                fmt.hasProperty(QTextFormat.Property.BlockCodeLanguage)
                or fmt.nonBreakableLines()
                or fmt.boolProperty(CODE_BLOCK)
            )
            leading = (
                (1.3, 1.4, 1.45, 1.5, 1.5, 1.5)[heading - 1]
                if heading
                else 1.0
                if inside_code or "\ufffc" in block.text()
                else self.leading
            )
            fmt.setLineHeight(
                leading * 100, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value
            )
            if block == doc.begin() or inside_code:
                gap = 0
            else:
                gap = self.size_px * self.flow * (0.25 if block.textList() else 1)
            if inside_code:
                fmt.setProperty(CODE_BLOCK, True)
                fmt.setNonBreakableLines(False)
                fmt.setBackground(_ink(theme["muted"]))
            fmt.setTopMargin(gap)
            fmt.setBottomMargin(0)
            cursor.setBlockFormat(fmt)
            table = cursor.currentTable()
            if table is not None:
                cell = table.cellAt(block.position())
                cell_format = cell.format()
                if cell_format.boolProperty(HEADER_FILL) or (
                    marker is not None and cell_format.background().color() == marker
                ):
                    cell_format.setProperty(HEADER_FILL, True)
                    cell_format.setBackground(_ink(theme["muted"]))
                    cell.setFormat(cell_format)
            fragments = []
            iterator = block.begin()
            while not iterator.atEnd():
                fragments.append(iterator.fragment())
                iterator += 1
            for frag in fragments:
                fmt = frag.charFormat()
                if fmt.isImageFormat():
                    image = fmt.toImageFormat()
                    if load:
                        width, height = image.width(), image.height()
                        if width <= 0:
                            resource = doc.resource(
                                QTextDocument.ResourceType.ImageResource,
                                QUrl(image.name()),
                            )
                            if (
                                hasattr(resource, "width")
                                and resource.width() > 0
                                and resource.height() > 0
                            ):
                                width = (
                                    resource.width()
                                    if not height
                                    else height * resource.width() / resource.height()
                                )
                                height = height or resource.height()
                        if width > 0:
                            cursor.setPosition(frag.position())
                            self._images.append(
                                (QTextCursor(cursor), image.name(), width, height)
                            )
                    continue
                inherited_header = (
                    marker is not None and fmt.background().color() == marker
                )
                if inherited_header:
                    # The HTML importer also copies th background into its text runs.
                    fmt.clearProperty(QTextFormat.Property.BackgroundBrush)
                link_ink = fmt.boolProperty(LINK_INK) or (
                    load
                    and fmt.isAnchor()
                    and (
                        self._markdown is not None or fmt.foreground().color() == marker
                    )
                )
                if link_ink:
                    fmt.setProperty(LINK_INK, True)
                    fmt.setForeground(_ink(link_colour))
                families = fmt.fontFamilies() or []
                if (
                    inside_code
                    or fmt.fontFixedPitch()
                    or "monospace" in families
                    or fmt.boolProperty(CODE_SPAN)
                ):
                    fmt.setProperty(CODE_SPAN, True)
                    fmt.setFontFamilies([self.mono_font])
                    fmt.setBackground(_ink(theme["muted"]))
                elif heading:
                    fmt.clearProperty(QTextFormat.Property.FontSizeAdjustment)
                    fmt.setFontFamilies([self.heading_font])
                    fmt.setProperty(
                        QTextFormat.Property.FontPixelSize,
                        round(self.size_px * HEADING_SCALE[heading - 1]),
                    )
                    fmt.setFontWeight(QFont.Weight.DemiBold)
                elif fmt.boolProperty(QUOTE_INK) or (
                    block.blockFormat().intProperty(
                        QTextFormat.Property.BlockQuoteLevel
                    )
                    and not fmt.hasProperty(QTextFormat.Property.ForegroundBrush)
                ):
                    fmt.setProperty(QUOTE_INK, True)
                    fmt.setForeground(_ink(theme["muted-foreground"]))
                elif not (link_ink or inherited_header):
                    continue
                cursor.setPosition(frag.position())
                cursor.setPosition(
                    frag.position() + frag.length(), QTextCursor.MoveMode.KeepAnchor
                )
                cursor.setCharFormat(fmt)
            block = block.next()
        doc.setDocumentMargin(16)
        self._measure()
        self.verticalScrollBar().setValue(pos)

    def _measure(self):
        width = self.viewport().width()
        doc = self.document()
        root = doc.rootFrame()
        frame = root.frameFormat()
        margin = max(16, (width - round(MEASURES[self.measure] * self.size_px)) // 2)
        if frame.leftMargin() != margin or frame.rightMargin() != margin:
            frame.setLeftMargin(margin)
            frame.setRightMargin(margin)
            root.setFrameFormat(frame)
        for tracked, name, original_width, original_height in self._images:
            if (
                tracked.document() != doc
                or tracked.position() >= doc.characterCount() - 1
            ):
                continue
            cursor = QTextCursor(tracked)
            cursor.movePosition(
                QTextCursor.MoveOperation.NextCharacter, QTextCursor.MoveMode.KeepAnchor
            )
            fmt = cursor.charFormat().toImageFormat()
            target = min(original_width, max(1, width - 2 * margin))
            if fmt.name() == name and target != fmt.width():
                fmt.setWidth(target)
                if original_height:
                    fmt.setHeight(original_height * target / original_width)
                cursor.setCharFormat(fmt)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_images"):
            self._measure()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and hasattr(self, "_html"):
            self._render(load=False)


class TypesetSettings(QDialog):
    """Edit the preview's reading settings and export the corresponding factory options."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Reading settings")
        layout = QFormLayout(self)
        self.rhythm = {}
        self.fonts = {}
        self.defaults = {"size": 15, "leading": 1.75, "flow": 1.25, "measure": 80}
        for key, choices, title in (
            ("size", (14, 15, 16, 18), "Text size (px)"),
            ("leading", (1.6, 1.75, 1.9), "Line height"),
            ("flow", (1.0, 1.25, 2.0), "Paragraph spacing"),
            ("measure", tuple(MEASURES), "Line length (ch)"),
        ):
            control = QComboBox()
            for value in choices:
                control.addItem(str(value), value)
            layout.addRow(title, control)
            self.rhythm[key] = control
        for key, title, default in (
            ("body_font", "Body font", "Inter"),
            ("heading_font", "Heading font", "Use body font"),
            ("mono_font", "Code font", "System monospace"),
        ):
            control = QFontComboBox()
            control.setEditable(False)
            if key != "body_font":
                control.insertItem(0, default)
            self.defaults[key] = default
            self.fonts[key] = control
            layout.addRow(title, control)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def set_options(self, options):
        for key, control in self.rhythm.items():
            control.setCurrentIndex(
                control.findData(options.get(key, self.defaults[key]))
            )
        for key, control in self.fonts.items():
            control.setCurrentText(options.get(key, self.defaults[key]))

    def options(self):
        values = {key: picker.currentData() for key, picker in self.rhythm.items()}
        values.update({key: picker.currentText() for key, picker in self.fonts.items()})
        return {
            key: value for key, value in values.items() if value != self.defaults[key]
        }
