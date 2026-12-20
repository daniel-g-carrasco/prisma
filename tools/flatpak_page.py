#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Use the common signed repository page with this app's KDE runtime."""
import sys
from pathlib import Path

import flatpak_repo_files


def main():
    result = flatpak_repo_files.main()
    if result:
        return result
    page = Path(sys.argv[1]) / 'index.html'
    text = page.read_text(encoding='utf8')
    old = 'The GNOME runtime comes from Flathub.'
    if text.count(old) != 1:
        raise ValueError('The common repository page runtime sentence changed')
    page.write_text(text.replace(old, 'The KDE runtime comes from Flathub.'), encoding='utf8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
