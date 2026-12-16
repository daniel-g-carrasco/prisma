<h1 align="center">
  <img src="data/icons/hicolor/scalable/apps/io.github.daniel_g_carrasco.prisma.svg" alt="" width="64" height="64" align="absmiddle">
  Prisma
</h1>

<p align="center">
  Open IFC models together, inspect their objects and cut sections through the scene.
</p>

<p align="center">
  <a href="#explore-a-model">Explore a model</a> ·
  <a href="#section-box">Section box</a> ·
  <a href="#development-status">Development status</a> ·
  <a href="CONTRIBUTING.md">Contributing</a> ·
  <a href="LICENSE">Licence</a>
</p>

Prisma is a desktop viewer in development for **Industry Foundation Classes (IFC)** models on Windows and Linux. It reads the source IFC files without modifying them.

## Explore a model

- Choose **Open IFC…** for the first model, then use **Add IFC…** to display another model alongside it. Choose an IFC file or an IFCZIP archive containing one IFC file. Use files that share the same project coordinates. If adding a file fails, the scene and selection stay available.
- Choose **Remove model** and select a name to unload just that model. The source stays on disk.
- With large models, the first piece appears while the rest loads. During navigation you may see simplified boxes until the camera stops.
- Drag the view to orbit, scroll to zoom, or use **Fit scene** to frame all open models.
- Click an object to see its source model, IFC class, name, STEP number and GlobalId. The **Properties** panel also shows the property sets and quantities supported by the reader, in the file’s own units.

## Section box

Choose **Section box** and drag a diamond to move a face. **Rotate box** shows the local IFC axes. Drag a coloured ring, or choose X, Y or Z and drag horizontally. Select 1°, 5° or 15° steps, hold Shift for free rotation or enter a signed angle and press Enter. The dashed outline compares the two positions.

**Align to edge or face** previews a cut before you click. For an edge, choose the fixed axis and the side to turn. For a face, choose a side or use the nearest one. **Orient only** keeps the centre fixed. **Place at point** moves the plane to the pick. **Invert** reverses the direction. Esc cancels the gesture. Ctrl+Z and Ctrl+Y undo and redo section changes, including handle drags and resets. Toggle the box off for the full scene.

<p align="center">
  <img src="docs/images/section-box.png" alt="Prisma showing two slabs inside a rotated section box, with diamond handles on its faces" width="380">
</p>

The Linux prototype displaying a synthetic IFC4 model. The diamonds are the handles for adjusting the box.

## Local tools

The optional local **Model Context Protocol (MCP)** service reads the IFC files chosen on the command line. It lists objects and reads property sets in a separate session. The standalone app does not expose live camera or section controls over MCP.

## Development status

Prisma grew out of the IFC viewer in [Meridiana](https://github.com/daniel-g-carrasco/meridiana). The standalone viewer uses the shared IFC reader, mesh builder, object inspection and Quick 3D scene, packaged locally from a pinned upstream revision.

The English and Italian source builds open, inspect and section multiple IFC STEP models when the shared wheel is installed. The view cube changes orientation. With focus in the view, press P for parallel projection, F to fit or Home to return to the initial direction. Drag with the left button to orbit, the middle button to pan and use the wheel to zoom. There is no standalone installer yet.

See [Contributing](CONTRIBUTING.md) for source startup and verification on Windows and Linux.

## Licence

Prisma is free software licensed under the [GNU General Public License, version 3 or later](LICENSE).
