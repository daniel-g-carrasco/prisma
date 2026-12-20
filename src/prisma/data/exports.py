# SPDX-License-Identifier: GPL-3.0-or-later
"""Publish a finished viewer export at exactly the name chosen by the user."""

from prisma.data.files import publish_new


def write_export(path, data):
    with publish_new(path, data):
        pass
