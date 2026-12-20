# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-blocking update checks and explicit restart confirmation."""

import datetime
import http.client
import threading
from functools import partial

from PySide6.QtCore import Property, QObject, QSettings, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from prisma import EXE_NAME, SLUG
from prisma.app import distribution, updates
from prisma.app.paths import Paths
from prisma.i18n import _


class Updates(QObject):
    changed = Signal()
    completed = Signal(object, object)

    def __init__(self, viewer):
        super().__init__(viewer)
        self.viewer = viewer
        self.stop = threading.Event()
        self.completed.connect(self._finish)
        self.pending = self.automatic = False
        self.asset = self.installer = None
        self.message_text = self.action_text = ""
        self.settings = None
        self.timer = QTimer(self, singleShot=True)
        self.timer.timeout.connect(self.automatic_check)

    message = Property(str, lambda self: self.message_text, notify=changed)
    action = Property(str, lambda self: self.action_text, notify=changed)
    busy = Property(bool, lambda self: self.pending, notify=changed)
    labels = Property("QVariantMap", lambda self: {
        "check": _("Check for updates"), "close": _("Close")
    }, constant=True)

    def start(self, window):
        if updates.checks_by_itself():
            path = Paths.from_env(SLUG, EXE_NAME).state / "updates.ini"
            self.settings = QSettings(str(path), QSettings.Format.IniFormat, self)
            window.activeChanged.connect(lambda: self.timer.start(5000) if window.isActive() else None)
            self.timer.start(5000)

    @Slot()
    def automatic_check(self):
        if self.pending or self.message_text or self.stop.is_set():
            return
        if self.viewer.job:
            self.timer.start(5000)
        elif updates.check_due(self.settings.value("last", ""), datetime.datetime.now()):
            self._run(distribution.latest, automatic=True)

    def _show(self, message="", action=""):
        self.message_text, self.action_text = message, action
        self.changed.emit()

    @Slot()
    def check(self):
        if self.pending:
            return
        self.asset = None
        if updates.distribution_channel() == "flatpak":
            self._show(_("Update Prisma from your software centre."))
        elif self.installer:
            self._confirm()
        else:
            self._run(distribution.latest)

    def _run(self, task, automatic=False):
        self.pending, self.automatic = True, automatic
        self._show("" if automatic else (_("Downloading and verifying…") if self.asset else _("Checking…")))

        def run():
            try:
                result, error = task(), None
            except (OSError, ValueError, updates.UpdateError, http.client.HTTPException) as exc:
                result, error = None, exc
            if not self.stop.is_set():
                self.completed.emit(result, error)

        threading.Thread(target=run, daemon=True).start()

    @Slot(object, object)
    def _finish(self, result, error):
        self.pending = False
        self.asset = None
        if error:
            self._show("" if self.automatic else _("Update failed. {reason}").format(reason=error))
            return
        if result is not None and not isinstance(result, updates.Release):
            self.installer = result
            self._confirm()
            return
        if self.settings:
            self.settings.setValue("last", updates.check_stamp(datetime.datetime.now()))
        if not result:
            self._show("" if self.automatic else _("Up to date"))
            return
        if self.automatic and self.settings.value("offered") == result.version:
            self._show()
            return
        if self.settings:
            self.settings.setValue("offered", result.version)
        if updates.installed_build():
            self.asset = updates.installer_of(distribution.PROJECT, result)
        self._show(_("Prisma {version} is available").format(version=result.version),
                   _("Download signed update") if self.asset else _("View releases"))

    def _confirm(self):
        self._show(_("Update verified. Save views and export issues before restarting."),
                   _("Install and restart"))

    @Slot()
    def act(self):
        if self.pending or self.viewer.job or self.viewer.grabbing:
            return
        if self.installer:
            try:
                distribution.install(self.installer)
            except (OSError, updates.UpdateError) as error:
                self._show(_("Update failed. {reason}").format(reason=error))
            else:
                QGuiApplication.quit()
        elif self.asset:
            self._run(partial(distribution.fetch, self.asset, self.stop))
        elif self.action_text:
            QDesktopServices.openUrl(QUrl(distribution.PROJECT.releases_url))

    @Slot()
    def dismiss(self):
        if not self.pending:
            self.asset = None
            self._show()

    def close(self):
        self.stop.set()
        self.timer.stop()
