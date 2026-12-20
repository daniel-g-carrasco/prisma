# SPDX-License-Identifier: GPL-3.0-or-later
"""BCF session. Keep file operations separate from the active model federation."""

import base64
import json
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from prisma.app.ifc import engine_available
from prisma.data.exports import write_export
from prisma.i18n import _


class Issues(QObject):
    changed = Signal()
    created = Signal()

    def __init__(self, viewer):
        super().__init__(viewer)
        self.viewer = viewer
        self.topics = []
        self.index = -1
        self.number = 0
        self._warnings = set()
        self._messages = {
            "section": _(
                "The clipping planes cannot form a box. Kept in BCF, omitted in the scene."
            ),
            "unmatched": _("Some components have missing or ambiguous GlobalIds."),
            "multiple": _("Only the first matching component is highlighted."),
            "extras": _(
                "Some additional data, annotations or attachments are omitted."
            ),
            "reference": _(
                "View identifiers differ. The topic reference takes precedence."
            ),
            "measures": _("Measurements are visible only in the snapshot."),
        }

    @Property("QStringList", notify=changed)
    def titles(self):
        return [t.title for t in self.topics]

    @property
    def topic(self):
        return self.topics[self.index] if self.index >= 0 else None

    @property
    def view(self):
        if self.topic and self.topic.viewpoints:
            return self.topic.viewpoints[self.number]
        return None

    @Property("QVariantMap", notify=changed)
    def current(self):
        topic = self.topic
        if not topic:
            return {}
        view = self.view
        notes = topic.notices | self._warnings
        return {
            "index": self.index,
            "number": self.number,
            "count": len(topic.viewpoints),
            "summary": " · ".join(
                filter(None, (topic.kind, topic.status, topic.author, topic.date[:10]))
            ),
            "description": "\n".join(topic.details.get("Description", [])),
            "comments": "\n\n".join(
                f"{c.author} · {c.date[:10]}\n{c.text}" for c in topic.comments
            ),
            "components": "\n".join(view.selected) if view else "",
            "image": (
                "data:image/png;base64,"
                + base64.b64encode(view.snapshot).decode("ascii")
                if view and view.snapshot
                else ""
            ),
            "warning": "\n".join(self._messages[key] for key in sorted(notes)),
        }

    @Slot(int, int)
    def choose(self, index, number):
        if 0 <= index < len(self.topics) and 0 <= number < max(
            1, len(self.topics[index].viewpoints)
        ):
            self.index, self.number = index, number
            self._warnings.clear()
            self.changed.emit()

    @Slot(str, str, result=bool)
    def reply(self, text, author):
        if self.topic and not self.viewer.job:
            try:
                self.topic.reply(
                    text,
                    author.strip() or "Prisma",
                    self.view.guid if self.view else "",
                )
            except ValueError:
                self.viewer._set_error(_("Check the text and remove local paths."))
                return False
            self.viewer._set_error("")
            self.changed.emit()
            return True
        return False

    @Slot(str, str)
    def create(self, title, author):
        viewer = self.viewer
        if not viewer.models or viewer.job or viewer.grabbing or not viewer.viewport:
            return
        from meridiana_ifc import bcf

        viewer._set_error("")
        try:
            saved = viewer.saved_view()
        except ValueError:
            viewer._set_error(_("Could not capture the viewpoint."))
            return

        def ready(png):
            if not png:
                viewer._set_error(_("Could not capture the viewpoint."))
                return
            try:
                topic = bcf.create(
                    title,
                    author.strip() or "Prisma",
                    viewer._scene,
                    saved,
                    png,
                )
            except ValueError:
                viewer._set_error(
                    _("Check the view and remove local paths from the text.")
                )
                return
            self.topics.append(topic)
            self.choose(len(self.topics) - 1, 0)
            self.created.emit()

        viewer.capture_png(ready)

    @Slot()
    def restore(self):
        viewer = self.viewer
        if not self.view or viewer.job or not viewer.models or not viewer.viewport:
            return
        try:
            state, self._warnings = self.view.bind(
                viewer._scene, json.loads(viewer.viewport.captureView())
            )
            viewer.apply_view(state)
            viewer._set_error("")
            self.changed.emit()
        except ValueError:
            viewer._set_error(_("Could not restore the viewpoint."))

    @Slot(QUrl, bool)
    def exchange(self, url, save):
        viewer = self.viewer
        if viewer.job or not url.isLocalFile() or (save and not self.topics):
            return
        if not engine_available():
            viewer._set_error(
                _(
                    "Install the current shared IFC wheel to open models. See Contributing."
                )
            )
            return
        from meridiana_ifc import bcf

        path = Path(url.toLocalFile())
        if path.suffix.lower() not in (".bcfzip", ".bcf", ".bcfv2.1"):
            viewer._set_error(_("Choose a BCF file."))
            return
        viewer._set_error("")

        def finished(event):
            try:
                if event["kind"] == "completed":
                    if save:
                        write_export(path, event["result"])
                        if any(t.notices for t in self.topics):
                            viewer._set_error(
                                _("BCF exported with warnings. Review the topics.")
                            )
                    else:
                        existing = {t.guid for t in self.topics}
                        incoming = event["result"]
                        added = [t for t in incoming if t.guid not in existing]
                        if added:
                            self.topics.extend(added)
                            self.choose(len(self.topics) - len(added), 0)
                        if len(added) != len(incoming):
                            viewer._set_error(_("Topics already open were skipped."))
                        elif any(t.notices for t in added):
                            viewer._set_error(
                                _("BCF imported with warnings. Review the topics.")
                            )
                elif event["kind"] == "error":
                    viewer._set_error(
                        _("Check the text and remove local paths.")
                        if save
                        else _("Invalid or unreadable BCF 2.1 archive.")
                    )
            except FileExistsError:
                viewer._set_error(_("File already exists"))
                return False
            except OSError:
                viewer._set_error(_("BCF not saved"))
                return False

        if save:
            viewer._submit(bcf.pack, (self.topics,), _("Exporting BCF"), finished)
        else:
            viewer._submit(bcf.load, (path,), _("Importing BCF"), finished)
