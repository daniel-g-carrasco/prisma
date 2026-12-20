# SPDX-License-Identifier: GPL-3.0-or-later
"""Prisma records extending the shared geometry channel."""

from functools import cache

from . import _wire_ifc


@cache
def _records(*, tree_only=False):
    from meridiana_ifc.directory import Directory

    # Streaming the first IFC tree must not import the BCF camera stack on the pipe reader.
    tree = {"tree": (Directory, ("groups", "paths", "search", "leaves"))}
    if tree_only:
        return tree

    from meridiana_ifc.bcf import Comment, Topic
    from meridiana_ifc.bcf_view import Viewpoint
    from meridiana_ifc.revisions import Change, Report

    return {
        **tree,
        "change": (Change, ("kind", "guid", "name", "cls", "before", "after", "detail")),
        "comparison": (Report, ("counts", "missing", "omitted", "changes", "offset")),
        "comment": (Comment, ("text", "author", "view", "guid", "date", "modified", "editor")),
        "topic": (Topic, ("title", "author", "guid", "date", "kind", "status", "details",
                          "comments", "viewpoints", "warnings")),
        "viewpoint": (Viewpoint, ("guid", "snapshot", "viewport", "selected", "visible",
                                  "exceptions", "warnings", "extra_planes")),
    }


def encode(value):
    record = _wire_ifc.encode(value)
    if record is not None:
        if record[0] == "ifc.model" and value.directory is not None:
            return "indexed", (record[1], value.directory)
        return record
    if type(value).__module__.startswith("meridiana_ifc."):
        from meridiana_ifc.directory import Directory
        from meridiana_ifc.ifc_scan import Ref

        if type(value) is Ref:
            return "step", (int(value),)
        for tag, (cls, names) in _records(tree_only=type(value) is Directory).items():
            if type(value) is cls:
                return tag, tuple(getattr(value, name) for name in names)
    return None


def decode(tag, fields):
    if tag.startswith("ifc.") or tag in ("array", "scalar"):
        return _wire_ifc.decode(tag, fields)
    if type(fields) is not tuple:
        raise ValueError("Invalid viewer record")
    if tag == "step":
        from meridiana_ifc.ifc_scan import Ref

        if len(fields) != 1 or type(fields[0]) is not int:
            raise ValueError("Invalid STEP reference")
        return Ref(fields[0])
    records = _records(tree_only=tag in ("indexed", "tree"))
    if tag == "indexed":
        data, tree = fields
        if type(tree) is not records["tree"][0]:
            raise ValueError("Invalid model directory")
        model = _wire_ifc.decode("ifc.model", data)
        model.directory = tree
        return model
    if tag not in records:
        raise ValueError("Unknown viewer record")
    cls, names = records[tag]
    if len(fields) != len(names):
        raise ValueError("Invalid viewer record length")
    if tag == "tree":
        groups, paths, search, leaves = fields
        if (type(groups) is not list or not groups or any(type(d) is not dict for d in (paths, search, leaves))
                or any(type(row) is not list or any(type(child) is not int or not i < child < len(groups)
                       for child, _ in row) for i, row in enumerate(groups))):
            raise ValueError("Invalid model directory")
        tree = cls({})
        tree.groups, tree.paths, tree.search, tree.leaves = fields
        return tree
    return cls(*fields)
