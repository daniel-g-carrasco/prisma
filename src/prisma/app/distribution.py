# SPDX-License-Identifier: GPL-3.0-or-later
"""Prisma's stable update feed and the handoff to Setup."""

import re
import subprocess
import urllib.request
from urllib.parse import urlparse

from prisma import EXE_NAME, GITHUB_REPO, PUBLIC_KEY, SLUG, __version__
from prisma.app import updates

PROJECT = updates.Project(GITHUB_REPO, SLUG, EXE_NAME, __version__, PUBLIC_KEY)


def latest():
    try:
        release = updates.latest_release(PROJECT)
    except updates.NoRelease:
        return None
    except updates.UpdateError as error:
        if not error.http_response or updates.release_source(PROJECT)[0] != PROJECT.latest_release_api:
            raise
        # A rate-limited API may still allow the public latest redirect.
        # It can only advertise a version, never provide an installer.
        with urllib.request.urlopen(PROJECT.releases_url + "/latest", timeout=10,
                                    context=updates.ssl_context()) as response:
            target = urlparse(response.geturl())
        prefix = urlparse(PROJECT.releases_url).path + "/tag/v"
        if target.scheme != "https" or target.netloc != "github.com" or not target.path.startswith(prefix):
            raise
        release = updates.Release(target.path[len(prefix):], PROJECT.releases_url, "", [])
    if not re.fullmatch(r"[0-9]+(?:[.][0-9]+){2}", release.version):
        raise updates.UpdateError("Invalid version")
    return release if updates.is_newer(release.version, PROJECT.version) else None


def fetch(asset, stop):
    # The process holding the verified file must also launch it.
    path = updates.download_folder(PROJECT) / asset.name
    return updates.download(PROJECT, asset, path, cancelled=stop)


def install(path):
    if not updates.installed_build():
        raise updates.UpdateError("Not an installed build")
    subprocess.Popen(updates.installer_command(path, restart=True))
