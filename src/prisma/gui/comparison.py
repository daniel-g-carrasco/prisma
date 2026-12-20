# SPDX-License-Identifier: GPL-3.0-or-later
"""Filtered revision changes in Casa's table. The IFC job only returns differences."""
from collections import Counter
from pathlib import Path

from PySide6.QtCore import Property, QUrl, Signal, Slot

from prisma.data.revision_csv import export
from prisma.gui.casa.columns import Column
from prisma.i18n import _

from .attributes import ReadOnlyTable


class Comparison(ReadOnlyTable):
    changed = Signal()
    filtered = Signal()
    message = Signal(str)

    def __init__(self, parent):
        super().__init__(parent, [
            Column("change", _("Change"), preferred=158),
            Column("name", _("Name"), preferred=150, flexible=True),
            Column("class", _("Class"), preferred=140, flexible=True),
            Column("before", _("Previous"), preferred=94),
            Column("after", _("Current"), preferred=94),
            Column("detail", _("Details"), preferred=165, flexible=True),
            Column("guid", "GlobalId", preferred=206),
        ])
        self.labels = {"added": _("Added"), "removed": _("Removed"), "moved": _("Moved"),
                       "geometry": _("Geometry"), "properties": _("Properties"), "ambiguous": _("Uncertain")}
        self.paths = ["", ""]
        self._report = None
        self._all = []
        self._filters = []

    @Property("QStringList", notify=changed)
    def files(self):
        return [Path(path).name for path in self.paths]

    @Slot(int, QUrl)
    def choose(self, index, url):
        if index in (0, 1) and url.isLocalFile() and not self.parent().job:
            self.message.emit("")
            self.paths[index] = url.toLocalFile()
            self.present(None)

    @Property("QVariantList", notify=changed)
    def filters(self):
        return self._filters

    @Property(int, notify=filtered)
    def count(self):
        return len(self.rows)

    @Property(str, notify=changed)
    def note(self):
        report = self._report
        if not report:
            return ""
        if report.incomplete:
            return _("Incomplete geometry · {models}").format(models=" · ".join(
                f"{self.files[i]} ({report.counts[i]})" for i in (0, 1)
                if report.missing[i] or not report.counts[i]))
        notes = []
        if any(report.omitted):
            notes.append(_("Omitted products") + "  " + " / ".join(map(str, report.omitted)))
        if report.offset:
            notes.append(_("Common offset XYZ (m)") + "  " + " · ".join(f"{x:.6g}" for x in report.offset))
        if not self._all and not any(report.omitted):
            notes.append(_("No changes"))
        return "    ".join(notes)

    def present(self, report):
        self._report = report
        self._all = []
        self._filters = []
        if report and not report.incomplete:
            totals = Counter(c.kind for c in report.changes)
            self._filters = [{"key": "", "title": _("All"), "count": len(report.changes)}] + [
                {"key": key, "title": label, "count": totals[key]}
                for key, label in self.labels.items() if totals[key]]
            for c in report.changes:
                detail = c.detail
                if detail == "omitted":
                    detail = _("Incomplete geometry")
                elif c.kind == "ambiguous":
                    detail = _("Duplicate GlobalId") if c.guid else _("Missing GlobalId")
                row = [self.labels[c.kind], c.name, c.cls, f"#{c.before}" if c.before else "",
                       f"#{c.after}" if c.after else "", detail, c.guid]
                self._all.append((c.kind, row, " ".join(row).casefold()))
        self.filterRows("", "")
        self.changed.emit()

    @Slot(str, str)
    def filterRows(self, key, text):
        query = text.strip().casefold()
        self.load([row for kind, row, search in self._all if (not key or key == kind) and query in search])
        self.filtered.emit()

    @Slot(QUrl)
    def save(self, url):
        if not self.rows or not url.isLocalFile():
            return
        try:
            titles = [*self.titles, _("Previous file"), _("Current file")]
            files = self.files
            if self._report.offset:
                titles.append(_("Common offset XYZ (m)"))
                files.append(" ".join(map(str, self._report.offset)))
            export(Path(url.toLocalFile()), titles, (self.rows[i] + files for i in self.order))
        except FileExistsError:
            self.message.emit(_("File already exists"))
        except (ValueError, OSError):
            self.message.emit(_("CSV not saved"))
        else:
            self.message.emit("")
