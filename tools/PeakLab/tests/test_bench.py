"""Independent arithmetic and shape oracles for the quick-plot API."""
import io
import math
import unittest

from openpyxl import load_workbook, Workbook
from peaklab.bench import Data, Export, Operation, Reflection, ingest, compute, excel, reflection


def data(xs, *ys):
    return Data(name="合成", columns=["X"]+[f"Y{k}" for k in range(len(ys))], rows=list(zip(xs,*ys)))


def go(op,t,**kw):
    return compute(Operation(data=t,x=0,ys=list(range(1,len(t.columns))),op=op,**kw))


class Bench(unittest.TestCase):
    def test_gbk_metadata(self):
        raw="仪器名称：测试\n波长 = 0.15406 nm\n序号;2θ;强度\n;[°];[cps]\n1;11,2;1.23D+03\n2;11,2;0\n3;12,2;N/A\n4;10,3;−3"
        r=ingest("甲.csv",raw.encode("gb18030"))["files"][0]
        self.assertEqual(r["data"].rows[0],[1,11.2,1230])
        self.assertEqual(r["data"].rows[3][2],-3)
        self.assertAlmostEqual(r["info"]["wave"],1.5406)
        self.assertEqual((r["info"]["x"],r["info"]["y"],r["info"]["domain"]),(1,2,"XRD"))
        self.assertEqual((r["info"]["gaps"],r["info"]["duplicates"]),(1,1))

    def test_text_delimiters(self):
        for ext,d,enc in [("csv",",","utf-8-sig"),("tsv","\t","utf-16"),("dat"," ","utf-8"),("txt",";","gb18030")]:
            r=ingest("x."+ext,"X#Y\n3#3\n2#\n1#4\n".replace("#",d).encode(enc))["files"][0]
            self.assertTrue(r["info"]["descending"])
            self.assertEqual(r["data"].rows[1],[2,None])
        r=ingest("x.csv",b'X,"Y, A"\n0,1\nbad,bad\n2,3')["files"][0]
        self.assertEqual(r["data"].columns,["X","Y, A"])
        self.assertEqual(r["data"].rows[1],[None,None])

    def test_sheet(self):
        b=Workbook()
        for s in [b.active,b.create_sheet("second")]:
            s.append(["X","Y"])
            s.append([1,2])
            s.append([2,4])
        buf=io.BytesIO()
        b.save(buf)
        self.assertEqual(len(ingest("a.xlsx",buf.getvalue())["files"]),2)

    def test_log_raw(self):
        t=data(range(5),[-3,0,1,10,100])
        self.assertEqual(go("log10",t)["values"][0],[None,None,0,1,2])
        self.assertEqual(go("log2",t,axis="x")["masked"],1)
        self.assertEqual(t.rows[0],[0,-3])
        with self.assertRaises(ValueError):
            go("ln",data([1,2],[0,-1]))

    def test_filters(self):
        x=list(range(31))
        y=[2*t+1 for t in x]
        for op in ("sg","mean","median","gauss","linear","asls","poly","snip"):
            z=go(op,data(x,y))["values"][0]
            self.assertAlmostEqual(z[15],31 if op in ("sg","mean","median","gauss") else 0,places=4)
        q=data([0,1,3],[1,2,3])
        with self.assertRaises(ValueError):
            go("mean",q)
        with self.assertRaises(ValueError):
            go("deriv",data([0,1,1],[1,2,3]))
        y=[1]*31
        y[15]=8
        self.assertEqual(go("shirley",data(x,y))["values"][0][15],7)
        self.assertEqual(sum(go("anomaly",data(x,y))["values"][0]),1)

    def test_irregular(self):
        x=[5,3,1.8,1.2,-1,-2]
        y=[2*v**2+3*v+1 for v in x]
        for op,f in [("deriv",lambda v:4*v+3),("deriv2",lambda v:4)]:
            for v,z in zip(x,go(op,data(x,y))["values"][0]):
                self.assertAlmostEqual(f(v),z)
        self.assertAlmostEqual(go("integral",data(x,x))["values"][0][-1],-10.5)
        z=go("cubic",data(x,y),count=8)
        self.assertEqual(z["grid"],list(range(-2,6)))
        for v,y in zip(z["grid"],z["values"][0]):
            self.assertAlmostEqual(2*v**2+3*v+1,y)

    def test_batch(self):
        t=data([0,1,2],[2,4,6],[4,8,12])
        z=go("repeat",t)["values"]
        self.assertEqual(z[0],[3,6,9])
        self.assertAlmostEqual(z[1][1],math.sqrt(8))
        self.assertEqual(go("divide",t,other=2)["values"][0],[.5]*3)
        self.assertIn("R² = 1",go("regress",t)["notes"][0])
        self.assertEqual(go("area",t)["values"][0],[.25,.5,.75])
        self.assertEqual(go("minmax",t)["values"][1],[0,.5,1])
        u=data(range(5),[0,1,0,0,0],[0,0,2,0,0])
        self.assertEqual(go("alignall",u)["values"],[[0,1,0,0],[0,2,0,0]])

    def test_optics(self):
        t=data([1,2,3],[100,10,1])
        self.assertEqual(go("absorb",t)["values"][0],[0,1,2])
        self.assertEqual(go("direct",t)["values"][0],[10000,400,9])
        self.assertAlmostEqual(go("arrhenius",t)["values"][0][1],math.log(10))
        self.assertAlmostEqual(go("weibull",t)["values"][0][1],math.log(math.log(2)))

    def test_bragg(self):
        # At 2theta = 60°, sin(theta)=1/2, d=lambda. For (200), a=2d.
        t=data([60,90],[1,2])
        for op,expected,inv in [("d",1.5,"fromd"),("q",4*math.pi/3,"fromq")]:
            z=go(op,t,axis="x",wave=1.5)["values"][0]
            self.assertAlmostEqual(z[0],expected)
            self.assertAlmostEqual(go(inv,data(z,[1,1]),axis="x",wave=1.5)["values"][0][1],90)
        r=Reflection(angle=60,width=.5,instrument=.3,wave=1.5,hkl=(2,0,0))
        z=reflection(r)
        self.assertAlmostEqual(z["立方 a (Å)"],3)
        self.assertAlmostEqual(z["校正 FWHM (°)"],.4)
        self.assertAlmostEqual(z["Scherrer (nm)"],.135*180*2/(math.pi*.4*math.sqrt(3)))
        with self.assertRaises(ValueError):
            reflection(r.model_copy(update={"instrument":.6}))

    def test_excel(self):
        t=data([0,1],[2,3])
        t.columns[0]="=1+2"
        res=excel(Export(data=t,raw=[t],history=[["job"]],peaks=[["center"],[2]],fit=[[1,2,3,-1]]))
        b=load_workbook(io.BytesIO(res.body))
        self.assertEqual(len(b.sheetnames),5)
        self.assertEqual(b.worksheets[0]["A1"].data_type,"s")
        self.assertEqual(b["拟合残差"]["D2"].value,-1)
