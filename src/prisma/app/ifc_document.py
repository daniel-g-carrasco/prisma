# SPDX-License-Identifier: GPL-3.0-or-later
"""IFC catalogues and in-memory navigation for the shared MCP document session."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from tempfile import TemporaryDirectory

from .mcp_catalogue import Catalogue, Operation
from .mcp_contracts import INDEX, AccessError


@dataclass
class Models:
    value: list
    navigate: Callable | None = None

    def summary(self):
        return {"models": [{"model": index, "file": item["file"], "revision": item["revision"],
                            "objects": len(item["objects"])} for index, item in enumerate(self.value)]}

    def model(self, number):
        if not 0 <= number < len(self.value):
            raise AccessError("unknown_input")
        return self.value[number]

    def editable(self):
        return False


def objects(document, model):
    for step, obj in document.model(model)["objects"].items():
        yield {"step": int(step), "global_id": obj["guid"], "name": obj["name"], "class": obj["cls"]}


def read_catalogues(paths, folder, *, context):
    from meridiana_ifc.stream import catalogue, scan_source

    tables = []
    for path in paths:
        context.checkpoint()
        with TemporaryDirectory(dir=folder) as work:
            tables.append(catalogue(*scan_source(path, folder=work)))
    return tables


def document(args):
    from .ifc import job_limits
    from .work import Center

    # The parent also owns the extraction root when the worker is stopped.
    with TemporaryDirectory() as folder:
        center = Center()
        try:
            request = ([str(path) for path in args.input], folder)
            handle = center.submit(read_catalogues, request, name="IFC", **job_limits())
            while handle.active:
                center.pump()
                if handle.active:
                    time.sleep(0.01)
            if handle.state != "done":
                raise ValueError("Could not read the IFC catalogue")
            models = Models(handle.result)
        finally:
            center.close()
    return models, catalogue_for(models), "Prisma"


def _move(command, document, **options):
    if command == "select_object" and str(options["step"]) not in document.model(options["model"])["objects"]:
        raise AccessError("unknown_object")
    if not document.navigate(command, options):
        raise AccessError("view_unavailable")
    return {"applied": True}


def catalogue_for(models):
    # Load the native dependencies on the main thread before the Windows stdio loop starts.
    from meridiana_ifc.inspection import property_sets

    def inspect_object(document, model, step):
        data = document.model(model)
        obj = data["objects"].get(str(step))
        if obj is None:
            raise AccessError("unknown_object")
        return {**obj, "sets": [row for _, row in property_sets(data, obj)]}

    reads = [
        Operation("list_objects", "List objects by STEP number in one selected model.",
                  {"model": INDEX}, objects, kind="rows"),
        Operation("inspect_object", "Read properties and quantities in the source units.",
                  {"model": INDEX, "step": INDEX}, inspect_object),
    ]
    if not models.navigate:
        return Catalogue(reads)
    from meridiana_ifc.view_commands import COMMANDS

    tools = {**COMMANDS, "select_object": ("Select a STEP object in one model.", {"model": INDEX, "step": INDEX})}
    return Catalogue(reads + [Operation(key, title, schema, partial(_move, key), kind="view")
                              for key, (title, schema) in tools.items()])


def client():
    from prisma import APP_ID, APP_NAME, SLUG
    from prisma.app import mcp_launch
    from prisma.app.paths import Paths

    cmd, cwd, env = mcp_launch.app_command(package=SLUG, app_id=APP_ID, flatpak_command=SLUG)
    launcher = mcp_launch.install_launcher(Paths.from_env(SLUG, APP_NAME).data / "mcp",
                                           name=APP_NAME, command=cmd, cwd=cwd, env=env,
                                           code_variable="PRISMA_MCP_CODE")
    return mcp_launch.client_command(launcher)
