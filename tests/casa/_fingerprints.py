# SPDX-License-Identifier: GPL-3.0-or-later
"""The unchanged fingerprint function from comune/tests/test_impronte.py."""
import hashlib


def fingerprint(data: bytes) -> str:
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return hashlib.sha256(data).hexdigest()
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()
