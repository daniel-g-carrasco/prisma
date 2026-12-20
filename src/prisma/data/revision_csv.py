# SPDX-License-Identifier: GPL-3.0-or-later
"""Write a spreadsheet-friendly table without replacing an earlier export."""
import csv

from prisma.data.files import publish_new


class Measurement(str):
    """A number rendered by the ruler using the same precision as the table."""


def _literal(value):
    if isinstance(value, Measurement):
        return str(value)
    # IFC strings are untrusted, even when quoted as CSV.
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def export(path, titles, rows):
    if path.suffix.casefold() != ".csv":
        raise ValueError("Expected CSV")
    with publish_new(path) as output:
        writer = csv.writer(output, delimiter=";")
        writer.writerow(titles)
        for row in rows:
            writer.writerow(map(_literal, row))
