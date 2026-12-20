# SPDX-License-Identifier: GPL-3.0-or-later
"""The Export phase of an app, as the Report phase of Meridiana (the model's README, «La fase Esporta», 27/11/2026):
the choices of a document described by a schema and drawn by the page itself (ExportPage.qml), the preview of the very
pages that go to the PDF and to the printer, made again a short while after a choice changes, a page at a time, in a
process of its own (Daniel's rule: every heavy work out of the window; Qt's layout of a long table keeps Python's lock
for seconds, so a thread would stop the window), with one process kept warm for the next; the choices remembered for
each kind of document in the person's settings, and «Reset».

The app gives the documents (`ExportDocument`, each with its schema of choices) and `make(document key, values)`,
called on the window's thread, which returns a dataclass spec with `document()` (the QTextDocument, made where it is
laid out) and `furniture` (report_table.PageFurniture). The PDF and the printout are made from the same spec: what is
seen is what goes out."""
from __future__ import annotations

import contextlib
import copy
import itertools
import multiprocessing
import os
import threading
from dataclasses import asdict, dataclass, field

from PySide6.QtCore import Property, QObject, QSize, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider

from ..app.workers import wire
from . import report_table

SETTLE_MS = 180                 # the quiet after a change before the preview is made again (Meridiana's SETTLE)
PREVIEW_WIDTH = 1500            # the width of a preview page, in device pixels (the page is shown scaled)
PROVIDER = "exportpreview"
KINDS = ("check", "segments", "choice", "columns", "text")
# what a document that cannot be made raises, said by the page instead of a preview
FAILURES = (ValueError, TypeError, KeyError, IndexError, AttributeError, RuntimeError, OSError)


@dataclass(frozen=True)
class Choice:
    """One choice of a document. `kind`: "check" (a bool), "segments" or "choice" (one of `options`, (value, label)
    pairs), "columns" (the places of the columns kept, out of `options`, (place, label) pairs), "text" (a line
    written by the person, `note` its hint). `note` is said under it; `enabled` False with `note` saying why."""
    key: str
    title: str
    kind: str
    default: object
    options: tuple = ()
    group: str = ""
    note: str = ""
    enabled: bool = True
    action: str = ""                # a button beside the choice (Meridiana's «Profiles…»): ExportController.actionRequested

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError(f"A choice is one of {KINDS}: {self.kind}")

    def valid(self, value, options=None) -> bool:
        if self.kind == "check":
            return isinstance(value, bool)
        if self.kind == "text":
            return isinstance(value, str)
        values = [option[0] for option in (self.options if options is None else options)]
        if self.kind == "columns":
            return isinstance(value, (list, tuple)) and all(v in values for v in value)
        return value in values


@dataclass(frozen=True)
class ExportDocument:
    """A document the phase makes: its key, its name, what it holds (`note`, said under the choice of the
    document), its groups ((key, title) in their order) and its choices."""
    key: str
    title: str
    groups: tuple
    choices: tuple = field(default_factory=tuple)
    note: str = ""

    def defaults(self) -> dict:
        return {choice.key: copy.deepcopy(choice.default) for choice in self.choices}

    def clean(self, saved) -> dict:
        """The values remembered for this document, those that are still valid, over the defaults."""
        values = self.defaults()
        if isinstance(saved, dict):
            for choice in self.choices:
                if choice.key in saved and choice.valid(saved[choice.key]):
                    value = saved[choice.key]
                    values[choice.key] = list(value) if choice.kind == "columns" else value
        return values


def render_pages(document, furniture, width, cancelled, deliver, contents=None):
    """Lay `document` on the family pages and paint each as an image `width` pixels wide, handing each to
    `deliver(index, image, total)` as soon as it is drawn; stops when `cancelled()`. `contents(rows)` gets the
    document's contents (report_table.outline) before the first page. Returns the number of pages."""
    pages = report_table.paginate(document)
    if contents is not None:
        contents(report_table.outline(document, pages))
    logo = report_table._logo_size(furniture.logo) if furniture is not None and furniture.logo else None
    sheet = report_table.sheet_of(document)
    scale = width / (sheet.page.width() * report_table._PX)
    height = round(sheet.page.height() * report_table._PX * scale)
    for index, page in enumerate(pages):
        if cancelled():
            break
        image = QImage(QSize(width, height), QImage.Format.Format_RGB32)
        image.fill(QColor("white"))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.scale(scale, scale)
        report_table.paint_page(painter, document, page, index + 1, len(pages), furniture, logo)
        painter.end()
        deliver(index, image, len(pages))
    return len(pages)


