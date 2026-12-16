# Contributing to Prisma

Prisma opens IFC STEP models through a separately installed shared engine. A source checkout can start the window and run the shell checks before the engine is installed.

## Language

Use English for public documentation, help, metadata, issues, pull requests, commit messages, workflow text, source messages and comments. Add interface translations to the gettext catalogues under `po/`. Preserve existing upstream notices, licences and attributions in shared code and assets.

## Run from source

Use Python 3.12 on Windows or Linux. From the repository root, create an isolated environment.

```sh
python -m venv .venv
```

Activate it with `.\.venv\Scripts\Activate.ps1` in PowerShell, or with `source .venv/bin/activate` on Linux. Then run these commands in the same shell.

```sh
python -m pip install -e ".[dev]"
python tools/compile_po.py --python
python -m prisma
```

Add `--language it` to launch the Italian interface. Use `python -m prisma --help` for the available options. On minimal Linux installations, install the Qt runtime libraries listed in [Checks](.github/workflows/test.yml).

## Enable IFC opening

The current engine wheel is built locally from the Meridiana development Git tree at
`cdb731c67139784b025b841d81315b64ed95e0c1`. You need access to a checkout containing that commit or a wheel built from it.
From the activated Prisma environment, pass that checkout to the builder and install the result.

```sh
python tools/build_ifc_engine.py ../meridiana
python -m pip install ./dist/meridiana_ifc-0.2.0+cdb731c6-py3-none-any.whl
python -m prisma
```

The builder reads the committed Python reader, the separate Qt adapter and the entire Scene3D module directly from Git. It preserves the QML, JavaScript and shaders byte for byte. The default installation and CI still work without the engine. A different engine revision cannot open models in this checkout.

To reproduce the opening check, run the IFC tests with the wheel installed. The tests create synthetic IFCs in a temporary directory and exercise the process bridge, scene placement, nearest-hit selection across files with matching STEP numbers, source identity, and properties. They cover unreadable files and files with missing contour references.

```sh
python -m unittest discover -s tests -p "test_ifc_open.py"
```

For a graphical check, start Prisma normally with a GPU-backed Qt Quick renderer. Use **Open IFC…** and **Add IFC…** for two small IFCs with distinct geometry positions in the same project coordinates. Click each model and check the source and properties. Try to add an invalid IFC and verify that both models and the last selection remain available.

When geometry references are missing, Prisma shows the faces it can read and names the affected model in a warning. If the file has no displayable geometry, Prisma explains why and keeps the open scene and selection. Meridiana uses the same contour reader and reports omissions in its import preview or explains why there is no geometry to import.

Turn on **Section box** and drag one face across both models. Click the remaining geometry to check ownership. Rotate the box, then align it to a visible IFC face. **Reset section** should restore the initial bounds and orientation while retaining the models and selection. Toggle the box off to recover the full view.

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

Prisma currently provides source installation. The wheel does not contain the
IFC engine, and the checks cover PyPI package advisories. The Qt libraries
inside the wheels and any future native distribution require their own
inventory and advisory coverage.

## Architecture

Keep Qt in `src/prisma/gui/`. Put computations in `core/`, formats and persistence in `data/`, and independent services in `app/`. Run expensive work through the shared process bridge in `app/work.py`. Update style values in `style/tokens.toml`, then run `python tools/make_style.py`.

The shared Python modules and Casa sources are tracked by SHA-256 in `impronte/`. Update them from their upstream sources using the upstream manifest tool. The fingerprint tests check the copies from an ordinary Prisma checkout. Third-party licence notices are included with the fonts and icons in `src/prisma/gui/casa/data/`.

## IFC integration

The cancellable process job calls the shared STEP reader, mesh builder, catalogue and triangle index. Prisma converts the indexed positions to the Quick 3D axes and presents the mesh and properties through Casa. Selection uses the same triangles as rendering and carries the model source, model instance, source revision, STEP id and, when unambiguous, GlobalId. The properties panel shows the literal GlobalId provided by the source.

The scene uses one render origin and places the models using their metric coordinates after IFC unit conversion and placements. Models from different coordinate reference systems need alignment before opening. Each successful addition appends render pieces to the scene and keeps the earlier delegates and geometry. The shared section box restricts picking to the same interval used for rendering. Sectioning clips the visible triangles and leaves cut surfaces open. Live MCP window control and packaged distributions remain open.

Both viewers use the same cancellable job. It accepts a STEP file or the first IFC member of an IFCZIP archive, scans independent byte ranges, then sends bounded, indexed geometry batches. The first chunk previews an empty scene. An addition leaves the previous scene available until its catalogue is ready. Translated copies of the same representation can share a GPU instance table. The camera rejects groups outside its field of view. Large models use temporary product boxes during navigation and return to full detail after a pause. When those boxes exceed one batch, the viewer groups neighbouring products while preserving each group’s full extent. Picking always uses the exact indexed faces. Removing one layer keeps the original render origin and the identities of the remaining layers until the scene is empty.

The shared scene uses metres relative to the XY centre and bottom of the first layer, after IFC placement and unit conversion. Scene X, Y, Z correspond to east, up and south. Camera position, target, ray intervals and box limits use this frame. The camera quaternion is scalar-first. A hit includes the original point in source metres and an instance and revision token. Never restore a selection by STEP number alone.

The engine owns the camera, projections, cube, indexed buffers, pick interval, section tools and materials. The Prisma host supplies the theme, input bindings and model properties. Meridiana supplies its own solar lighting and plant geometry. When changing the engine pin, compare both renderers with the upstream synthetic scene pair, including the first object after the second opens.
