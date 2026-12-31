import unittest
import numpy as np
from scipy.stats import cauchy, norm
from peaklab.models import Job
from peaklab.analysis import analyze, similarity
from fastapi.testclient import TestClient
from peaklab.server import app


def job(x,y,kind="NMR",**options):
    return Job(data=dict(name="reference",columns=["x","y"],rows=np.column_stack([x,y]).tolist()),
               settings=dict(kind=kind,**options))


class Magnetic(unittest.TestCase):
    def test_lorentzian_absorption(self):
        x=np.linspace(300,340,2001)
        y=1+.001*x+8*cauchy.pdf(x,317,1.8)+6*cauchy.pdf(x,322,1.5)
        out=analyze(job(x,y,"FMR",model="Lorentzian",x_unit="mT",prominence=2))
        self.assertEqual(out["unit"],"mT")
        self.assertEqual(len(out["segments"]),1)
        self.assertEqual(len(out["peaks"]),2)
        for p, expected in zip(out["peaks"],[(317,3.6,8),(322,3,6)]):
            np.testing.assert_allclose([p["center"],p["fwhm"],p["area"]],expected,rtol=1e-6)
        with self.assertRaises(ValueError):
            job(x,y,"FMR",x_unit="Hz")

    def test_nmr(self):
        x=np.linspace(3,1,1801)
        y=norm.pdf(x,2.3,0.03)
        left=job(x,y,model="Gaussian",frequency=500)
        peak,=analyze(left)["peaks"]
        self.assertAlmostEqual(peak["center"],2.3,places=6)
        self.assertAlmostEqual(peak["hz"],500*.03*np.sqrt(8*np.log(2)),places=5)
        self.assertAlmostEqual(similarity(left,job(x,3*y+4))["pearson"],1,places=10)

    def test_exact_common_interval(self):
        x=np.linspace(0,2,51)**2
        y=np.linspace(1,0,21)
        a=job(x,x)
        b=job(y,1-y)
        with TestClient(app) as client:
            response=client.post("/api/nmr-similarity",json=dict(left=a.model_dump(),right=b.model_dump()))
            self.assertEqual(response.status_code,200)
            r=response.json()
        # ∫x(1-x) dx = 1/6; both squared norms are 1/3.
        self.assertAlmostEqual(r["cosine"],0.5,places=12)
        self.assertAlmostEqual(r["pearson"],-1,places=12)
        self.assertEqual(r["coverage"],[.25,1])
        self.assertEqual(r["range"],[0,1])

    def test_degenerate(self):
        x=np.linspace(0,1,21)
        for b in (job(x,x*0), job(x+2,x), job(x,x,"XY")):
            with self.assertRaises(ValueError):
                similarity(job(x,x),b)
