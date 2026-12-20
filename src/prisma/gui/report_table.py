# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a paginated Qt document from plain-text rows and semantic column and row roles, and print it with the
family page: a frame around every table on every page, a thin mark between the column titles, air between groups,
the head (logo, title, subtitle, revision and date) and the foot («page n of N») of Meridiana's report.

Qt lays the document out on one long strip; `paginate` chooses the page breaks itself (an item never stays alone
at the foot of a page without its first measure, the last measure never goes alone to the next page) and
`print_document` paints the pages, the repeated column titles and the frames, so the frame closes on the last row
of each page and not at the foot of the page."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QAbstractTextDocumentLayout,
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPen,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextFrameFormat,
    QTextLength,
    QTextOption,
    QTextTable,
    QTextTableCellFormat,
    QTextTableFormat,
)

from ..app import report_style as style

_COLUMN_SHARE = {"number": 0.05, "index": 0.05, "tariff": 0.4, "description": 9, "unit": 0.05, "measure": 0.05,
                 "text": 1.7, "metadata": 1.2, "fingerprint": 0.9}
_COLUMN_SAMPLE = {"number": "000,00", "index": "00", "tariff": "ABC.000", "description": "Description",
                  "measure": "0,00",
                  "unit": "cad", "text": "Text", "metadata": "000000000000", "fingerprint": "0" * 29}
_RIGHT = {"number", "index", "measure"}

# The page of Meridiana's report (report_typst/template.typ), in millimetres: A4 landscape here, the same margins,
# the head 3.5 mm above the body and the foot 3 mm below it.
PAGE_MM = QSizeF(297, 210)
MARGIN_X_MM, MARGIN_TOP_MM, MARGIN_BOTTOM_MM = 15.0, 26.0, 19.0
HEAD_ASCENT_MM, FOOT_DESCENT_MM = 3.5, 3.0
LOGO_HEIGHT_MM, LOGO_ROOM_MM = 11.5, 44.0
LOGO_FORMATS = ("png", "jpg", "jpeg", "gif", "webp", "svg")

PIXELS_PER_MM = _PX = 96 / 25.4                     # layout pixels per millimetre: Qt lays text out at 96 dpi
_PT = 96 / 72                       # layout pixels per point


@dataclass(frozen=True)
class Sheet:
    """The selected stock one way or the other, with the family's margins: the sheet in millimetres and the body in layout pixels."""
    orientation: str
    page: QSizeF

    @property
    def body(self) -> QRectF:
        return QRectF(MARGIN_X_MM * _PX, MARGIN_TOP_MM * _PX, (self.page.width() - 2 * MARGIN_X_MM) * _PX,
                      (self.page.height() - MARGIN_TOP_MM - MARGIN_BOTTOM_MM) * _PX)


ORIENTATIONS = ("landscape", "portrait")
SHEETS = {"landscape": Sheet("landscape", PAGE_MM), "portrait": Sheet("portrait", QSizeF(PAGE_MM.height(), PAGE_MM.width()))}
BODY = SHEETS["landscape"].body       # the landscape body, the family's default page
_SHEET = "familySheet"                # the document's own property: the orientation it is laid out for


def sheet(paper="A4", orientation="landscape"):
    if orientation not in ORIENTATIONS or paper not in ("A3", "A4"):
        raise ValueError("Invalid paper or orientation")
    size = QPageSize(getattr(QPageSize.PageSizeId, paper)).size(QPageSize.Unit.Millimeter)
    if orientation == "landscape":
        size.transpose()
    return Sheet(orientation, size)


def stock(sheet):
    size = sheet.page.transposed() if sheet.orientation == "landscape" else sheet.page
    return QPageSize(size, QPageSize.Unit.Millimeter)


def sheet_of(document) -> Sheet:
    """The sheet `document` was made for (make_document's `orientation`)."""
    return sheet(document.property("familyPaper") or "A4", document.property(_SHEET) or "landscape")

FRAME_WIDTH = 0.5                   # the frame around a table, in layout pixels: a little finer than GROUP_RULE
GROUP_RULE = 0.6                    # the rule on top of a new group: a little stronger than the rows' 0.4
GROUP_AIR = 4.5                     # the air under the last row of a group, about a third of a measure row
# How the rows of a table are told apart: "bands" (the default, Daniel 27/11/2026), no rules, every other group (an
# item with its measures) on a light band that stays readable in grey; "lines", a thin rule under each row and a
# stronger one on top of each group.
ROWS = ("bands", "lines")
BAND = "#f2f1ec"

