# SPDX-License-Identifier: GPL-3.0-or-later
"""Bind a Casa grant to exactly one loaded federation."""

from time import monotonic

from PySide6.QtCore import QTimer

from prisma import APP_ID, APP_NAME, SLUG
from prisma.app import ifc_document, mcp_launch
from prisma.app.mcp_contracts import Limits
from prisma.gui.casa.mcp_link import AssistantLink
from prisma.i18n import _


class Assistant:
    def __init__(self, viewer, translate):
        self.viewer = viewer
        self.models = None
        self.link = AssistantLink(
            app_id=APP_ID, document=self.document, catalogue=ifc_document.catalogue_for,
            name=lambda: APP_NAME, translate=translate, parent=viewer,
            confirm_pairing=True, note=lambda _adapter: _("The client cannot be identified. Even read-only access shares model names, identifiers, properties and quantities."),
            clients=lambda: mcp_launch.client_lines(SLUG, ifc_document.client()))
        self.deadline = 0
        self.door = None
        self.timer = QTimer(viewer, interval=1000)
        self.timer.timeout.connect(self.expire)
        self.link.changed.connect(self.follow)
        viewer.sceneChanged.connect(self.reset)

    def bind(self, controller):
        self.controller = controller
        self.link.bind(controller)

    def follow(self):
        if self.link.door is not self.door:
            self.door = self.link.door
            self.deadline = monotonic() + Limits().context_ttl
        if self.link.linked:
            self.timer.start()
        else:
            self.timer.stop()

    def expired(self):
        return self.door and not self.door.client and monotonic() >= self.deadline

    def expire(self):
        if self.link.door is not self.door:
            self.follow()
        if self.expired():
            self.link.stop()

    def document(self):
        if self.viewer.job or self.expired():
            return None
        return self.models

    def reset(self):
        if self.link.linked:
            self.link.stop()
        models = [layer.model.catalogue for layer in self.viewer._scene.layers]
        self.models = ifc_document.Models(models, self.viewer.navigate) if models else None
