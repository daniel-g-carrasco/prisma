# SPDX-License-Identifier: GPL-3.0-or-later
"""Worker pipes carry length-prefixed UTF-8 JSON followed by raw binary blocks."""

from __future__ import annotations

import importlib
import importlib.util
import io
import json
import math
import struct
import threading
from functools import cache
from pathlib import Path, PurePath

HEADER = struct.Struct(">4sII")
MAGIC = b"JOB1"
LIMIT = 1 << 31
METADATA_LIMIT = 128 << 20
READ_CHUNK = 1 << 20
TAG = "$"
NUMBER = (float, int)
COMMANDS = {
    "setup": ((tuple,),), "mode": ((str,), (*NUMBER, type(None))), "job": ((int,), (str,), (bytes,), (tuple,), (int,), (str,)),
    "warm": ((str,),), "stop": ((int,),), "quit": (),
}
EVENTS = {
    "ready": ((int,),), "warmed": (), "progress": ((int,), NUMBER, NUMBER, (str,)),
    "partial": ((int,), (str,), None), "rss": ((int,), (int,)), "done": ((int,), None),
    "stopped": ((int,),), "failed": ((int,), (str,)), "refused": ((int,), (str,)), "memory": ((int,), (int,), (int,)),
}


class WireError(ValueError):
    """The data cannot travel on this pipe."""


@cache
def _types():
    # The optional application adapter is selected locally, never by a packet.
    name = __package__.partition(".")[0] + ".app._wire_types"
    if importlib.util.find_spec(name) is not None:
        return importlib.import_module(name)
    return None


def _parts(value):
    blocks = []

    def block(data, tag):
        blocks.append(memoryview(data).cast("B"))
        return {TAG: tag, "size": len(blocks[-1])}

    def encode(item):
        kind = type(item)
        if item is None or kind in (str, int, bool):
            return item
        if kind is float:
            return item if math.isfinite(item) else {TAG: "float", "value": str(item)}
        if kind is list:
            return [encode(x) for x in item]
        if kind in (tuple, set, frozenset):
            return {TAG: kind.__name__, "value": [encode(x) for x in item]}
        if kind is dict:
            if TAG not in item and all(type(key) is str for key in item):
                return {key: encode(value) for key, value in item.items()}
            return {TAG: "map", "value": [[encode(key), encode(value)] for key, value in item.items()]}
        if kind in (bytes, bytearray):
            return block(item, "bytes")
        if kind is memoryview:
            return block(item, "buffer")
        if isinstance(item, PurePath):
            return {TAG: "path", "value": str(item)}
        adapter = _types()
        if adapter is not None:
            extra = adapter.encode(item)
            if extra is not None:
                name, fields = extra
                return {TAG: "record", "name": name, "value": encode(fields)}
        raise WireError(f"unsupported pipe value: {kind.__name__}")

    try:
        metadata = json.dumps(encode(value), ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")
    except (TypeError, ValueError, RecursionError, OverflowError) as error:
        raise WireError(str(error)) from error
    size = len(metadata) + sum(map(len, blocks))
    if not 0 < len(metadata) <= METADATA_LIMIT or size >= LIMIT:
        raise WireError(f"a message of {size} bytes is too large for the pipe")
    return [HEADER.pack(MAGIC, size, len(metadata)), metadata, *blocks]


def dumps(value):
    """Encode a value once when it will be sent to several workers."""
    return b"".join(_parts(value))


def loads(data):
    """Decode a standalone value, without allowing extra frames."""
    # Read a view so a large binary payload is not copied into a BytesIO buffer.
    rest = memoryview(data)

    def read(size):
        nonlocal rest
        head, rest = rest[:size], rest[size:]
        return head

    value = _read_frame(read)
    if value is _END or rest:
        raise WireError("expected exactly one pipe value")
    return value


def _constant(value):
    raise WireError(f"invalid JSON constant: {value}")


_END = object()


def _read_frame(read):
    head = _exact(read, HEADER.size, at_boundary=True)
    if head is None:
        return _END
    magic, size, metadata_size = HEADER.unpack(head)
    if magic != MAGIC or not 0 < metadata_size <= min(size, METADATA_LIMIT) or size >= LIMIT:
        raise WireError("invalid pipe header")
    remaining = size - metadata_size

    def decode(fields):
        nonlocal remaining
        if TAG not in fields:
            return fields
        kind = fields[TAG]
        if kind in ("bytes", "buffer") and fields.keys() == {TAG, "size"}:
            size = fields["size"]
            if type(size) is not int or not 0 <= size <= remaining:
                raise WireError("invalid pipe block size")
            remaining -= size
            return _exact(read, size, mutable=kind == "buffer")
        if fields.keys() == {TAG, "value"}:
            value = fields["value"]
            if type(value) is list and kind in ("tuple", "set", "frozenset"):
                return {"tuple": tuple, "set": set, "frozenset": frozenset}[kind](value)
            if kind == "map" and type(value) is list:
                return dict(value)
            if kind == "path" and type(value) is str:
                return Path(value)
            if kind == "float" and value in ("nan", "inf", "-inf"):
                return float(value)
        if kind == "record" and fields.keys() == {TAG, "name", "value"}:
            adapter = _types()
            if adapter is not None and type(fields["name"]) is str:
                return adapter.decode(fields["name"], fields["value"])
        raise WireError("unknown or malformed pipe value")

    metadata = _exact(read, metadata_size)
    try:
        value = json.loads(metadata, object_hook=decode, parse_constant=_constant)
    except (TypeError, ValueError, RecursionError, OverflowError, LookupError, AttributeError, ImportError) as error:
        raise WireError(str(error)) from error
    if remaining:
        raise WireError("unused bytes in pipe frame")
    return value


def frames(read, schema):
    """Read recognized messages in order, until EOF at a frame boundary."""
    while (message := _read_frame(read)) is not _END:
        if type(message) is not tuple or not message or type(message[0]) is not str:
            raise WireError("invalid pipe message")
        signature = schema.get(message[0])
        if signature is None or len(signature) != len(message) - 1 or any(
            types is not None and type(value) not in types for types, value in zip(signature, message[1:], strict=True)
        ):
            raise WireError("invalid pipe message fields")
        yield message


def _exact(read, size, *, at_boundary=False, mutable=False):
    first = read(min(size, READ_CHUNK)) if size else b""
    if not first and size and at_boundary:
        return None
    if len(first) == size:
        return bytearray(first) if mutable else bytes(first)
    if not first:
        raise WireError("truncated pipe frame")
    out = io.BytesIO(first.tobytes() if isinstance(first, memoryview) else first)
    out.seek(0, io.SEEK_END)
    offset = len(first)
    while offset < size:
        chunk = read(min(size - offset, READ_CHUNK))
        if not chunk:
            raise WireError("truncated pipe frame")
        out.write(chunk)
        offset += len(chunk)
    return out.getbuffer() if mutable else out.getvalue()


class Writer:
    """Serialize writes from multiple threads, including writes that complete only in part."""

    def __init__(self, write):
        self._write = write
        self._lock = threading.Lock()

    def send(self, message):
        parts = _parts(message)
        with self._lock:
            for part in parts:
                data = memoryview(part)
                while data:
                    written = self._write(data)
                    if not written:
                        raise OSError("pipe write made no progress")
                    data = data[written:]