REQUEST_LIMIT = 128 << 20
PAGE_LIMIT = 20 << 20
MAX_PAGES = 1024


def _worker(connection, platform, restore):
    """The application supplies the constructor at startup. No callable or path travels in a message."""
    os.environ["QT_QPA_PLATFORM"] = platform
    app = QGuiApplication.instance() or QGuiApplication(["export-preview"])  # noqa: F841
    while True:
        try:
            serial, values = wire.loads(connection.recv_bytes(REQUEST_LIMIT))
            if type(serial) is not int or serial <= 0 or type(values) is not dict:
                return
        except (EOFError, *FAILURES):
            return
        try:
            spec = restore(**values)

            def deliver(index, image, total, serial=serial):
                if not 0 <= index < total <= MAX_PAGES:
                    raise ValueError("Invalid page count")
                connection.send_bytes(wire.dumps(("page", serial, index, total, image.height(),
                                                 bytes(image.constBits()))))

            pages = render_pages(spec.document(), spec.furniture, PREVIEW_WIDTH, lambda: False, deliver,
                                 lambda rows, serial=serial: connection.send_bytes(wire.dumps(("outline", serial, rows))))
            connection.send_bytes(wire.dumps(("done", serial, pages, "")))
        except FAILURES:
            connection.send_bytes(wire.dumps(("done", serial, 0, "Preview failed")))


def _checked(message, serial, ready, total):
    if type(message) is not tuple or len(message) < 3 or type(message[1]) is not int or message[1] != serial:
        raise ValueError
    kind, _, *fields = message
    if kind == "page":
        index, count, height, data = fields
        if (any(type(n) is not int for n in (index, count, height)) or index != ready
                or not 0 <= index < count <= MAX_PAGES or total not in (0, count)
                or not 0 < height <= 3000 or type(data) is not bytes or len(data) != PREVIEW_WIDTH * height * 4):
            raise ValueError
        image = QImage(data, PREVIEW_WIDTH, height, QImage.Format.Format_RGB32).copy()
        if image.isNull():
            raise ValueError
        return (*message[:4], image)
    if kind == "outline":
        rows, = fields
        if ready or type(rows) is not list or any(type(row) is not dict for row in rows):
            raise ValueError
    elif kind == "done":
        count, problem = fields
        if (type(count) is not int or type(problem) is not str
                or (not problem and count != ready) or (not problem and count != total)
                or (problem and count != 0)):
            raise ValueError
    else:
        raise ValueError
    return message


class _Process:
    def __init__(self, context, signals, restore):
        self.connection, child = context.Pipe()
        self.process = context.Process(target=_worker, args=(child, QGuiApplication.platformName(), restore),
                                       daemon=True, name="export-preview")
        self.process.start()
        child.close()
        self._signals = signals
        self.serial = 0
        self.reader = threading.Thread(target=self._read, daemon=True, name="export-preview-reader")
        self.reader.start()

    def _deliver(self, message):
        # Keep the parentless signal source alive through emit. Stop detaches it
        # before closing the pipe, including for a reply already being decoded.
        signals = self._signals
        if signals is not None:
            signals.message.emit(message)

    def _read(self):
        ready = total = 0
        while True:
            try:
                raw = self.connection.recv_bytes(PAGE_LIMIT)
                message = _checked(wire.loads(raw), self.serial, ready, total)
            except (EOFError, *FAILURES):
                if self.serial:
                    self._deliver(("done", self.serial, 0, "Preview interrupted"))
                return
            if message[0] == "page":
                ready, total = ready + 1, message[3]
            elif message[0] == "done":
                ready = total = self.serial = 0
            self._deliver(message)

    def request(self, serial, packet):
        self.serial = serial
        self.connection.send_bytes(packet)

    def stop(self):
        self._signals = None
        with contextlib.suppress(OSError, AttributeError):
            self.process.terminate()
        with contextlib.suppress(OSError):
            self.connection.close()


