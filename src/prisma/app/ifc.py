# SPDX-License-Identifier: GPL-3.0-or-later
"""Load and inspect a model using the shared IFC engine."""

from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

from .engine_version import VERSION as ENGINE_VERSION


def job_limits():
    """One budget per import, comparison or catalogue, including child processes."""
    from prisma.core.compute import procmem

    return {"memory": procmem.limit(), "timeout": 15 * 60}


def engine_qml_path():
    try:
        engine = distribution("meridiana-ifc")
    except PackageNotFoundError:
        return None
    path = Path(engine.locate_file("meridiana_ifc_qt/qml"))
    return path if engine.version == ENGINE_VERSION and (path / "Scene3D/qmldir").is_file() else None


def engine_available():
    return engine_qml_path() is not None


def Scene(*, ground=False):
    from meridiana_ifc.viewer_mesh import Scene as SharedScene

    return SharedScene(ground=ground)


def open_model(path, publish=False, folder=None, *, context):
    from meridiana_ifc.viewer_mesh import open_model as load

    return load(path, publish, folder, context=context, browse=True, motion_boxes=False)
