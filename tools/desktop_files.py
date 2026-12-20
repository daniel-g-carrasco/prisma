# SPDX-License-Identifier: GPL-3.0-or-later
"""Record the shipped desktop payload, including native dependencies outside PyPI."""

import json
import sys
from pathlib import Path

from release_inventory import sha256


def manifest(root):
    files = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            files[name] = {"link": path.readlink().as_posix()}
        elif path.is_file():
            files[name] = {"sha256": sha256(path), "bytes": path.stat().st_size}
    if not any(name.lower().endswith((".dll", ".pyd", ".so")) or ".so." in name for name in files):
        raise ValueError("No desktop libraries found")
    return files


if __name__ == "__main__":
    data = manifest(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("x", encoding="utf-8") as output:
        json.dump(data, output, indent=2)
