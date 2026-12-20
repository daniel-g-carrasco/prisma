#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the shared IFC engine wheel from its pinned upstream Git tree."""

import argparse
import io
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

PIN = run_path(str(Path(__file__).resolve().parents[1] / "src/prisma/app/engine_version.py"))
REVISION, VERSION = PIN["REVISION"], PIN["VERSION"]


PACKAGE = "meridiana_ifc"
SCENE = "src/meridiana/gui/qml/Scene3D"
ADAPTER = "meridiana_ifc_qt"
METADATA = """[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "meridiana-ifc"
version = "{version}"
requires-python = ">=3.12"
license = "GPL-3.0-or-later"
license-files = ["LICENSE"]
dynamic = ["dependencies"]

[tool.setuptools]
packages = ["meridiana_ifc", "meridiana_ifc_qt"]

[tool.setuptools.package-data]
meridiana_ifc_qt = ["qml/Scene3D/*"]

[tool.setuptools.dynamic]
dependencies = {{file = ["meridiana_ifc/requirements.txt"]}}
"""


def stage(source, root):
    """Ship the complete QML module and Python adapters byte for byte from the same commit."""
    for entry in source.namelist():
        path = Path(entry)
        parent = path.parent.as_posix()
        if entry == "LICENSE":
            target = root / entry
        elif parent in (f"src/{PACKAGE}", f"src/{ADAPTER}") and path.suffix in (".py", ".txt"):
            target = root / path.relative_to("src")
        elif parent == SCENE and path.name:
            target = root / ADAPTER / "qml" / "Scene3D" / path.name
        else:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read(entry))


def verify(root, wheel):
    """Compare every installed module and resource, including the license, with the pinned tree."""
    expected = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
    expected[f"{PACKAGE}-{VERSION}.dist-info/licenses/LICENSE"] = expected.pop("LICENSE")
    with zipfile.ZipFile(wheel) as actual:
        files = actual.namelist()
        payload = [p for p in files if ".dist-info/" not in p or "/licenses/" in p]
        if sorted(payload) != sorted(expected) or any(
            actual.read(name) != path.read_bytes() for name, path in expected.items()
        ):
            raise ValueError("The engine payload differs from the pinned tree")
    print(f"Verified {len(expected)} upstream files at {REVISION}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="Meridiana checkout containing the required revision")
    parser.add_argument("--out", type=Path, default=Path("dist"), help="wheel output directory")
    parser.add_argument("--check", action="store_true", help="compare an existing wheel with Git")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    wheel_name = f"{PACKAGE}-{VERSION}-py3-none-any.whl"
    wheel = args.out.resolve() / wheel_name
    if wheel.exists() and not args.check:
        parser.error(f"{wheel_name} already exists. Choose another output directory.")
    try:
        archive = subprocess.check_output([
            "git", "-C", str(args.upstream), "-c", "core.autocrlf=false", "archive", "--format=zip", REVISION,
            f"src/{PACKAGE}", f"src/{ADAPTER}", SCENE, "LICENSE",
        ])
    except subprocess.CalledProcessError:
        parser.error(f"the upstream checkout must contain {REVISION}")
    with TemporaryDirectory(prefix="prisma-ifc-wheel-") as temp:
        root = Path(temp)
        with zipfile.ZipFile(io.BytesIO(archive)) as source:
            stage(source, root)
        if args.check:
            verify(root, wheel)
            return
        (root / "pyproject.toml").write_text(METADATA.format(version=VERSION), encoding="utf-8")
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(root), str(root)],
            check=True, env=dict(os.environ, SOURCE_DATE_EPOCH="946684800"),
        )
        with wheel.open("xb") as output:
            output.write((root / wheel_name).read_bytes())
    print(wheel)


if __name__ == "__main__":
    main()