class _Signals(QObject):
    message = Signal(object)


class PreviewImages(QQuickImageProvider):
    """The preview's pages for the QML Image: image://exportpreview/<serial>/<index>."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.images = {}
        self.lock = threading.Lock()

    def put(self, serial, index, image):
        with self.lock:
            self.images[(serial, index)] = image

    def keep(self, serial):
        with self.lock:
            self.images = {key: image for key, image in self.images.items() if key[0] == serial}

    def requestImage(self, name, size, requested):
        serial, _sep, index = name.partition("/")
        with self.lock:
            image = self.images.get((int(serial or 0), int(index.split("?")[0] or 0)), QImage())
        if size is not None:
            size.setWidth(image.width())
            size.setHeight(image.height())
        return image


class ExportController(QObject):
    """The state of the Export phase for its page (ExportPage.qml): the documents, the one chosen, its choices and
    their values (`changed`), the preview's pages and progress (`stateChanged`, `pageSet`, `pagesChanged`).
    `remembered` is the person's saved values by document ({document key: {choice key: value}}),
    `save(remembered)` keeps them; `make(key, values)` see the module."""

    changed = Signal()
    stateChanged = Signal()
    pagesChanged = Signal()
    pageSet = Signal(int, 'QVariantMap')
    outlineChanged = Signal()
    shownPageChanged = Signal()
    pageAsked = Signal(int)
    actionRequested = Signal(str)

    def __init__(self, documents, make, remembered=None, save=None, parent=None, provider=None, options=None, restore=None):
        super().__init__(parent)
        # options(choice key) -> the (value, label) pairs of a choice whose options the app knows only now (the
        # profiles that sign), or None for the schema's own
        self._dynamic = options or (lambda key: None)
        self._documents = {document.key: document for document in documents}
        self._order = [document.key for document in documents]
        self._make = make
        self._save = save or (lambda remembered: None)
        self._remembered = copy.deepcopy(remembered) if isinstance(remembered, dict) else {}
        self._key = self._order[0] if self._order else ""
        self._values = self._documents[self._key].clean(self._remembered.get(self._key)) if self._key else {}
        self._pages, self._total, self._busy, self._problem, self._active = [], 0, False, "", False
        self._outline, self._shown, self._unavailable, self._ready, self._head = [], 1, {}, 0, ""
        self._serial = itertools.count(1)
        self._current = 0
        self._running = None
        self._spare = None
        self._restore = restore
        self._context = multiprocessing.get_context("spawn")
        self.provider = provider or PreviewImages()
        self._signals = _Signals()
        self._signals.message.connect(self._message)
        self._stale = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(SETTLE_MS)
        self._timer.timeout.connect(self.refresh)

    @Slot(str, str, result='QVariantMap')
    def previewJob(self, title, page_label):
        """The same row for the card seam and the application's job list."""
        if not self._busy:
            return {}
        fraction = self._ready / self._total if self._total else 0
        return {
            'id': 'exportPreview', 'slot': 'exportPreview', 'title': title, 'cancellable': False,
            'phase': page_label.format(n=self._ready, total=self._total) if self._total else '',
            'determinate': self._total > 0, 'fraction': fraction,
            'percent': f'{int(100 * fraction + .5)} %' if self._total else '',
        }

    # what the page reads

    @Property('QVariantList', notify=changed)
    def documents(self):
        return [{"value": key, "label": self._documents[key].title, "note": self._documents[key].note}
                for key in self._order]

    @Property(str, notify=changed)
    def documentTitle(self):
        document = self._documents.get(self._key)
        return document.title if document else ""

    @Property(str, notify=changed)
    def documentNote(self):
        document = self._documents.get(self._key)
        return document.note if document else ""

    @Property(str, notify=changed)
    def documentHead(self):
        """The title of the pages' head (the project), the first row of the contents; the document's name without."""
        return self._head or self.documentTitle

    @Property('QVariantList', notify=outlineChanged)
    def outline(self):
        return list(self._outline)

    @Property(int, notify=shownPageChanged)
    def shownPage(self):
        return self._shown

    @Slot(int)
    def setShownPage(self, page):
        if page != self._shown:
            self._shown = page
            self.shownPageChanged.emit()

    @Slot(int)
    def askPage(self, page):
        """The contents asks the preview to go to a page."""
        self.pageAsked.emit(page)

    @Property(str, notify=changed)
    def document(self):
        return self._key

    @Property('QVariantList', notify=changed)
    def groups(self):
        document = self._documents.get(self._key)
        if document is None:
            return []
        out = []
        for gkey, title in document.groups:
            choices = [{"key": c.key, "title": c.title, "kind": c.kind, "note": c.note, "enabled": c.enabled,
                        "action": c.action,
                        "options": [{"value": v, "label": label,
                                     "enabled": v not in self._unavailable.get(c.key, {}),
                                     "reason": self._unavailable.get(c.key, {}).get(v, "")}
                                    for v, label in self._options(c)],
                        "value": copy.deepcopy(self._values.get(c.key))}
                       for c in document.choices if c.group == gkey]
            if choices:
                out.append({"key": gkey, "title": title, "choices": choices})
        return out

    def _options(self, choice):
        dynamic = self._dynamic(choice.key)
        return choice.options if dynamic is None else tuple(dynamic)

    def options_changed(self):
        """The app's options changed (a profile added or renamed): the choices drawn again, a value that is gone back
        to its default."""
        document = self._documents.get(self._key)
        for choice in document.choices if document else ():
            if choice.kind == "choice" and not choice.valid(self._values.get(choice.key), self._options(choice)):
                self._values[choice.key] = copy.deepcopy(choice.default)
        self.changed.emit()
        self.schedule()

    @Slot(str)
    def requestAction(self, key):
        """The button beside a choice (Choice.action)."""
        self.actionRequested.emit(key)

    @Property('QVariantMap', notify=changed)
    def values(self):
        return copy.deepcopy(self._values)

    @Property('QVariantList', notify=pagesChanged)
    def pages(self):
        return list(self._pages)

    @Property(int, notify=stateChanged)
    def pageCount(self):
        return self._total

    @Property(int, notify=stateChanged)
    def readyPages(self):
        """The pages of the preview under way already drawn, for the row of its job (M.WorkRow)."""
        return self._ready

    @Property(bool, notify=stateChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=stateChanged)
    def problem(self):
        return self._problem

    # what the page asks

    @Slot(str)
    def setDocument(self, key):
        if key not in self._documents or key == self._key:
            return
        self._key = key
        self._values = self._documents[key].clean(self._remembered.get(key))
        self.changed.emit()
        self.refresh()

    @Slot(str, 'QVariant')
    def setValue(self, key, value):
        if hasattr(value, "toVariant"):
            value = value.toVariant()
        choice = next((c for c in self._documents[self._key].choices if c.key == key), None)
        if choice is None or not choice.enabled or not choice.valid(value, self._options(choice)):
            return
        value = list(value) if choice.kind == "columns" else value
        if self._values.get(key) == value:
            return
        self._values[key] = value
        self._remembered[self._key] = copy.deepcopy(self._values)
        self._save(copy.deepcopy(self._remembered))
        self.changed.emit()
        self.schedule()

    @Slot()
    def reset(self):
        """«Reset»: the document's choices as they come, the remembered ones forgotten."""
        self._values = self._documents[self._key].defaults()
        self._remembered.pop(self._key, None)
        self._save(copy.deepcopy(self._remembered))
        self.changed.emit()
        self.refresh()

    @Slot(bool)
    def setActive(self, active):
        """The phase shown: the preview made when it is needed, and only then; a process warmed for it."""
        self._active = bool(active)
        if self._active:
            if self._key and not self._busy and (self._stale or not self._pages or self._ready < self._total):
                # Publish the job first. Do not copy the report and start processes in
                # the page-selection handler, or at all on a brief visit.
                self._busy = True
                self.stateChanged.emit()
                self.schedule()
        else:
            self.cancel()

    def schedule(self):
        """A change of the document or of the choices: the preview again after a short quiet."""
        # The host can edit the document on another page. Keep the invalidation
        # through a brief visit, without starting a worker until the page settles.
        self._stale = True
        if self._active:
            self._timer.start()

    @Slot()
    def cancel(self):
        """The preview under way stops: its process ends (a warm one takes its place)."""
        self._timer.stop()
        if self._running is not None:
            self._current = 0
            self._clear_preview()
            self._running.stop()
            self._running = None
        if self._busy:
            self._busy = False
            self.stateChanged.emit()

    def _clear_preview(self):
        self.provider.keep(None)
        self._pages, self._outline, self._ready, self._total = [], [], 0, 0
        self.outlineChanged.emit()
        self.pagesChanged.emit()

    def _warm(self):
        if self._spare is None or not self._spare.process.is_alive():
            self._spare = _Process(self._context, self._signals, self._restore)

    @Slot()
    def refresh(self):
        """The preview made again now; the one under way stops."""
        self.cancel()
        if not self._key:
            return
        self._stale = False
        try:
            made = self._make(self._key, copy.deepcopy(self._values))
            head = getattr(getattr(made, "furniture", None), "title", "") or ""
            if head != self._head:
                self._head = head
                self.changed.emit()
            serial = next(self._serial)
            spec = wire.dumps((serial, asdict(made)))
            if len(spec) > REQUEST_LIMIT or self._restore is None:
                raise ValueError("Invalid preview request")
            unavailable = dict(getattr(made, "unavailable", None) or {})
            if unavailable != self._unavailable:
                self._unavailable = unavailable           # the options the document cannot have, with the reason
                self.changed.emit()
        except FAILURES as error:      # the page says why: no document open, no price chosen
            self._problem = str(error)
            self._pages, self._total = [], 0
            self.pagesChanged.emit()
            self.stateChanged.emit()
            return
        self._current = serial
        self._busy, self._problem, self._ready = True, "", 0
        self._warm()
        self._running, self._spare = self._spare, None
        try:
            self._running.request(serial, spec)
        except OSError:
            self._message(("done", serial, 0, "Preview interrupted"))
            return
        self._warm()
        self.stateChanged.emit()

    def outputs(self):
        """The spec of the document and the values chosen now, for the PDF and the printer."""
        return self._make(self._key, copy.deepcopy(self._values))

    def close(self):
        """The processes ended and their pages' files taken away (the window closes)."""
        self.cancel()
        for process in (self._running, self._spare):
            if process is not None:
                process.stop()
        self._running = self._spare = None
        self.provider.keep(None)

    # the pages as they come: the old ones stay shown until the new ones take their place (Meridiana R598)

    def _message(self, message):
        kind, serial = message[0], message[1]
        if self._running is None or serial != self._current:
            return
        if kind == "outline":
            self._outline = list(message[2])
            self.outlineChanged.emit()
            return
        if kind == "page":
            _kind, _serial, index, total, image = message
            self.provider.put(serial, index, image)
            row = {"source": f"image://{PROVIDER}/{serial}/{index}",
                   "ratio": image.height() / max(1, image.width()), "page": index + 1}
            if index < len(self._pages):
                self._pages[index] = row
            else:
                self._pages.append(row)
            self._total, self._ready = total, index + 1
            self.pageSet.emit(index, row)
            self.stateChanged.emit()
            return
        _kind, _serial, pages, problem = message
        if self._running is not None:
            if problem:
                self._running.stop()
            else:
                self._spare_or_stop(self._running)
        self._running, self._busy = None, False
        if problem:
            self._problem = problem
            self._clear_preview()
            self.stateChanged.emit()
            return
        else:
            del self._pages[pages:]
            self._total = pages
            self.provider.keep(serial)
        self.pagesChanged.emit()
        self.stateChanged.emit()

    def _spare_or_stop(self, process):
        """A process that finished goes back as the warm one, or ends when there is one already."""
        if self._spare is None:
            self._spare = process
        else:
            process.stop()

    def wait(self, timeout_ms=60000) -> bool:
        """For the tests: the preview under way finished."""
        from PySide6.QtCore import QCoreApplication, QDeadlineTimer
        deadline = QDeadlineTimer(timeout_ms)
        while self._busy and not deadline.hasExpired():
            QCoreApplication.processEvents()
        return not self._busy
