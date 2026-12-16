# SPDX-License-Identifier: GPL-3.0-or-later
"""Fixed schemas for numerical arrays and geometry exchanged by IFC viewers."""

from functools import cache
from math import prod
from sys import maxsize

import numpy as np


@cache
def _geometry():
    from meridiana_ifc.inspection import PieceIndex
    from meridiana_ifc.stream import Instances
    from meridiana_ifc.viewer_mesh import Model, NoGeometry

    return {
        "ifc.index": (PieceIndex, ("vertices", "faces", "ids", "ends", "low", "high")),
        "ifc.instances": (Instances, ("base", "ids", "offsets")),
        "ifc.model": (Model, ("instance", "catalogue", "pieces", "centre", "low", "high", "piece_count")),
        "ifc.empty": (NoGeometry, ("missing_references",)),
    }


def _numeric(dtype):
    return dtype.fields is None and dtype.kind in "biufcSUmM" and not dtype.hasobject and dtype.itemsize > 0


def encode(value):
    kind = type(value)
    if kind is np.ndarray or isinstance(value, np.generic):
        data = np.asarray(value)
        if not _numeric(data.dtype):
            return None
        contiguous = data if data.flags.c_contiguous else np.ascontiguousarray(data)
        # NumPy's buffer format lacks some fixed-size dtypes (e.g. datetime).
        block = memoryview(contiguous.reshape(-1).view(np.uint8))
        return "scalar" if kind is not np.ndarray else "array", (data.dtype.str, data.shape, block)
    if kind.__module__.partition(".")[0] == "meridiana_ifc":
        for tag, (cls, fields) in _geometry().items():
            if kind is cls:
                return tag, tuple(getattr(value, field) for field in fields)
    return None


def _array(fields):
    dtype, shape, raw = fields
    if (type(dtype) is not str or len(dtype) > 24 or type(shape) is not tuple or len(shape) > 32
            or any(type(n) is not int or not 0 <= n <= maxsize for n in shape)
            or not isinstance(raw, (bytearray, memoryview))):
        raise ValueError("invalid pipe array descriptor")
    dtype = np.dtype(dtype)
    if not _numeric(dtype) or prod(shape) * dtype.itemsize != len(raw):
        raise ValueError("invalid pipe array size or dtype")
    return np.frombuffer(raw, dtype).reshape(shape)


def _matrix(value, dtype):
    return type(value) is np.ndarray and value.dtype == np.dtype(dtype) and value.ndim == 2 and value.shape[1] == 3


def _index(cls, names, fields):
    vertices, faces, ids, ends, low, high = fields
    if (not _matrix(vertices, "<f4") or not _matrix(faces, "<u4") or not len(faces)
            or faces.max() >= len(vertices) or not _matrix(low, "<f4") or not _matrix(high, "<f4")
            or len(low) != (len(faces) + cls.block - 1) // cls.block or low.shape != high.shape
            or not all(type(a) is np.ndarray and a.ndim == 1 and a.dtype == np.dtype("<i8") for a in (ids, ends))
            or len(ids) != len(ends) or not len(ends) or ends[-1] != len(faces)
            or ends[0] <= 0 or np.any(ends[1:] <= ends[:-1])):
        raise ValueError("invalid IFC geometry index")
    # Keep the ranges and bounds already computed in the worker.
    index = object.__new__(cls)
    for name, value in zip(names, fields, strict=True):
        setattr(index, name, value)
    return index


def decode(tag, fields):
    if tag in ("array", "scalar"):
        array = _array(fields)
        if tag == "scalar" and array.ndim != 0:
            raise ValueError("invalid pipe scalar")
        return array if tag == "array" else array[()]
    if tag not in ("ifc.index", "ifc.instances", "ifc.model", "ifc.empty"):
        raise ValueError("unknown pipe record")
    cls, names = _geometry()[tag]
    if type(fields) is not tuple or len(fields) != len(names):
        raise ValueError("invalid IFC pipe record")
    if tag == "ifc.index":
        return _index(cls, names, fields)
    if tag == "ifc.instances":
        base, ids, offsets = fields
        if (type(base) is not _geometry()["ifc.index"][0] or not _matrix(offsets, "<f4")
                or type(ids) is not np.ndarray or ids.dtype != np.dtype("<i8") or ids.shape != (len(offsets),)):
            raise ValueError("invalid IFC instances")
    return cls(*fields)
