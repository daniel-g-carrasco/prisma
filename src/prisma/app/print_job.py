# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the previewed report in the application's cancellable process bridge."""


def render_pdf(report, page_count, platform, *, context):
    from prisma.desktop import print_report

    context.checkpoint()
    return print_report(report, page_count, platform)
