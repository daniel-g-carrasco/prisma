# SPDX-License-Identifier: GPL-3.0-or-later
"""Place the captured IFC frame on the same family sheet as the data tables."""

import math
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QGuiApplication,
    QImage,
    QPyTextObject,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PySide6.QtPrintSupport import QPrinter

from prisma import APP_NAME
from prisma.gui import report_table as family
from prisma.i18n import _


class SheetPrinter(QPrinter):
    """Check the actual print dialog layout against the preview."""

    def __init__(self, sheet, *, pdf=False):
        super().__init__(QPrinter.PrinterMode.HighResolution)
        if pdf:
            self.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        self.stock = family.stock(sheet)
        family.page_printer(self, sheet.orientation, page=sheet)

    def check_stock(self, sheet):
        layout = self.pageLayout()
        if (layout.pageSize().id() != self.stock.id()
                or (layout.fullRect().width() > layout.fullRect().height()) != (sheet.orientation == "landscape")):
            raise ValueError(_("Choose the paper size and orientation shown in the preview."))


@dataclass(frozen=True)
class Frame:
    png: bytes
    aspect: float
    height_m: float | None

    def placement(self, sheet, scale):
        # The input height is measured in scene metres per logical viewport,
        # independent of the screen and printer device pixel ratios.
        room = sheet.body.size() - QSizeF(4, 8)
        height = min(room.height(), room.width() / self.aspect)
        denominator = None
        if self.height_m is not None:
            length = self.height_m * 1000 * family.PIXELS_PER_MM
            minimum = length / height
            if not math.isfinite(minimum) or minimum <= 0:
                raise ValueError(_("Invalid view scale."))
            decade = 10 ** max(0, math.floor(math.log10(minimum)))
            denominator = int(scale) if scale else next(
                round(factor * decade) for factor in (1, 2, 2.5, 5, 10)
                if round(factor * decade) >= minimum
            )
            if denominator < minimum:
                raise ValueError(_("The view does not fit. Choose Auto or a larger denominator."))
            height = length / denominator
        return QSizeF(height * self.aspect, height), denominator


class _Picture(QPyTextObject):
    """An inline object with fractional dimensions. QTextImageFormat rounds to pixels."""

    def __init__(self, document, png, size, room):
        super().__init__(document)
        self.image = QImage.fromData(png, "PNG")
        if self.image.isNull():
            raise ValueError("Invalid PNG")
        self.size = size
        self.room = room

    def intrinsicSize(self, document, pos, fmt):
        return self.room

    def drawObject(self, painter, rect, document, pos, fmt):
        target = QRectF(rect.topLeft(), self.size)
        target.moveCenter(rect.center())
        painter.drawImage(target, self.image)


@dataclass(frozen=True)
class Report:
    paper: str
    orientation: str
    furniture: family.PageFurniture
    frame: Frame | None = None
    scale: str = ""
    headers: tuple = ()
    rows: tuple = ()

    @property
    def sheet(self):
        return family.sheet(self.paper, self.orientation)

    def document(self):
        document = family.new_document(self.orientation, paper=self.paper)
        body = self.sheet.body
        cursor = QTextCursor(document)
        if self.frame is None:
            family.add_section(document, self.furniture.subtitle, self.headers, self.rows,
                               new_page=False)
        else:
            size, _scale = self.frame.placement(self.sheet, self.scale)
            document.picture = _Picture(document, self.frame.png, size, body.size() - QSizeF(1, 5))
            kind = QTextFormat.ObjectTypes.UserObject.value + 1
            document.documentLayout().registerHandler(kind, document.picture)
            fmt = QTextCharFormat()
            fmt.setObjectType(kind)
            block = cursor.blockFormat()
            block.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cursor.setBlockFormat(block)
            cursor.insertText("\ufffc", fmt)
        return document

    def pdf(self, expected, platform):
        # The worker must use the window's font engine just like the preview.
        _app = QGuiApplication.instance() or QGuiApplication([APP_NAME, "-platform", platform])
        with TemporaryDirectory(prefix="prisma-pdf-") as folder:
            path = Path(folder) / "sheet.pdf"
            printer = SheetPrinter(self.sheet, pdf=True)
            printer.setOutputFileName(str(path))
            printer.setDocName(self.furniture.title)
            printer.setCreator(APP_NAME)
            self.print_to(printer, expected)
            return path.read_bytes()

    def print_to(self, printer, expected):
        printer.check_stock(self.sheet)
        document = self.document()
        if len(family.paginate(document)) != expected:
            raise ValueError(_("Page count changed. Refresh the preview."))
        return family.print_document(document, printer, self.furniture)