# set on the first cell of a row: keep this row on the page of the next one
KEEP_WITH_NEXT = QTextFormat.Property.UserProperty + 1
# set on the title of a section: its name, for the {section} of the head's subtitle
SECTION = QTextFormat.Property.UserProperty + 2
# set on the cells of a row on a band, and on the cells of a row with the air of its group under it: the band stops
# above the air (Daniel 27/11/2026: the band ends with the last measure, the air stays the colour of the paper)
BANDED = QTextFormat.Property.UserProperty + 3
AIR = QTextFormat.Property.UserProperty + 4
# set on the first cell of a row: its role and its level, for the contents of the document (`outline`)
ROLE = QTextFormat.Property.UserProperty + 5
LEVEL = QTextFormat.Property.UserProperty + 6
# set on the cells of the column titles: the column's role, so that the contents names a row by its number, its
# code and its description, not by its quantities
COLUMN = QTextFormat.Property.UserProperty + 7
NAMING = ("index", "tariff", "description")
# set on the first cell of a row: the groups it is under, from the top (a bill's categories), for the contents
PATH = QTextFormat.Property.UserProperty + 8
_PATH_SEPARATOR = "\x1f"
_GROUP_START = {"item", "group"}
_LINES = {"measurement", "subtotal"}


@lru_cache(maxsize=1)
def _font_family() -> str:
    directory = Path(__file__).with_name("casa") / "data/fonts/ibm-plex"
    for weight in ("Regular", "SemiBold"):
        path = directory / f"IBMPlexSans-{weight}.ttf"
        if QFontDatabase.addApplicationFontFromData(path.read_bytes()) < 0:
            raise RuntimeError(f"Cannot load report font: {path.name}")
    return style.FONT


def _text(size, colour, weight=QFont.Weight.Normal):
    fmt = QTextCharFormat()
    fmt.setFontPointSize(size)
    fmt.setForeground(QColor(colour))
    fmt.setFontWeight(weight)
    return fmt


def _title(cursor, title, subtitle, note, new_page=False):
    block = QTextBlockFormat()
    block.setBottomMargin(5 if subtitle or note else 12)
    if new_page:
        block.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
    block.setProperty(SECTION, title)
    cursor.setBlockFormat(block)
    cursor.insertText(title, _text(style.TITLE_SIZE, style.ACCENT, style.HEAD_WEIGHT))
    block.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_Auto)
    block.clearProperty(SECTION)
    details = [text for text in (subtitle, note) if text]
    for i, text in enumerate(details):
        block.setBottomMargin(12 if i == len(details) - 1 else 4)
        cursor.insertBlock(block)
        cursor.insertText(text, _text(style.TEXT_SIZE, style.SECONDARY))


def _column_widths(columns, headers, rows, font, body=BODY):
    bold = QFont(font)
    bold.setWeight(QFont.Weight.DemiBold)
    measure = QFontMetricsF(bold).horizontalAdvance
    widths = [max(map(measure, (*str(header).split(), _COLUMN_SAMPLE[column]))) + 2 * style.TABLE_PADDING + 3
              for column, header in zip(columns, headers, strict=True)]
    # Keep ordinary monetary values and units together, even with more precision than the sample.
    # Extremely long values still wrap, so a single exceptional cell cannot consume a page.
    for j, column in enumerate(columns):
        if column not in _RIGHT | {"unit", "tariff"}:
            continue
        candidates = {str(row[j]) for row in rows if j < len(row)}
        widths[j] = max(widths[j], min(144, max(map(measure, candidates), default=0) + 2 * style.TABLE_PADDING + 4))
    shares = [_COLUMN_SHARE[column] for column in columns]
    total_share = sum(shares)
    available = body.width() - 12
    remaining = max(0, available - sum(widths))
    return [width + remaining * share / total_share for width, share in zip(widths, shares, strict=True)]


def _table_format(columns, headers, rows, font, body=BODY):
    table = QTextTableFormat()
    table.setHeaderRowCount(1)
    table.setTopMargin(8)
    table.setBorder(0)
    table.setBorderCollapse(True)
    table.setCellSpacing(0)
    table.setCellPadding(style.TABLE_PADDING)
    table.setWidth(QTextLength(QTextLength.Type.PercentageLength, 100))
    widths = _column_widths(columns, headers, rows, font, body)
    total = sum(widths)
    table.setColumnWidthConstraints([QTextLength(QTextLength.Type.PercentageLength, width / total * 100)
                                     for width in widths])
    return table


