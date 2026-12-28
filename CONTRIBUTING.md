# Contributing to Prisma

The repository includes the shared IFC reader and 3D scene as a pinned, pure Python wheel. Both desktop packages install it at build time.

## Language

Use English for public documentation, help, metadata, issues, pull requests, commit messages, workflow text, source messages and comments. Add interface translations to the gettext catalogues under `po/`. Preserve existing upstream notices, licences and attributions in shared code and assets.

## Run from source

Use Python 3.12 on Windows or Linux. From the repository root, create an isolated environment.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell, or with `source .venv/bin/activate` on Linux. Then run these commands in the same shell.

```sh
python -m pip install -e ".[dev,mcp]" -r build-aux/geometry.txt
python -m pip install --no-deps --require-hashes -r build-aux/engine.txt
python -m pip check
python tools/compile_po.py --python
python -m prisma
```

Add `--language it` to launch the Italian interface. Use `python -m prisma --help` for the available options. On minimal Linux installations, install the Qt runtime libraries listed in [Checks](.github/workflows/test.yml).

## Desktop packages

Run the [desktop build](.github/workflows/build.yml) manually for unsigned artifacts. Only a stable version tag matching both version declarations invokes the [release workflow](.github/workflows/release.yml). It checks the inventories, signs each file with minisign, includes the release tag in the signed comment and verifies the signatures before publication. A separate publisher imports the verified bundle into the shared Flatpak repository.
For a new installation from that repository, use the `neitela` remote with the descriptor `https://flatpak.neitela.com/neitela.flatpakrepo`. If you already have the `neistar` remote, keep using it without adding `neitela`.

Protect main and stable tags. Require reviewers for the release environment and keep MINISIGN_SECRET_KEY in that environment only. The verification key comes from the approved app revision. The shared publisher manages the repository signing key. Both signed desktop file lists include native libraries. The separate signing tool record identifies the binaries used. These lists provide traceability only, with no OSV coverage for native libraries.

For a Windows build, start in a clean CPython 3.12 x64 environment with Inno Setup 6 on PATH. The lock includes PyInstaller, the build backend and the desktop dependencies. Review changes to the lock and the platform inventories together.

```powershell
python -m pip install --only-binary=:all: --require-hashes -r build-aux/windows/requirements.txt -r build-aux/engine.txt
python -m pip install --no-deps --no-build-isolation -e ".[mcp]"
python -m pip check
python tools/compile_po.py --python
python -m PyInstaller build-aux/windows/prisma.spec
$version = python -c "from prisma import __version__;print(__version__)"
ISCC "/DAppVersion=$version" build-aux/windows/prisma.iss
```

For an isolated test, compile again with `/DTestBuild=1 /Fprisma-prova` to omit registry entries and shortcuts. Run `python tools/check_installer.py dist/prisma-prova.exe NEW_TEST_DIRECTORY`. The hosted Windows runner also checks the registered Open With commands in a disposable profile.

The Linux manifest uses KDE 6.11. Build with `flatpak-builder --user --default-branch=stable --repo=repo build-dir build-aux/flatpak/io.github.daniel_g_carrasco.prisma.yml`. The launcher selects the packaged Qt libraries and QML plugins. The desktop entry uses Flatpak file forwarding. For either installed package, `--smoke-test -- MODEL.ifc` exercises the worker, the model and the viewport in an isolated offscreen window.

## Refresh the shared engine

To rebuild the wheel, use `python tools/build_ifc_engine.py ../meridiana` with the Git revision in `src/prisma/app/engine_version.py`. Only maintainers refreshing the pin need that upstream tree. The wheel contains the Python sources, Qt adapter, Scene3D module and licence. Check the archive contents, replace the wheel in `build-aux/flatpak/` and update its SHA-256 in `build-aux/engine.txt` and `python3-meridiana-ifc.json` together. Check the geometry requirements and the data-only worker schemas when advancing the pin.

To reproduce the opening check, run the IFC tests with the wheel installed. The tests create synthetic IFCs in a temporary directory and exercise the process bridge, scene placement, nearest-hit selection across files with matching STEP numbers, source identity, and properties. They cover unreadable files and files with missing contour references.

```sh
python -m unittest discover -s tests -p "test_ifc_open.py"
```

For a graphical check, start Prisma normally with a GPU-backed Qt Quick renderer. Use **Open IFC…** and **Add IFC…** for two small IFCs with distinct geometry positions in the same project coordinates. Click each model and check the source and properties. Try to add an invalid IFC and verify that both models and the last selection remain available.

When geometry references are missing, Prisma shows the faces it can read and names the affected model in a warning. If the file has no displayable geometry, Prisma explains why and keeps the open scene and selection. Meridiana uses the same contour reader and reports omissions in its import preview or explains why there is no geometry to import.

Turn on **Section box** and drag one face across both models. Click the remaining geometry to check ownership. Rotate the box, then align it to a visible IFC face. **Reset section** should restore the initial bounds and orientation while retaining the models and selection. Toggle the box off to recover the full view.

## Check revisions

Run the viewer tests above with the pattern "test_revisions.py" for the process, filtering and export checks.
The upstream test_ifc_revisions module exercises metric conversion, tessellation, origin changes and uncertain matches.

