import io
import json
import unittest
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image
from docx import Document
from openpyxl import Workbook

from peaklab.assistant import Instruction, plan_command
from peaklab.flow import Flow, Step, process
from peaklab.importers import Digitize, digitize, load_files
from peaklab.models import Data
from peaklab.samples import example, NAMES
from peaklab.studio import Panel, Plate, render_plate, Design


def table(x, y):
    return Data(name="s",columns=["x","y"],rows=list(zip(x,y)))


def work(data,*steps):
    return process(Flow(data=data,steps=[Step(**s) if isinstance(s,dict) else Step(op=s) for s in steps]))


class TestImport(unittest.TestCase):
    def test_labels(self):
        d=load_files("a.csv",b"Group,Value\nAl,1\nSi,2\nTi,6\n")["files"][0]["data"]
        self.assertEqual(d.categories,["Al","Si","Ti"])
        self.assertEqual(d.rows,[[1,1],[2,2],[3,6]])

    def test_excel(self):
        b=Workbook()
        b.active.append(["A","B","C"])
        b.active.append([1,2,"=A1"])
        b.active.append([2,4,6])
        b.create_sheet("Empty")
        sheet=b.create_sheet("Rocking")
        for row in [["omega","counts"],[1,2],[2,3]]:
            sheet.append(row)
        stream=io.BytesIO()
        b.save(stream)
        loaded=load_files("report.xlsx",stream.getvalue())
        self.assertEqual(len(loaded["files"]),2)
        self.assertTrue(loaded["warnings"])
        self.assertIsNone(loaded["files"][0]["data"].rows[0][2])
        self.assertEqual(loaded["files"][1]["settings"].kind,"RC")

    def test_docx(self):
        doc=Document()
        t=doc.add_table(rows=0,cols=2)
        for i,j in [("X","Y"),("1","3"),("2","5")]:
            a,b=t.add_row().cells
            a.text,b.text=i,j
        stream=io.BytesIO()
        doc.save(stream)
        d=load_files("paper.docx",stream.getvalue())["files"][0]["data"]
        self.assertEqual(d.rows,[[1,3],[2,5]])

    def test_json_cif_ras(self):
        v=load_files("a.json",json.dumps([{"x":1,"y":2},{"x":2,"y":3}]).encode())
        self.assertEqual(v["files"][0]["data"].rows,[[1,2],[2,3]])
        v=load_files("a.cif",b"loop_\n_label\n_x\n_y\nSi 0.13(1) 0.23\nCu 0.5 0.3")
        self.assertEqual(v["files"][0]["data"].rows[0],[.13,.23])
        v=load_files("Si.ras",b"*RAS_INT_START\n12.0 300 1\n13.0 400 1\n*RAS_INT_END")
        self.assertEqual(v["files"][0]["settings"].kind,"XRD")

    def test_read_plot(self):
        raw=(Path(__file__).parents[1]/"peaklab"/"examples"/"Raman_trace.png").read_bytes()
        image=load_files("trace.png",raw)["files"][0]["image"]
        q=Digitize(image=image,name="trace",bounds=(120,30,1140,510),
                   limits=(100,0,1200,200),color="#2877B6")
        result=digitize(q)
        self.assertGreater(result["coverage"],.98)
        self.assertAlmostEqual(max(result["data"].rows,key=lambda row:row[1])[0],520,delta=2)
        q.log_y=True
        with self.assertRaises(ValueError):
            digitize(q)


