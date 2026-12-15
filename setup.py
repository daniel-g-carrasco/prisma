"""Include the application and Casa translations when installing a wheel."""
from pathlib import Path
from runpy import run_path
from shutil import copytree
from tempfile import TemporaryDirectory

from setuptools import setup
from setuptools.command.build_py import build_py

ROOT = Path(__file__).parent.resolve()


class BuildPy(build_py):
    def run(self):
        super().run()
        if self.editable_mode:
            return
        compiler = run_path(str(ROOT / "tools/compile_po.py"))
        with TemporaryDirectory() as temp:
            tree = Path(temp)
            copytree(ROOT / "po", tree / "po")
            source = tree / "src/prisma"
            source.mkdir(parents=True)
            (source / "__init__.py").write_bytes((ROOT / "src/prisma/__init__.py").read_bytes())
            copytree(ROOT / "src/prisma/gui/qml", source / "gui/qml")
            compiler["compile_all"](source / "locale", python=True, root=tree)
            copytree(source, Path(self.build_lib) / "prisma", dirs_exist_ok=True)


setup(cmdclass={"build_py": BuildPy})