def _solid(cell, side, width, colour):
    getattr(cell, f"set{side}Border")(width)
    getattr(cell, f"set{side}BorderBrush")(QColor(colour))
    getattr(cell, f"set{side}BorderStyle")(QTextFrameFormat.BorderStyle.BorderStyle_Solid)


def _row_format(role, *, opens_group=False, closes_group=False, rows="lines", band=False):
    """A row's cells: the last row of a group has the air under it; with lines the stronger rule is on top of the
    row that opens the next group (last measure, air, rule, item), with bands the group's band is the fill."""
    cell = QTextTableCellFormat()
    padding = 2 if role == "measurement" else 3
    cell.setTopPadding(padding)
    cell.setBottomPadding(padding + (GROUP_AIR if closes_group else 0))
    if rows == "lines" and not closes_group:
        _solid(cell, "Bottom", 0.4, style.GRID)
    if rows == "lines" and opens_group:
        _solid(cell, "Top", GROUP_RULE, style.RULE)
    fills = {"header": style.HEAD_FILL, "group": style.HEAD_FILL, "subtotal": style.TINT, "total": style.HEAD_FILL}
    if role in fills:
        cell.setBackground(QColor(fills[role]))
    if band:
        cell.setProperty(BANDED, True)      # painted by paint_page, from the row's top to its text's end
    if closes_group:
        cell.setProperty(AIR, GROUP_AIR)
    if role in {"header", "group", "total"}:
        _solid(cell, "Bottom", 0.6, style.RULE)
    if role == "total":
        _solid(cell, "Top", 0.6, style.RULE)
    return cell


def _keeps(roles):
    """Which rows stay on the page of the row after them: a group's title, an item with its first measure, the
    measure before an item's last one (so that the last never starts a page alone) and the row before the total."""
    keep = []
    for i, role in enumerate(roles):
        after = roles[i + 1] if i + 1 < len(roles) else None
        later = roles[i + 2] if i + 2 < len(roles) else None
        keep.append((role == "group" and after is not None)
                    or (role == "item" and after in _LINES)
                    or (role in _LINES and after in _LINES and later not in _LINES)
                    or (role != "total" and after == "total"))
    return keep


def new_document(orientation="landscape", *, paper="A4"):
    if orientation not in ORIENTATIONS:
        raise ValueError(f"A page is one of {ORIENTATIONS}.")
    document = QTextDocument()
    document.setProperty(_SHEET, orientation)
    document.setProperty("familyPaper", paper)
    document.setUndoRedoEnabled(False)
    font = QFont(_font_family())
    font.setPointSizeF(style.TABLE_SIZE)
    document.setDefaultFont(font)
    document.setDocumentMargin(0)
    document.setUseDesignMetrics(True)
    option = document.defaultTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    document.setDefaultTextOption(option)
    document.setTextWidth(sheet_of(document).body.width())
    return document