class TestTransforms(unittest.TestCase):
    def test_filter_metrics(self):
        rng=np.random.default_rng(52)
        x=np.linspace(0,12,2048)
        y=np.sin(x)+rng.normal(0,.11,x.size)
        data=table(x,y)
        for method in ("sg","median","mean","gauss","fft"):
            with self.subTest(method=method):
                res=work(data,method)
                m=res["reports"][0]["metrics"][0]
                self.assertAlmostEqual(m["before"],.11,delta=.013)
                self.assertGreater(m["rate"],30)
                self.assertGreater(m["snr_out"],m["snr_in"])
                self.assertAlmostEqual(m["rate"],100*(1-m["after"]/m["before"]))
        self.assertEqual(data.rows[0][1],y[0])

    def test_clean_and_scale(self):
        data=table([3,1,2,4],[6,2,None,8])
        result=work(data,"sort","interpolate","minmax")
        np.testing.assert_allclose(np.array(result["data"].rows)[:,1],[0,1/3,2/3,1])
        res=work(data,"sort","drop",{"op":"range","low":2,"high":4})
        self.assertEqual(res["data"].rows,[[3,6],[4,8]])
        with self.assertRaises(ValueError):
            work(data,"sg")

    def test_resample_and_calculus(self):
        d=table([0,1,3,5],[1,4,10,16])
        z=work(d,{"op":"resample","count":6},"derivative","integral")
        np.testing.assert_allclose(np.array(z["data"].rows)[:,1],[0,3,6,9,12,15])
        with self.assertRaises(ValueError):
            work(d,"fft")
        np.testing.assert_allclose(np.array(work(d,"linear")["data"].rows)[:,1],0)

    def test_baseline(self):
        x=np.arange(160.)
        y=2+.2*x+10*np.exp(-((x-80)/5)**2)
        corrected=np.asarray(work(table(x,y),"asls")["data"].rows)[:,1]
        self.assertLess(abs(corrected[0]),.1)
        self.assertGreater(corrected[80],9)

    def test_formula(self):
        d=table([1,2,3],[2,8,18])
        result=work(d,dict(op="formula",expr="sqrt(c2 / 2) + x^2"))
        np.testing.assert_allclose(np.array(result["data"].rows)[:,1],[2,6,12])
        for expr in ("x.__class__","open(1)","[x]","y/(x-x)","sqrt(-1)","x[0]"):
            with self.assertRaises(ValueError):
                work(d,dict(op="formula",expr=expr))

    def test_flat(self):
        m=work(table(range(21),np.ones(21)),"sg")["reports"][0]["metrics"][0]
        self.assertIsNone(m["rate"])
        self.assertIsNone(m["snr_in"])

    def test_commands(self):
        p=plan_command(Instruction(text="先用 15 点 3 阶平滑，再归一化，四图排版，Science 配色，不封框，刻度向内"))
        self.assertEqual([s.op for s in p.steps],["sg","minmax"])
        self.assertEqual((p.steps[0].window,p.steps[0].order),(15,3))
        self.assertEqual((p.layout,p.palette,p.frame,p.ticks),(4,"Science",False,"in"))
        p=plan_command(Instruction(text="在右上角标注“Si 薄膜”，y = sqrt(abs(y))"))
        self.assertEqual(p.note,"Si 薄膜")
        self.assertEqual(p.steps[0].op,"formula")
        self.assertTrue(plan_command(Instruction(text="未定义操作")).message)


class TestPlates(unittest.TestCase):
    def setUp(self):
        self.data=example(NAMES[4])[0]
        self.reflect=Panel(data=self.data,x=0,ys=[1,2])

    def test_aligned(self):
        for n,cols in [(1,1),(2,2),(4,2),(6,3)]:
            q=Plate(panels=[self.reflect]*n,columns=cols,design=Design(width=200,height=145))
            r=render_plate(q)
            self.assertEqual(len(r["rects"]),n)
            rects=np.asarray(r["rects"])
            for col in range(cols):
                self.assertLess(np.ptp(rects[col::cols,0]),1e-6)
            self.assertLess(np.ptp(rects[:,2]),1e-6)
            self.assertLess(np.ptp(rects[:,3]),1e-6)

    def test_vector_styles(self):
        p=Panel(data=self.data,kind="scatter",notes=[dict(text="Trial 1",x=.1,y=.8)])
        d=Design(frame=True,ticks="in",palette="Science",colors=["#112233"])
        svg=render_plate(Plate(panels=[p],design=d,fmt="svg"))
        self.assertIn(b"Trial 1",svg)
        self.assertIn(b"#112233",svg)
        p.steps=[Step(op="minmax")]
        self.assertIn(b"Normalized value",render_plate(Plate(panels=[p],fmt="svg")))
        with self.assertRaises(ValueError):
            Plate(panels=[p,p,p])

    def test_plots(self):
        for kind in ("bar","box","area","violin","hist","linear","corr","pca","cluster","predict"):
            with self.subTest(kind=kind):
                p=Panel(data=self.data,kind=kind,ys=[1,2,3])
                self.assertGreater(len(render_plate(Plate(panels=[p],fmt="svg"))),1000)
        d=table([0]*12+[1]*12,range(24))
        result=render_plate(Plate(panels=[Panel(data=d,kind="classify")]))
        self.assertIn("准确率",result["reports"][0])

