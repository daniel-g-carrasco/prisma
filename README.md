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
- With large models, the first piece appears while the rest loads. Navigation keeps the original meshes and colours visible.
- Open **File** for recent models, settings and help. On **Model**, use Ctrl+F to search, Ctrl+B to toggle the section box, Ctrl+M to measure and Ctrl+I for BCF issues. Use Ctrl+R for revision comparison and Ctrl+P for print preview and export. The status bar controls the side panels.
- Drag the view to orbit. Zoom with the wheel, a touchpad pinch or Ctrl and a vertical middle-button drag. Use **Fit scene** to frame all open models.
- Expand a model by building, storey, class and type. Search by name or GlobalId. Choose a result to highlight it in the view, or click a face to reveal its row. Identical file names have separate entries. STEP numbers are local to the model.
- **Isolate** keeps just the selected object visible. **Hide** and **Show** affect that object. **Show all** restores visibility without changing the section box.
- Click an object to see its source model, IFC class, name, STEP number and GlobalId. The **Properties** panel also shows the property sets and quantities supported by the reader, in the file’s own units. The source column lists the defining type when inherited, then the set, member and unit records. In a narrow window switch between **Models** and **Properties**.

## BCF issues

Open **BCF issues** to import BCF 2.1 topics or create one from the current view.
Enter a title and choose **Capture view**. The snapshot includes only the 3D viewport.
Enter an author or leave it blank to use Prisma. Select a topic and viewpoint to reply
or choose **Show viewpoint** with the corresponding models open. Only unique IFC GlobalIds
are matched. For multiple selections Prisma highlights the first match.

**Export** saves all open topics to a new archive. Export before closing the session.
Import adds topics and skips identifiers already open. An unsupported set of clipping planes
stays in the archive and opens without a cut. Measurements are not editable in BCF.
Additional documents, model references, colours and drawing annotations are not forwarded.
Review the text and image contents before sharing. Local paths are rejected on export.

## Measure

Choose **Measure** and pick visible faces, edges, midpoints or corners. Section cuts apply to the picks.
**Point** shows IFC X, Y and Z after placement. **Elevation** shows Z in the same frame.
**Distance** measures a straight line in space. **Angle** takes three points with the vertex at the second.
For **Area**, pick a planar outline and click the first corner again or choose **Finish**.

Lengths use metres to three decimals, areas square metres to three decimals and angles degrees to two decimals.
These increments describe the display. Accuracy depends on model geometry and where you snap.
Click a result to replace its last point. Escape cancels the edit. Backspace takes back a point.
**Clear** removes the measurements. Removing or filtering models clears the measurements. Save a view to keep them.

## Section box

Choose **Section box** and drag a diamond to move a face. **Rotate box** shows the local IFC axes. Drag a coloured ring, or choose X, Y or Z and drag horizontally. Select 1°, 5° or 15° steps, hold Shift for free rotation or enter a signed angle and press Enter. The dashed outline compares the two positions.

**Align to edge or face** previews a cut before you click. For an edge, choose the fixed axis and the side to turn. For a face, choose a side or use the nearest one. **Orient only** keeps the centre fixed. **Place at point** moves the plane to the pick. **Invert** reverses the direction. Esc cancels the gesture. Ctrl+Z and Ctrl+Y undo and redo section changes, including handle drags and resets. Toggle the box off for the full scene.

<p align="center">
  <img src="docs/images/section-box.png" alt="Prisma showing two slabs inside a rotated section box, with diamond handles on its faces" width="380">
</p>

The Linux prototype displaying a synthetic IFC4 model. The diamonds are the handles for adjusting the box.

## Compare revisions

Choose **Compare revisions**, pick the **Previous** and **Current** IFC or IFCZIP files, then select **Compare**.
This reads both files independently and keeps the open scene. Select **Model** to return to it.
Each change has its own row. A moved object with a new finish appears under both **Moved** and **Properties**.
Choose a category, filter the table by text and sort a column. **Export CSV…** writes the matching rows in that
order, with both filenames and STEP numbers, to a new UTF-8 file with semicolon separators.

**Uncertain** lists objects with missing or repeated GlobalIds separately. A STEP number alone never links revisions.
Missing geometry references or an empty model block the comparison. If a body is unsupported, the table flags
unmatched objects on the other side. Review any common XYZ offset before interpreting individual moves. A majority
translation may also be a group move.

## Saved views

Choose **Model > View > Save view** to create a separate `.ifcview` file. It records the camera, projection, oriented section box, hidden objects, selection and completed measurements. Choose a new name for each version.

To restore it, open the same IFC or IFCZIP models, then choose **Model > View > Open view**. Prisma compares the SHA-256 digests of the loaded models. A unique match survives a rename. If a revision is missing, different or ambiguous, the current scene stays in place. The view file contains model names and coordinates. It cannot open paths on its own.

## Local tools

Source builds need the optional `mcp` dependencies. Choose **File > Help > Connect an assistant** in the open viewer. **Read only** exposes the loaded objects and properties. **Read and navigate** also allows selection, camera and section controls. Adding or removing a model ends the connection. An unused code expires after five minutes. Each code accepts one client.

Copy the setup line for your client, then copy the code again and restart the server in the client. Prisma never edits the client configuration. The assistant cannot grant permissions, save files or edit IFC data. Without a window, `python -m prisma --mcp --input model.ifc` offers read-only access.

## Desktop packages

The Windows installer, portable ZIP and Linux Flatpak include the IFC engine. Stable builds appear on the [releases page](https://github.com/daniel-g-carrasco/prisma/releases). To open an IFC, IFCZIP, IFCVIEW or BCFZIP file, choose Prisma from **Open with**. When opening a saved view, select the matching models yourself. The viewer checks their revisions before restoring the view.

On Windows, choose **Help > Check for updates**. The installed viewer verifies the checksum and minisign signature before offering to restart. Save views and export issues before restarting. The portable build links to the releases page.

## Flatpak

For updates through your software centre, use the stable repository once it is published. Check the repository fingerprint here before installing. Direct bundle downloads are independent of this update channel.

## Development status

Prisma grew out of the IFC viewer in [Meridiana](https://github.com/daniel-g-carrasco/meridiana). The standalone viewer uses the shared IFC reader, mesh builder, object inspection and Quick 3D scene, packaged locally from a pinned upstream revision.

The view cube changes orientation. With focus in the view, press P for parallel projection, F to fit or Home to return to the initial direction. Drag with the left button to orbit, the middle button to pan and use the wheel to zoom.

See [Contributing](CONTRIBUTING.md) for source startup and verification on Windows and Linux.

## Licence

Prisma is free software licensed under the [GNU General Public License, version 3 or later](LICENSE).
