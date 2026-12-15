# SPDX-License-Identifier: GPL-3.0-or-later
"""The source launcher and its isolated smoke mode."""

import argparse
import os
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory

from prisma import APP_ID, APP_NAME, __version__


def isolate(root: Path) -> None:
    for key in (
        "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TMP", "TEMP",
        "XDG_CONFIG_HOME", "XDG_STATE_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR",
    ):
        folder = root / key.lower()
        folder.mkdir(mode=0o700)
        os.environ[key] = str(folder)
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["QT_QPA_PLATFORMTHEME"] = "offscreen"
    os.environ["QT_NO_XDG_DESKTOP_PORTAL"] = "1"
    os.environ["QML_DISABLE_DISK_CACHE"] = "1"
    os.environ["QT_QUICK_BACKEND"] = "software"
    font_folder = root / "qpa-fonts"
    font_folder.mkdir()
    os.environ["QT_QPA_FONTDIR"] = str(font_folder)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="prisma", description="Prisma IFC viewer.")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--language", choices=("en", "it"), default="en", help="interface language (default: en)")
    parser.add_argument("--smoke-test", action="store_true", help="start and close the window offscreen")
    parser.add_argument("--mcp", action="store_true", help="read IFC properties over local stdio")
    parser.add_argument("--input", type=Path, action="append", help="IFC to authorize for MCP (repeat as needed)")
    args = parser.parse_args(argv)
    if args.mcp:
        from prisma.app import mcp_launch
        from prisma.app.ifc import engine_available
        from prisma.app.ifc_document import document

        if args.smoke_test or not args.input:
            parser.error("--mcp requires --input and cannot run a window")
        if not engine_available():
            parser.error("Install the shared IFC wheel first.")
        command = ["--mcp"]
        for path in args.input:
            if not path.is_file() or path.suffix.lower() not in (".ifc", ".ifczip"):
                parser.error("Choose existing IFC or IFCZIP files.")
            command.extend(["--input", str(path.resolve())])
        try:
            return mcp_launch.main(command, app_id=APP_ID, name=APP_NAME,
                                   code_variable="PRISMA_MCP_CODE", document=document)
        except (OSError, ValueError):
            parser.error("Could not read the selected IFC files.")
    if args.input:
        parser.error("--input requires --mcp")
    profile_context = TemporaryDirectory(prefix="prisma-smoke-") if args.smoke_test else nullcontext()
    with profile_context as profile:
        if profile is not None:
            isolate(Path(profile))
        from prisma.gui.application import run

        return run(args.language, smoke=args.smoke_test)
