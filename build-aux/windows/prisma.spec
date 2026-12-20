# SPDX-License-Identifier: GPL-3.0-or-later
"""One-folder Qt Quick bundle, including the matching application sources."""
from pathlib import Path
from PyInstaller.utils.hooks import copy_metadata
from runpy import run_path
import sys
import json
from importlib import metadata
import tempfile
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parents[1]
PACKAGE = 'prisma'
sys.path.insert(0, str(ROOT / 'src'))
datas = collect_data_files(PACKAGE, include_py_files=True)
datas += [(str(ROOT / 'locale'), 'share/locale'),
          (str(ROOT / 'data/icons'), 'share/icons'),
          (str(ROOT / 'LICENSE'), 'share/licenses'),
          (str(ROOT / 'po'), 'share/sources/po'),
          (str(ROOT / 'src'), 'share/sources/src'),
          (str(ROOT / 'style'), 'share/sources/style'),
          (str(ROOT / 'tools'), 'share/sources/tools'),
          (str(ROOT / 'impronte'), 'share/sources/impronte'),
          (str(ROOT / 'build-aux'), 'share/sources/build-aux'),
          (str(ROOT / 'tests'), 'share/sources/tests'),
          (str(ROOT / 'bin'), 'share/sources/bin'),
          (str(ROOT / 'pyproject.toml'), 'share/sources')]
pin = run_path(str(ROOT / 'src/prisma/app/engine_version.py'))
if metadata.version('meridiana-ifc') != pin['VERSION']:
    sys.exit('Install the pinned IFC engine before freezing')
datas += copy_metadata('meridiana-ifc')
for package in ('meridiana_ifc', 'meridiana_ifc_qt'):
    datas += collect_data_files(package, include_py_files=True)
notices = []
for name in sorted({dist.name for dist in metadata.distributions()
                    if dist.name.lower() not in {'pip', 'ruff', 'prisma'}}):
    distribution = metadata.distribution(name)
    notices.append({'name': name, 'version': distribution.version,
                    'project_urls': distribution.metadata.get_all('Project-URL', []),
                    'homepage': distribution.metadata.get('Home-page', '')})
    for file in distribution.files or []:
        if ('licenses' in file.parts and file.parts[0].endswith('.dist-info')
                and distribution.locate_file(file).is_file()):
            datas.append((str(distribution.locate_file(file)), 'share/licenses/' + name + '/' + file.parent.as_posix()))
(ROOT / 'build').mkdir(exist_ok=True)
notice = Path(tempfile.mkdtemp(prefix='notices-', dir=ROOT / 'build')) / 'DEPENDENCIES.json'
notice.write_text(json.dumps(notices, indent=2), encoding='utf8')
datas.append((str(notice), 'share/licenses'))
python_license = Path(sys.base_prefix) / 'LICENSE.txt'
if not python_license.is_file():
    sys.exit('The Python distribution license is missing')
datas.append((str(python_license), 'share/licenses/Python'))
a = Analysis([str(ROOT / 'build-aux/windows/prisma_main.py')],
             pathex=[str(ROOT / 'src')], datas=datas,
             hiddenimports=collect_submodules(PACKAGE) + collect_submodules('meridiana_ifc')
             + collect_submodules('meridiana_ifc_qt') + ['PySide6.QtQuick3D', 'PySide6.QtSvg', 'PySide6.QtQuick', 'PySide6.QtQuickControls2', 'PySide6.QtNetwork'],
             excludes=['tkinter', 'gi', 'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineQuick', 'PySide6.QtWebEngineWidgets'], noarchive=False)
# Developer caches can embed local paths. Never ship them with the sources.
a.datas = [item for item in a.datas
           if not any(part in {'.ruff_cache', '__pycache__'} or part.endswith('.egg-info')
                      for part in Path(item[0]).parts)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='Prisma',
          icon=str(ROOT / 'build-aux/windows/prisma.ico'),
          console=False, disable_windowed_traceback=False)
coll = COLLECT(exe, a.binaries, a.datas, name='Prisma')
