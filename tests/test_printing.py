# SPDX-License-Identifier: GPL-3.0-or-later
"""Check physical lengths on rendered output, not just the layout numbers."""

import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import _setup  # noqa: F401
import numpy as np
from PySide6.QtCore import QBuffer, QIODevice, QLocale, QSize
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter
from PySide6.QtPdf import QPdfDocument

from prisma.data.revision_csv import export
from prisma.desktop import restore_report
from prisma.gui.export_phase import ExportController, ExportDocument
from prisma.gui.printing import _tables
from prisma.gui.report_table import PageFurniture
from prisma.gui.view_sheet import Frame, Report, SheetPrinter


def sample():
    image = QImage(800, 600, QImage.Format.Format_ARGB32)
    image.fill(QColor("transparent"))
    with QPainter(image) as painter:
        painter.fillRect(100, 100, 400, 200, QColor("red"))
        painter.fillRect(400, 200, 200, 200, QColor(0, 0, 255, 128))
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    assert image.save(buffer, "PNG")
    return Frame(bytes(buffer.data()), 8 / 6, 6)


def rgba(image):
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    return np.frombuffer(image.constBits(), dtype=np.uint8).reshape(image.height(), image.width(), 4).copy()


class PrintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.furniture = PageFurniture(title="Città · Édificio più alto", subtitle="Proprietà",
                                       foot_left="André Müller", page_of="Pagina {n} di {total}")

    def output(self, report):
        controller = ExportController([ExportDocument("sample", "Sample", ())], lambda *args: report,
                                      restore=restore_report)
        self.addCleanup(controller.close)
        controller.setActive(True)
        self.assertTrue(controller.wait(20000))
        self.assertFalse(controller.problem)
        self.assertGreater(controller.pageCount, 0)
        pdf = QPdfDocument()
        buffer = QBuffer(pdf)
        buffer.setData(report.pdf(controller.pageCount, self.app.platformName()))
        buffer.open(QIODevice.ReadOnly)
        pdf.load(buffer)
        self.assertEqual(pdf.error(), QPdfDocument.Error.None_)
        self.addCleanup(pdf.close)
        self.assertEqual(pdf.pageCount(), len(controller.pages))
        self.assertEqual(pdf.pageCount(), controller.readyPages)
        self.assertIn("Città", "".join(pdf.getAllText(0).text().split()))
        self.assertIn("Müller", "".join(pdf.getAllText(0).text().split()))
        return pdf, next(iter(controller.provider.images.values()))

    def test_scale_transparency_and_margins(self):
        for paper, orientation, w, h in [
            ("A4", "landscape", 297, 210), ("A3", "portrait", 297, 420),
            ("A3", "landscape", 420, 297), ("A4", "portrait", 210, 297),
        ]:
            with self.subTest(paper=paper):
                report = Report(paper, orientation, self.furniture, sample(), "50")
                pdf, preview = self.output(report)
                self.assertEqual(pdf.pageCount(), 1)
                size = pdf.pagePointSize(0)
                self.assertAlmostEqual(size.width() * 25.4 / 72, w, delta=0.2)
                self.assertAlmostEqual(size.height() * 25.4 / 72, h, delta=0.2)
                for image in (preview, pdf.render(0, QSize(w * 8, h * 8))):
                    pixels = rgba(image)
                    red, green, blue = pixels[:, :, :3].transpose(2, 0, 1)
                    y, x = np.where((red > 200) & (green < 50) & (blue < 50))
                    mm = w / image.width()
                    # The red rectangle is 4 m across. Its far half is partly under translucent blue.
                    self.assertAlmostEqual((np.ptp(x) + 1) * mm, 80, delta=0.5)
                    self.assertAlmostEqual((np.ptp(y) + 1) * mm, 40, delta=0.5)
                    self.assertGreater(x.min() * mm, 15)
                    self.assertGreater(y.min() * mm, 26)
                    self.assertLess(x.max() * mm, w - 15)
                    self.assertLess(y.max() * mm, h - 19)
                    self.assertTrue(((red > 95) & (red < 160) & (green < 30) & (blue > 95)).any())

    def test_wrong_printer_orientation_is_refused(self):
        printer = SheetPrinter(Report("A3", "portrait", self.furniture).sheet, pdf=True)
        with self.assertRaises(ValueError):
            printer.check_stock(Report("A3", "landscape", self.furniture).sheet)

    def test_multiple_vector_pages_and_accents(self):
        rows = tuple((f"Proprietà {i}", "Unità di misura · m² · più" * 4) for i in range(145))
        report = Report("A4", "portrait", self.furniture, headers=("Nome", "Valore"), rows=rows)
        pdf, _preview = self.output(report)
        self.assertGreater(pdf.pageCount(), 1)
        self.assertIn("Unità", "".join(pdf.getAllText(0).text().split()))
        self.assertIn("144", "".join(pdf.getAllText(pdf.pageCount() - 1).text().split()))

    def test_selection_and_ruler_snapshots_share_the_exported_rows(self):
        attributes = SimpleNamespace(titles=["Property", "Value", "Source"],
                                     rows=[["Surface", "=AC", "#16"], ["Città", "Torino", "#17"]], order=[1, 0])
        viewer = SimpleNamespace(attributes=attributes, selection={"title": "Édifice"},
                                 identity_rows=[("STEP", "#15")], ruler=SimpleNamespace(rows=[
                                     {"mode": "point", "values": [1, 2, 3], "decimals": 3, "reference": "XYZ IFC", "unit": "m"},
                                     {"mode": "area", "values": [8], "decimals": 3, "reference": "A 3D", "unit": "m²"},
                                 ]))
        tables = _tables(viewer)
        attributes.rows.clear()
        with tempfile.TemporaryDirectory() as folder:
            for key, (titles, rows) in tables.items():
                target = Path(folder) / (key + ".csv")
                export(target, titles, rows)
                with self.assertRaises(FileExistsError):
                    export(target, titles, ())
                with target.open(encoding="utf-8-sig", newline="") as stream:
                    lines = list(csv.reader(stream, delimiter=";"))
                self.assertEqual(lines[0], list(titles))
                if key == "properties":
                    self.assertEqual([line[1] for line in lines[1:]], ["Édifice", "#15", "Torino", "'=AC"])
                else:
                    self.assertEqual([line[1][-1] for line in lines[1:4]], list("XYZ"))
                    self.assertEqual(lines[-1][-2:], ["m²", "A 3D"])

    def test_signed_measurements_are_numbers_but_ifc_cells_are_text(self):
        previous = QLocale()
        self.addCleanup(QLocale.setDefault, previous)
        viewer = SimpleNamespace(attributes=SimpleNamespace(titles=[]), selection={}, ruler=SimpleNamespace(rows=[
            {"mode": "point", "values": [-1.25, 1.25, -5], "decimals": 2, "reference": "-1+2", "unit": "m"},
            {"mode": "elevation", "values": [-1.25], "decimals": 2, "reference": "=2+3", "unit": "m"},
        ]))
        for lang, sep in (("it_IT", ","), ("en_GB", ".")):
            QLocale.setDefault(QLocale(lang))
            with self.subTest(locale=lang), tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / "values.csv"
                titles, rows = _tables(viewer)["measures"]
                export(target, titles, rows)
                with target.open(encoding="utf-8-sig", newline="") as stream:
                    cells = list(csv.reader(stream, delimiter=";"))[1:]
                self.assertEqual([r[2] for r in cells], [r[2] for r in rows])
                self.assertEqual([r[2] for r in cells], [f"-1{sep}25", f"1{sep}25", f"-5{sep}00", f"-1{sep}25"])
                self.assertEqual([cells[0][-1], cells[-1][-1]], ["'-1+2", "'=2+3"])

    def test_oversize_is_not_rescaled_and_perspective_has_no_scale(self):
        report = Report("A4", "portrait", self.furniture, sample(), "10")
        with self.assertRaises(ValueError):
            report.document()
        self.assertIsNone(Frame(b"", 1.5, None).placement(report.sheet, "50")[1])