def _insert(document, cursor, title, headers, rows, *, subtitle, note, columns, roles, levels, new_page,
            rule="bands", paths=()):
    if rule not in ROWS:
        raise ValueError(f"The rows are told apart by one of {ROWS}.")
    if columns and len(columns) != len(headers):
        raise ValueError("The column roles must match the headers.")
    if roles and len(roles) != len(rows):
        raise ValueError("The row roles must match the rows.")
    if levels and len(levels) != len(rows):
        raise ValueError("The row levels must match the rows.")
    if paths and len(paths) != len(rows):
        raise ValueError("The row paths must match the rows.")
    _title(cursor, title, subtitle, note, new_page)
    if not headers:
        return
    columns = columns or ("text",) * len(headers)
    roles = tuple(roles or ("body",) * len(rows))
    levels = tuple(levels or (0,) * len(rows))
    table = cursor.insertTable(len(rows) + 1, len(headers),
                               _table_format(columns, headers, rows, document.defaultFont(), sheet_of(document).body))
    keeps = [False, *_keeps(roles)]
    every = ("header", *roles)
    # the rows that start a band: the groups (an item and its measures); a table with none (a summary, a list)
    # bands every row
    starts = _GROUP_START if any(role in _GROUP_START for role in roles) else {"body", "subtotal"}
    band = None
    for i, (role, values) in enumerate(zip(every, (headers, *rows), strict=True)):
        opens = i > 1 and role in _GROUP_START and every[i - 1] not in ("header", "group")
        closes = i + 1 < len(every) and every[i + 1] in _GROUP_START and role not in ("header", "group")
        if i and role in starts:
            band = False if band is None else not band
        fmt = _row_format(role, opens_group=opens, closes_group=closes, rows=rule,
                          band=rule == "bands" and bool(band) and role not in ("header", "total"))
        level = levels[i - 1] if i else 0
        for j, column in enumerate(columns):
            cell = table.cellAt(i, j)
            cell_format = QTextTableCellFormat(fmt)
            if role == "header":
                cell_format.setProperty(COLUMN, column)
            if role == "header" and j + 1 < len(columns):
                _solid(cell_format, "Right", 0.6, style.RULE)       # the thin mark between two column titles
            if j == 0 and keeps[i]:
                cell_format.setProperty(KEEP_WITH_NEXT, True)
            if j == 0:
                cell_format.setProperty(ROLE, role)
                cell_format.setProperty(LEVEL, level)
                if paths and i and paths[i - 1]:
                    cell_format.setProperty(PATH, _PATH_SEPARATOR.join(paths[i - 1]))
            cell.setFormat(cell_format)
            cell_cursor = cell.firstCursorPosition()
            block = QTextBlockFormat()
            if column in _RIGHT:
                block.setAlignment(Qt.AlignmentFlag.AlignRight)
            if column == "description" and (role in {"measurement", "subtotal"} or level):
                block.setLeftMargin(5 if role in {"measurement", "subtotal"} and not level else 12 * level)
            cell_cursor.setBlockFormat(block)
            strong = role in {"header", "group", "subtotal", "total"} or (
                role == "item" and column in {"tariff", "number"})          # the item's number stays plain
            colour = style.SECONDARY if role in {"header", "measurement"} else style.INK
            cell_cursor.insertText(str(values[j]) if j < len(values) else "",
                                   _text(style.TABLE_SIZE, colour, style.HEAD_WEIGHT if strong else QFont.Weight.Normal))


def make_document(title, headers, rows, *, subtitle="", note="", columns=(), roles=(), levels=(),
                  rows_style="bands", paths=(), orientation="landscape") -> QTextDocument:
    """Keep the caller's strings intact and let Qt wrap text. `levels` indents the description column (a tree of
    totals); `rows_style` is one of ROWS (lines or bands); `paths` gives each row the groups it is under, from the
    top (a bill's categories), for the contents; `orientation` one of ORIENTATIONS; print with `print_document` for
    the family page."""
    document = new_document(orientation)
    cursor = QTextCursor(document)
    _insert(document, cursor, title, headers, rows, subtitle=subtitle, note=note, columns=columns, roles=roles,
            levels=levels, new_page=False, rule=rows_style, paths=paths)
    return document


def add_section(document, title, headers, rows, *, subtitle="", note="", columns=(), roles=(), levels=(),
                new_page=True, rows_style="bands") -> QTextDocument:
    """Another titled table at the end of `document` (a summary after the bill), on a new page by default."""
    cursor = QTextCursor(document)
    cursor.movePosition(QTextCursor.MoveOperation.End)
    cursor.insertBlock()
    _insert(document, cursor, title, headers, rows, subtitle=subtitle, note=note, columns=columns, roles=roles,
            levels=levels, new_page=new_page, rule=rows_style)
    return document


# the pages

@dataclass(frozen=True)
class PageFurniture:
    """The head and the foot of every page, as in Meridiana's report. The head: the logo on the left when there is
    one (the rest closes up when not), the title in bold with the subtitle under it, the revision and the date on the
    right, the accent rule under them. The foot: three columns over a thin rule, «page n of N» on the right.
    `page_of` is the caller's translated sentence with {n} and {total}; {section} in `subtitle` is the title of the
    section the page is in (the bill, then its summary); `logo` the bytes of a PNG, JPEG, GIF, WebP or SVG image
    (see `logo_usable`)."""
    title: str = ""
    subtitle: str = ""
    revision: str = ""
    date: str = ""
    foot_left: str = ""
    foot_left2: str = ""
    foot_centre: str = ""
    foot_centre2: str = ""
    foot_right2: str = ""
    page_of: str = "page {n} of {total}"
    logo: bytes = b""
    accent: str = ""                # the head's rule, «#rrggbb»; "" the family's accent (a signing profile's colour)


@dataclass
class _Unit:
    top: float
    bottom: float
    table: QTextTable | None = None
    row: int = -1
    keep: bool = False
    new_page: bool = False
    section: str = ""
    banded: bool = False
    air: float = 0.0


