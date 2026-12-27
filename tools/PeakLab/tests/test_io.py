import csv
import io
import json
import struct
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from peaklab.batch import bundle
from peaklab.models import Batch, Export, Job, Settings, Style
from peaklab.plotting import render
from peaklab.readers import read_data
from peaklab.samples import NAMES, example


def demo(index=2):
    d, s, _ = example(NAMES[index])
    return Job(data=d, settings=s)


class TestReaders(unittest.TestCase):
    def test_delimited_text(self):
        for sep in [",", "\t", "   ", ";"]:
            body = "# test\n" + sep.join(["角度", "强度"]) + "\n0" + sep + "0\n1" + sep + "2e-4\n"
            for encoding in ["gb18030","utf-16","utf-8-sig"]:
                d,s,_=read_data("sample_XRD.txt",body.encode(encoding))
                self.assertEqual(s.kind,"XRD")
                self.assertEqual(d.columns,["角度","强度"])
                self.assertEqual(d.rows[1],[1,.0002])

    def test_extra_columns_and_missing(self):
        data,_,warnings=read_data("d.csv",b'name,x,y,z\na,0,4,5\nb,1,,0\nc,2,8,7\ninvalid')
        self.assertEqual(data.columns,["x","y","z"])
        self.assertEqual(data.rows[1],[1,None,0])
        self.assertTrue(warnings)

    def test_xrdml(self):
        xml=b"""<xrdMeasurements xmlns="urn:sample"><scan><dataPoints>
        <positions axis="2Theta" unit="deg"><startPosition>10</startPosition>
        <endPosition>20</endPosition></positions><counts>4 5 6</counts>
        </dataPoints></scan></xrdMeasurements>"""
        data,_,_=read_data("scan.xrdml",xml)
        self.assertEqual(data.rows,[[10,4],[15,5],[20,6]])
        with self.assertRaises(ValueError):
            read_data("bad.xrdml",b'<!DOCTYPE test>'+xml)
        with self.assertRaises(ValueError):
            read_data("bad.xrdml",xml.replace(b"4 5 6",b""))

    def test_jcamp(self):
        for values in [b"##XYPOINTS=(XY..XY)\n3,10 2,8 1,7",b"##XYDATA=(X++(Y..Y))\n3 10 8 7"]:
            d,s,_=read_data('sample.dx',b'##XUNITS=ppm\n##YFACTOR=0.5\n##DELTAX=-1\n'+values+b'\n##END=')
            self.assertEqual(s.kind,"NMR")
            self.assertEqual(d.rows,[[3,5],[2,4],[1,3.5]])

    def test_reject_invalid(self):
        for name,data in [("a.csv",b"foo"),("a.txt",b"\x00\x01AB"),("a.jdx",b"##TITLE=invalid")]:
            with self.assertRaises(ValueError):
                read_data(name,data)


class TestOutput(unittest.TestCase):
    def test_vector_and_raster(self):
        req=Export(job=demo(),style=Style(width=101.6,height=76.2,dpi=300))
        svg=ET.fromstring(render(req))
        self.assertTrue(svg.tag.endswith("svg"))
        self.assertEqual(svg.get("width"),"288pt")
        req.fmt="png"
        png=render(req)
        self.assertEqual(png[:8],b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II",png[16:24]),(1200,900))
        req.fmt="pdf"
        req.view="residual"
        self.assertTrue(render(req).startswith(b"%PDF-"))
        req.view="matrix"
        req.job=demo(4)
        req.selection=[0,1,2]
        self.assertTrue(render(req).startswith(b"%PDF-"))

    def test_log_ticks_and_vector_cells(self):
        svg = render(Export(job=demo(1), fmt="svg")).decode()
        self.assertNotIn("mathdefault", svg)
        self.assertIn("10⁻", svg)
        matrix = render(Export(job=demo(4), fmt="svg", view="matrix", selection=[0,1,2]))
        self.assertNotIn(b"<image", matrix)

    def test_batch_and_persistence(self):
        bad=demo()
        bad.settings.y=9
        good=demo()
        result=bundle(Batch(jobs=[good,bad,good],overlay=True))
        with ZipFile(io.BytesIO(result)) as z:
            self.assertIsNone(z.testzip())
            self.assertIn("overlay.svg",z.namelist())
            folder="01_GaN_002_RC/"
            self.assertEqual(Settings.model_validate_json(z.read(folder+"settings.json")),good.settings)
            self.assertEqual(Style.model_validate_json(z.read("style.json")),Style())
            self.assertEqual(json.loads(z.read("manifest.json"))["format"],"svg")
            summary=list(csv.reader(io.StringIO(z.read("summary.csv").decode("utf-8-sig"))))
            self.assertEqual(summary[2][2],"error")
            self.assertEqual(summary[3][2],"ok")
            self.assertIn("Residual",z.read(folder+"series.csv").decode("utf-8-sig"))

    def test_unsupported_plot(self):
        with self.assertRaises(ValueError):
            bundle(Batch(jobs=[demo(0),demo(1)],overlay=True))
        with self.assertRaises(ValueError):
            render(Export(job=demo(),fmt="png",style=Style(width=240,height=240,dpi=1200)))
