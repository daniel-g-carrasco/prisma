# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop entry points. Load Qt only in the process using it."""


def restore_report(**values):
    from prisma.gui.report_table import PageFurniture
    from prisma.gui.view_sheet import Frame, Report

    return Report(**{
        **values,
        "frame": Frame(**values["frame"]) if values["frame"] else None,
        "furniture": PageFurniture(**values["furniture"]),
    })


def print_report(values, page_count, platform):
    return restore_report(**values).pdf(page_count, platform)