@dataclass
class Page:
    """A page: a span of the strip (layout pixels), the column titles repeated over it and the tables it frames."""
    top: float                      # source y at the top of the body
    bottom: float                   # source y of the end of the last unit
    header: tuple = ()              # (table, source top, source bottom) of column titles repeated at the top
    frames: tuple = ()              # (table, source top, source bottom) of each table's part on this page
    section: str = ""               # the title of the section the page is in
    bands: tuple = ()               # (source top, source bottom) of each band on this page


def _row_tops(layout, table):
    """The top of every row and, last, the bottom of the table, in the strip's pixels."""
    tops = []
    for r in range(table.rows()):
        cell = table.cellAt(r, 0)
        rect = layout.blockBoundingRect(cell.firstCursorPosition().block())
        tops.append(rect.top() - cell.format().toTableCellFormat().topPadding())
    last = table.rows() - 1
    bottom = 0.0
    for c in range(table.columns()):
        cell = table.cellAt(last, c)
        rect = layout.blockBoundingRect(cell.lastCursorPosition().block())
        bottom = max(bottom, rect.bottom() + cell.format().toTableCellFormat().bottomPadding())
    return [*tops, bottom]


def _units(document):
    layout = document.documentLayout()
    width = sheet_of(document).body.width()
    if document.textWidth() != width:                   # setting it again lays the whole document out again
        document.setTextWidth(width)
    layout.documentSize()
    units = []
    for frame in document.rootFrame().childFrames():
        if not isinstance(frame, QTextTable):
            continue
        table = frame
        tops = _row_tops(layout, table)
        heads = table.format().headerRowCount()
        for r in range(heads, table.rows()):
            first = table.cellAt(r, 0).format()
            keep = bool(first.property(KEEP_WITH_NEXT))
            units.append(_Unit(tops[r], tops[r + 1], table, r, keep, banded=bool(first.property(BANDED)),
                               air=first.doubleProperty(AIR)))
    block = document.begin()
    while block.isValid():
        if QTextCursor(block).currentTable() is None and (block.text() or block.blockFormat().pageBreakPolicy()):
            rect = layout.blockBoundingRect(block)
            fmt = block.blockFormat()
            units.append(_Unit(rect.top() - fmt.topMargin(), rect.bottom() + fmt.bottomMargin(), keep=True,
                               new_page=bool(fmt.pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore),
                               section=fmt.stringProperty(SECTION)))
        block = block.next()
    units.sort(key=lambda unit: (unit.top, unit.row))
    if units:
        units[-1].keep = False
    return units


def _header_span(layout, table):
    tops = _row_tops(layout, table)
    heads = table.format().headerRowCount()
    return (tops[0], tops[heads]) if heads and table.rows() > heads else None


def _split(units, room):
    """A unit taller than a page is cut in pieces of a page, kept together."""
    out = []
    for unit in units:
        top = unit.top
        while unit.bottom - top > room:
            out.append(replace(unit, top=top, bottom=top + room, keep=True, new_page=unit.new_page and top == unit.top))
            top += room
        out.append(replace(unit, top=top, new_page=unit.new_page and top == unit.top))
    return out


def paginate(document, height=None) -> list[Page]:
    """The pages of `document` laid on the family body: greedy, a break moved back over the rows that keep with the
    next one (never to an empty page), the column titles repeated at the top of a page that starts inside a table."""
    height = sheet_of(document).body.height() if height is None else height
    layout = document.documentLayout()
    units = _units(document)
    heads = {}
    for unit in units:
        if unit.table is not None and unit.table not in heads:
            heads[unit.table] = _header_span(layout, unit.table)
    repeat = max((b - a for a, b in filter(None, heads.values())), default=0)
    units = _split(units, height - repeat)
    pages, i, section = [], 0, ""
    while i < len(units):
        start = units[i]
        span = heads.get(start.table) if start.table is not None else None
        # the titles above the first row of a table are already in the strip; elsewhere they are repeated
        own = span is not None and abs(span[1] - start.top) < 0.5
        lift = span[1] - span[0] if span is not None and not own else 0
        origin = span[0] if own else start.top
        j = i + 1
        while j < len(units) and not units[j].new_page and units[j].bottom - origin + lift <= height + 0.01:
            j += 1
        if j < len(units) and not units[j].new_page:
            back = j
            while back - 1 > i and units[back - 1].keep:
                back -= 1
            if not (back - 1 == i and units[i].keep):     # a page all of rows that keep: break where it fills
                j = back
        chosen = units[i:j]
        frames = []
        for unit in chosen:
            if unit.table is None:
                continue
            if frames and frames[-1][0] is unit.table:
                frames[-1] = (unit.table, frames[-1][1], unit.bottom)
            else:
                top = heads[unit.table][0] if heads.get(unit.table) and (unit is not start or own) else unit.top
                frames.append((unit.table, top, unit.bottom))
        header = (start.table, *span) if span is not None and not own else ()
        section = next((unit.section for unit in reversed(chosen) if unit.section), section)
        bands = []
        for unit in chosen:
            if not unit.banded:
                continue
            if bands and abs(bands[-1][1] - unit.top) < 0.01 and not bands[-1][2]:
                bands[-1] = (bands[-1][0], unit.bottom - unit.air, unit.air > 0)
            else:
                bands.append((unit.top, unit.bottom - unit.air, unit.air > 0))
        pages.append(Page(origin, chosen[-1].bottom, header, tuple(frames), section,
                          tuple((top, bottom) for top, bottom, _closed in bands)))
        i = j
    return pages or [Page(0, 0)]


