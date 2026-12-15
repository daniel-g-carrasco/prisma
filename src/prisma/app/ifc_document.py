# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only IFC catalogues for the shared MCP document session."""

from dataclasses import dataclass

from .mcp_catalogue import Catalogue, Operation
from .mcp_contracts import INDEX, AccessError


@dataclass
class Models:
    value: list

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


def inspect_object(document, model, step):
    data = document.model(model)
    obj = data["objects"].get(str(step))
    if obj is None:
        raise AccessError("unknown_object")
    return {**obj, "sets": [data["sets"][key] for key in obj["sets"]]}


def document(args):
    from meridiana_ifc.stream import catalogue, scan_source

    models = Models([catalogue(*scan_source(path)) for path in args.input])
    operations = Catalogue([
        Operation("list_objects", "List objects by STEP number in one selected model.",
                  {"model": INDEX}, objects, kind="rows"),
        Operation("inspect_object", "Read properties and quantities in the source units.",
                  {"model": INDEX, "step": INDEX}, inspect_object),
    ])
    return models, operations, "Prisma"
