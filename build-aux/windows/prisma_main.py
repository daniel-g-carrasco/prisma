# SPDX-License-Identifier: GPL-3.0-or-later
"""Frozen desktop and private process entry points."""

import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    if sys.argv[1:3] == ["-m", "prisma.app.workers.worker"]:
        from prisma.app.workers.worker import main

        main(sys.argv[2:])
    else:
        from prisma.cli import main

        raise SystemExit(main())