def outline(document, pages, width=70) -> list[dict]:
    """The contents of the document as Meridiana's report has them: each section's title (level 1) and, under it,
    its items and groups (the first cells of the row, as written), or, in a table without items, its rows of the first
    level (a summary's categories); each with the page it starts on, from 1. A row with a path (`make_document`'s
    `paths`) goes under its groups: each group once, at its first row, with its rows in the document's order (a
    bill's items are not in the order of their categories)."""
    tops = [page.top for page in pages]

    def page_of(y):
        number = 1
        for index, top in enumerate(tops):
            if y >= top - 0.5:
                number = index + 1
        return number

    def node(title, level, page):
        return {"title": title, "level": level, "page": page, "children": [], "groups": {}}

    loose = node(None, 0, 1)            # rows before any section's title
    current, sections, kinds, naming, seen = loose, [], {}, {}, set()
    for unit in _units(document):
        if unit.section:
            current = node(unit.section, 1, page_of(unit.top))
            sections.append(current)
            continue
        if unit.table is None or (id(unit.table), unit.row) in seen:      # a row cut over two pages: once
            continue
        first = unit.table.cellAt(unit.row, 0).format()
        role = first.stringProperty(ROLE)
        if unit.table not in kinds:
            kinds[unit.table] = {unit.table.cellAt(r, 0).format().stringProperty(ROLE)
                                 for r in range(1, unit.table.rows())}
        roles = kinds[unit.table]
        wanted = role in ("item", "group") if roles & {"item", "group"} else (
            role in ("body", "subtotal") and first.intProperty(LEVEL) == 0)
        if not wanted:
            continue
        seen.add((id(unit.table), unit.row))
        if unit.table not in naming:
            roles_of = [unit.table.cellAt(0, c).format().stringProperty(COLUMN) for c in range(unit.table.columns())]
            naming[unit.table] = [c for role in NAMING for c, r in enumerate(roles_of) if r == role] or [0]
        cells = [unit.table.cellAt(unit.row, c).firstCursorPosition().block().text().strip()
                 for c in naming[unit.table]]
        title = " ".join(text for text in cells if text)
        if len(title) > width:
            title = title[:width - 1].rstrip() + "\u2026"
        # each group once, where its first row is; its rows under it in the document's order, wherever they are
        parent = current
        for depth, part in enumerate(tuple(p for p in first.stringProperty(PATH).split(_PATH_SEPARATOR) if p)):
            child = parent["groups"].get(part)
            if child is None:
                child = parent["groups"][part] = node(part, 2 + depth, page_of(unit.top))
                parent["children"].append(child)
            parent = child
        parent["children"].append(node(title, parent["level"] + 1 if parent is not loose else 2, page_of(unit.top)))

    rows = []

    def walk(item):
        if item["title"] is not None:
            rows.append({"title": item["title"], "level": item["level"], "page": item["page"]})
        for child in item["children"]:
            walk(child)

    for item in (loose, *sections):
        walk(item)
    return rows


def logo_format(data: bytes) -> str | None:
    """The format of a logo from its first bytes, as Meridiana's report reads it: png, jpg, gif, webp or svg; None
    for anything else."""
    head = data[:256]
    for name, magic in (("png", b"\x89PNG"), ("jpg", b"\xff\xd8"), ("gif", b"GIF8")):
        if head.startswith(magic):
            return name
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if b"<svg" in data[:2048] or head.lstrip().startswith(b"<?xml"):
        return "svg"
    return None


