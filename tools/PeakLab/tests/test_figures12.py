"""Check physical dimensions, layout and experimental units using exported files."""
from io import BytesIO
import json
import math
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pdfplumber
from PIL import Image
from peaklab.publication import Figure, Item, asset, prepare, assemble, render
from peaklab.provenance import verify_package
from peaklab.lineage import figure_spec
from test_record import source


def specimen(i=0,unit="counts",kind="XPS"):
    center=280+2*i
    raw="\n".join(f"{center+j/10},{4+(i+1)*12*math.exp(-.5*(j/7)**2)}" for j in range(-55,56))
    return Item(key=f"s{i}",source=source(kind,raw.encode(),centers=[center],eta=0,width=1.65,y_unit=unit))


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=[specimen(i) for i in range(5)]
        cls.records=prepare(cls.items)

    def spec(self,n,**kw):
        return Figure(key="test",keys=[s.key for s in self.items[:n]],caption="Depth series",dpi=300,**kw)

    def test_leading_panel_and_dimensions(self):
        f=self.spec(3,titles=["Survey","Start","End"],height=138,editable=True)
        details=asset(f,self.items[:3],"preview")["layout"]
        a,b,c=details["rects"]
        self.assertTrue(a[1]>b[1]+b[3] and a[2]>1.8*b[2])
        self.assertAlmostEqual(b[1],c[1],places=5)
        data=asset(f,self.items[:3],"zip")
        self.assertEqual(verify_package(BytesIO(data))['trace']['figures'][0]['keys'],f.keys)
        with ZipFile(BytesIO(data)) as z:
            layout=json.loads(z.read("layout.json"))
            self.assertEqual(layout["arrangement"],"lead")
            self.assertEqual(layout["figure"]["titles"],f.titles)
            svg=ET.fromstring(z.read("figure.svg"))
            self.assertTrue(set(f.titles)<={x.text for x in svg.iter("{http://www.w3.org/2000/svg}text")})
            with pdfplumber.open(BytesIO(z.read("figure.pdf"))) as pdf:
                for length, mm in zip([pdf.pages[0].width,pdf.pages[0].height],[183,138]):
                    self.assertAlmostEqual(length*25.4/72,mm,delta=.01)
            with Image.open(BytesIO(z.read("figure.png"))) as img:
                for px, mm in zip(img.size,[183,138]):
                    self.assertAlmostEqual(px,mm*300/25.4,delta=1)
        self.assertFalse(any(p.title for _,ps,_ in self.records.values() for p in ps))

    def test_five_and_row(self):
        for n,c in [(3,3),(5,2),(4,2)]:
            f=self.spec(n,columns=c)
            p=assemble(f,self.records)
            info=render(p,"preview")
            self.assertEqual(len(info["rects"]),n)
            self.assertLessEqual(p.design.height,170)
            if n==3:
                self.assertAlmostEqual(info["rects"][0][1],info["rects"][2][1],places=5)
        self.assertIn("170",asset(self.spec(2,height=177),self.items[:2],"preview")["layout"]["warnings"][0])

    def test_shared_preserves_reverse(self):
        f=self.spec(3,shared="xy")
        limits=render(assemble(f,self.records),"preview")["limits"]
        self.assertEqual(limits,[limits[0]]*3)
        self.assertGreater(limits[0]["x"][0],289)
        self.assertLess(limits[0]["x"][1],275)
        self.assertGreater(limits[0]["y"][1],39)
        other = [self.items[0],specimen(1,"mV")]
        with self.assertRaisesRegex(ValueError,"单位"):
            asset(self.spec(2,shared="y"),other,"preview")
        with self.assertRaisesRegex(ValueError,"同类"):
            asset(self.spec(2,shared="x"),[self.items[0],specimen(1,kind="Raman")],"preview")

    def test_limits_and_legacy(self):
        self.assertEqual(set(figure_spec(self.spec(2))),{"key","caption","keys","dpi","width","palette"})
        for f in [self.spec(3,width=89),self.spec(5,height=90),self.spec(2,titles=["one"]),
                  self.spec(3,columns=1),self.spec(5,columns=3)]:
            with self.assertRaises(ValueError):
                assemble(f,self.records)