The engine reads supported products sequentially in two scans. It compares geometry in local metric coordinates
using bounds, surface area, first and second moments and the distribution of normals. These signatures tolerate
different diagonals on planar faces but can miss distinct shapes with the same moments. Translation uses the
world-space centre, or placement for a resized or rotated object. The movement tolerance is 0.1 mm.
A single IfcMapConversion contributes its origin. Rotated or scaled map grids require prior alignment.
A shared shift of a strict majority of at least two matched products is reported separately and subtracted.
Properties cover the viewer's identity fields, direct and inherited sets and quantities. SI prefixes and
conversion-based measures use base units. Free text is compared literally.

## Read IFC properties over stdio

With the shared wheel installed, install the optional dependencies with `python -m pip install -e ".[mcp]"`.
Launch `python -m prisma --mcp --input first.ifc --input second.ifc` from a local client. The process opens only those models, without Qt. Call `open_document` and use the returned context with `list_objects` (zero-based model index) and `inspect_object` (model index and STEP number). The snapshot lasts until the process exits. Restart it after changing a source file. Do not send private model content to external clients.

## Verify changes

Run these checks after compiling the catalogues. The automated tests and smoke command use the offscreen Qt platform and temporary profiles.

```sh
python tools/check_public.py
python tools/check_telaio.py
python tools/compile_po.py --check
python tools/make_style.py --check
python -m ruff check .
python -m unittest discover -s tests -p "test_*.py"
prisma --smoke-test
```

`check_public.py` checks the Git index. Stage the intended changes before running it. [Checks](.github/workflows/test.yml) runs on Windows and Linux and also exercises the Linux source launcher.

## Package and security checks

[Security](.github/workflows/security.yml) runs Ruff security rules on the
Python source and Gitleaks with redacted values on pull request commits.
[Package inventory](.github/workflows/inventory.yml) builds the current
Prisma wheel, installs it in a clean Python 3.12 environment on Windows and
Linux, and smoke-tests it from outside the checkout. The inventory binds the
wheel digest and build commit to the dependencies installed on each runner.
The weekly check reruns the dependency resolution and queries OSV for PyPI
advisories.

The Python package alone requires the engine installation above. The desktop build inventories Windows dependencies and the packages and runtime of the Flatpak. PyPI advisory checks do not cover every native library inside a wheel.

## Architecture

Keep Qt in `src/prisma/gui/`. Put computations in `core/`, formats and persistence in `data/`, and independent services in `app/`. Run expensive work through the shared process bridge in `app/work.py`. Update style values in `style/tokens.toml`, then run `python tools/make_style.py`.

The shared Python modules and Casa sources are tracked by SHA-256 in `impronte/`. Update them from their upstream sources using the upstream manifest tool. The fingerprint tests check the copies from an ordinary Prisma checkout. Third-party licence notices are included with the fonts and icons in `src/prisma/gui/casa/data/`.

## IFC integration

The cancellable process job calls the shared STEP reader, mesh builder, catalogue and triangle index. Prisma converts the indexed positions to the Quick 3D axes and presents the mesh and properties through Casa. Selection uses the same triangles as rendering and carries the model source, model instance, source revision, STEP id and, when unambiguous, GlobalId. The properties panel shows the literal GlobalId provided by the source.

The scene uses one render origin and places the models using their metric coordinates after IFC unit conversion and placements. Models from different coordinate reference systems need alignment before opening. Each successful addition appends render pieces to the scene and keeps the earlier delegates and geometry. The shared section box restricts picking to the same interval used for rendering. Sectioning clips the visible triangles and leaves cut surfaces open.

To control a live viewer, choose File > Help > Connect an assistant and grant navigation. Use `python -m prisma --mcp --window clipboard` with the code supplied by the window. To print a setup command, use `python -m prisma --mcp-config codex` or `--mcp-config claude-code`. Send the current context with `select_object`, `fit_scene`, `orient_view`, `set_projection`, `set_section`, `reset_section`, `rotate_section` and `align_section`. These tools only affect the current window. The client cannot request session trust.

The shared engine validates `.ifcview` documents against loaded revisions before applying any state. Camera and section coordinates are relative to the stored origin. Measurement points use metric IFC coordinates. Reordering the same models can change the origin, so the engine translates the camera and box on restore.

Both viewers use the same cancellable job. It accepts a STEP file or the first IFC member of an IFCZIP archive, scans independent byte ranges, then sends bounded, indexed geometry batches. The first chunk previews an empty scene. An addition leaves the previous scene available until its catalogue is ready. Translated copies of the same representation can share a GPU instance table. The camera rejects groups outside its field of view. Large models use temporary product boxes during navigation and return to full detail after a pause. When those boxes exceed one batch, the viewer groups neighbouring products while preserving each group’s full extent. Picking always uses the exact indexed faces. Removing one layer keeps the original render origin and the identities of the remaining layers until the scene is empty.

The shared scene uses metres relative to the XY centre and bottom of the first layer, after IFC placement and unit conversion. Scene X, Y, Z correspond to east, up and south. Camera position, target, ray intervals and box limits use this frame. The camera quaternion is scalar-first. A hit includes the original point in source metres and an instance and revision token. Never restore a selection by STEP number alone.

The engine owns the camera, projections, cube, indexed buffers, pick interval, section tools and materials. SceneNavigation owns gesture routing, speed, animation, pivots and shortcuts. The Prisma host supplies the theme, Casa input surface and model properties. View > 3D navigation chooses the same profiles as Meridiana. With the section box active, double-click a diamond or use Look at section to face the cut. Escape restores the previous camera. Meridiana supplies its own solar lighting and plant geometry. When changing the engine pin, compare both renderers with the upstream synthetic scene pair, including the first object after the second opens.