def logo_usable(data: bytes) -> bool:
    """Whether `data` is a logo the page can draw: one of LOGO_FORMATS, readable and not empty."""
    kind = logo_format(data) if data else None
    if kind is None:
        return False
    if kind == "svg":
        from PySide6.QtSvg import QSvgRenderer
        renderer = QSvgRenderer(QByteArray(data))
        return renderer.isValid() and not renderer.defaultSize().isEmpty()
    image = QImage.fromData(data)
    return not image.isNull()


def _logo_size(data) -> tuple[float, object] | None:
    if not logo_usable(data):
        return None
    if logo_format(data) == "svg":
        from PySide6.QtSvg import QSvgRenderer
        renderer = QSvgRenderer(QByteArray(data))
        size = renderer.defaultSize()
        return (size.width() / max(1, size.height())), renderer
    image = QImage.fromData(data)
    return image.width() / max(1, image.height()), image


def _furniture_font(size, weight=QFont.Weight.Normal):
    font = QFont(_font_family())
    font.setPointSizeF(size)
    font.setWeight(weight)
    return font


def _stack(painter, x, y, width, lines, align):
    """Lines (text, size, colour, weight) from y down, 2.4 pt apart; returns the bottom."""
    for text, size, colour, weight in lines:
        font = _furniture_font(size, weight)
        metrics = QFontMetricsF(font)
        if text:
            # the painter works in layout pixels: a point size is taken at the device's resolution, so scale it back
            drawn = QFont(font)
            drawn.setPointSizeF(size * 96 / max(1, painter.device().logicalDpiY()))
            painter.setFont(drawn)
            painter.setPen(QColor(colour))
            shown = metrics.elidedText(text, Qt.TextElideMode.ElideRight, width)
            painter.drawText(QRectF(x, y, width, metrics.height()), align | Qt.AlignmentFlag.AlignTop, shown)
        y += metrics.height() + 2.4 * _PT
    return y - 2.4 * _PT


def _stack_height(lines):
    return sum(QFontMetricsF(_furniture_font(size, weight)).height() for _t, size, _c, weight in lines) + \
        2.4 * _PT * (len(lines) - 1)


def _paint_head(painter, furniture, logo, section="", sheet=SHEETS["landscape"]):
    rule = (MARGIN_TOP_MM - HEAD_ASCENT_MM) * _PX
    bottom = rule - 5 * _PT
    left, width = sheet.body.left(), sheet.body.width()
    middle = [(furniture.title, 8.6, style.INK, QFont.Weight.DemiBold),
              (furniture.subtitle.replace("{section}", section), 7.2, style.SECONDARY, QFont.Weight.Normal)]
    right = [(furniture.revision, 7.8, style.INK, QFont.Weight.DemiBold),
             (furniture.date, 7.2, style.SECONDARY, QFont.Weight.Normal)]
    height = max(_stack_height(middle), _stack_height(right), LOGO_HEIGHT_MM * _PX if logo else 0)
    top = bottom - height
    x = left
    if logo:
        ratio, picture = logo
        h = LOGO_HEIGHT_MM * _PX
        w = ratio * h
        if w > LOGO_ROOM_MM * _PX:
            w, h = LOGO_ROOM_MM * _PX, LOGO_ROOM_MM * _PX / ratio
        target = QRectF(x, top + (height - h) / 2, w, h)
        if isinstance(picture, QImage):
            painter.drawImage(target, picture)
        else:
            picture.render(painter, target)
        x += w + 8 * _PT
    side = max(QFontMetricsF(_furniture_font(size, weight)).horizontalAdvance(text) for text, size, _c, weight in right)
    side = min(side, width / 3)
    centre_width = left + width - side - 8 * _PT - x
    _stack(painter, x, top + (height - _stack_height(middle)) / 2, centre_width, middle, Qt.AlignmentFlag.AlignLeft)
    _stack(painter, left + width - side, top + (height - _stack_height(right)) / 2, side, right,
           Qt.AlignmentFlag.AlignRight)
    painter.setPen(QPen(QColor(furniture.accent or style.ACCENT), 1.1 * _PT))
    painter.drawLine(QPointF(left, rule), QPointF(left + width, rule))


def _paint_foot(painter, furniture, number, total, sheet=SHEETS["landscape"]):
    rule = (sheet.page.height() - MARGIN_BOTTOM_MM + FOOT_DESCENT_MM) * _PX
    left, width = sheet.body.left(), sheet.body.width()
    painter.setPen(QPen(QColor(style.RULE), 0.6 * _PT))
    painter.drawLine(QPointF(left, rule), QPointF(left + width, rule))
    top = rule + 5 * _PT
    gutter = 8 * _PT
    column = (width - 2 * gutter) / 3
    page_of = furniture.page_of.replace("{n}", str(number)).replace("{total}", str(total))
    size = 7.2
    plain, strong = QFont.Weight.Normal, QFont.Weight.DemiBold
    _stack(painter, left, top, column, [(furniture.foot_left, size, style.INK, strong),
                                        (furniture.foot_left2, size, style.SECONDARY, plain)], Qt.AlignmentFlag.AlignLeft)
    _stack(painter, left + column + gutter, top, column, [(furniture.foot_centre, size, style.SECONDARY, plain),
                                                          (furniture.foot_centre2, size, style.SECONDARY, plain)],
           Qt.AlignmentFlag.AlignHCenter)
    _stack(painter, left + 2 * (column + gutter), top, column, [(page_of, size, style.SECONDARY, plain),
                                                                (furniture.foot_right2, size, style.SECONDARY, plain)],
           Qt.AlignmentFlag.AlignRight)


def _paint_strip(painter, layout, source_top, source_bottom, target_top, body=BODY):
    painter.save()
    painter.translate(body.left(), target_top - source_top)
    clip = QRectF(-2, source_top, body.width() + 4, source_bottom - source_top)
    painter.setClipRect(clip)
    context = QAbstractTextDocumentLayout.PaintContext()
    context.clip = clip
    layout.draw(painter, context)
    painter.restore()


def paint_page(painter, document, page, number, total, furniture=None, logo=None):
    """Paint one page in layout pixels (the painter already scaled to them)."""
    layout = document.documentLayout()
    sheet = sheet_of(document)
    body = sheet.body
    if furniture is not None:
        _paint_head(painter, furniture, logo, page.section, sheet)
        _paint_foot(painter, furniture, number, total, sheet)
    y = body.top()
    lift = 0
    if page.header:
        _table, head_top, head_bottom = page.header
        _paint_strip(painter, layout, head_top, head_bottom, y, body)
        lift = head_bottom - head_top
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(BAND))
    for top, bottom in page.bands:
        painter.drawRect(QRectF(body.left(), y + lift + top - page.top, body.width(), bottom - top))
    # a page that opens on a title leaves out the rule that closes the table before it in the strip
    skip = 0.5 if not page.header and not (page.frames and page.frames[0][1] <= page.top + 0.5) else 0
    _paint_strip(painter, layout, page.top + skip, page.bottom, y + lift + skip, body)
    painter.setPen(QPen(QColor(style.RULE), FRAME_WIDTH))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for table, top, bottom in page.frames:
        start = body.top() if page.header and page.header[0] is table else y + lift + top - page.top
        end = y + lift + bottom - page.top
        painter.drawRect(QRectF(body.left(), start, body.width(), end - start))     # the tables are as wide as the body


def page_printer(printer, orientation="landscape", *, page=None):
    """A4 one way or the other, the whole sheet: the family page sets its own margins."""
    printer.setPageSize(stock(page or sheet(orientation=orientation)))
    printer.setPageOrientation(QPageLayout.Orientation.Portrait if orientation == "portrait"
                               else QPageLayout.Orientation.Landscape)
    printer.setFullPage(True)
    printer.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Millimeter)
    return printer


def print_document(document, printer, furniture: PageFurniture | None = None) -> int:
    """Print `document` on `printer` (a PDF or a real one) with the family page, turned as the document was made;
    returns the number of pages."""
    sheet = sheet_of(document)
    page_printer(printer, sheet.orientation, page=sheet)
    pages = paginate(document)
    logo = _logo_size(furniture.logo) if furniture is not None and furniture.logo else None
    painter = QPainter()
    if not painter.begin(printer):
        raise OSError("The printer could not start the document.")
    try:
        full = printer.pageLayout().fullRectPixels(printer.resolution())
        scale = full.width() / (sheet.page.width() * _PX)
        painter.scale(scale, scale)
        for number, page in enumerate(pages, 1):
            if number > 1 and not printer.newPage():
                raise OSError("The printer could not start a new page.")
            paint_page(painter, document, page, number, len(pages), furniture, logo)
    finally:
        painter.end()
    return len(pages)
