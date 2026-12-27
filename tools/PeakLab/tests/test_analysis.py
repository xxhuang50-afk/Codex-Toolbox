"""Known targets are independent of the optimizer and example-data generator."""
import math
import unittest

import numpy as np

from peaklab.analysis import analyze, bragg, correlate, cubic, mismatch, profile
from peaklab.models import Correlation, Data, Job, Settings
from peaklab.samples import NAMES, example


def scan(x, y, /, **opts):
    data = Data(name="synthetic", columns=["x", "y"], rows=list(zip(x, y)))
    return analyze(Job(data=data, settings=Settings(**opts)))


class TestFit(unittest.TestCase):
    def test_three_models(self):
        rng = np.random.default_rng(2025)
        x = np.linspace(-2, 2, 1601)
        t = (x - 0.231) / 0.27
        for model, eta in [("Gaussian", 0), ("Lorentzian", 1), ("Pseudo-Voigt", .31)]:
            with self.subTest(model=model):
                sig = (1-eta)*2**(-4*t*t) + eta/(1+4*t*t)
                y = 1.4 - 0.1*x + 7*sig + rng.normal(0, 0.006, x.size)
                result = scan(x, y, model=model, kind="RC", smoothing=7)
                self.assertEqual(len(result["peaks"]), 1)
                peak = result["peaks"][0]
                self.assertAlmostEqual(peak["center"], .231, delta=.0003)
                self.assertAlmostEqual(peak["height"], 7, delta=.012)
                self.assertAlmostEqual(peak["fwhm"], .27, delta=.0004)
                self.assertAlmostEqual(peak["arcsec"], 972, delta=1.44)
                self.assertAlmostEqual(peak["eta"], eta, delta=.008)
                self.assertAlmostEqual(peak["area"], 7*.27*((1-eta)*1.064467+eta*1.570796), delta=.009)
                self.assertGreater(peak["r2"], .9999)
                self.assertAlmostEqual(profile(.231+.135, .231, 7, .27, eta), 3.5)

    def test_overlapping_joint_fit(self):
        x = np.linspace(0, 5, 2001)
        y = 3 + 8*np.exp(-4*np.log(2)*((x-2)/.4)**2) + 5*np.exp(-4*np.log(2)*((x-2.6)/.35)**2)
        r = scan(x, y, model="Gaussian", kind="XY")
        self.assertEqual(len(r["segments"]), 1)
        np.testing.assert_allclose([p["center"] for p in r["peaks"]], [2, 2.6], atol=1e-5)
        np.testing.assert_allclose([p["fwhm"] for p in r["peaks"]], [.4, .35], atol=1e-5)

    def test_uneven_descending_ppm(self):
        x = np.linspace(2, 0, 1001)**2
        y = 1/(1+4*((x-1.034)/.124)**2)
        x = np.append(x, [1.034, 1.034])
        y = np.append(y, [0.9, 1.1])
        r = scan(x, y, model="Lorentzian", kind="NMR", frequency=500, low=.3, high=2)
        self.assertAlmostEqual(r["peaks"][0]["hz"], 62., places=4)
        self.assertTrue(r["notes"])
        self.assertLessEqual(max(r["x"]), 2.)

    def test_flat_short_missing_and_validation(self):
        self.assertFalse(scan(range(10), np.ones(10))["peaks"])
        for opts in [{"x":1},{"y":5},{"smoothing":6},{"wavelength":0},{"log_detect":True},
                     {"high":0,"low":2},{"low":10},{"prominence":-1}]:
            with self.assertRaises(ValueError):
                scan(range(10), range(10), **opts)
        self.assertEqual(len(scan(range(10), [None,1,2,3,4,5,6,7,8,9])["x"]), 9)

    def test_peak_threshold(self):
        x = np.linspace(-5,5,2001)
        y = np.exp(-50*(x+2)**2) + .15*np.exp(-50*(x-2)**2)
        self.assertEqual(scan(x,y,kind="XY",prominence=20)["detected"],1)
        self.assertEqual(scan(x,y,kind="XY",prominence=10)["detected"],2)
        self.assertEqual(scan(x,y,kind="XY",distance=1000)["detected"],1)


class TestPhysics(unittest.TestCase):
    def test_bragg_and_mismatch(self):
        self.assertAlmostEqual(bragg(60,1.5), 1.5)
        self.assertAlmostEqual(cubic(1.5, (2,0,0)), 3.)
        self.assertAlmostEqual(mismatch(3,4), -25.)
        self.assertAlmostEqual(mismatch(4.2,4), 5.)
        for angle in [0, -1, 180, 360]:
            with self.assertRaises(ValueError):
                bragg(angle,1.54)
        with self.assertRaises(ValueError):
            cubic(1,(0,0,0))
        with self.assertRaises(ValueError):
            mismatch(2,0)

    def test_assignment_and_summary(self):
        x = np.linspace(50,70,1201)
        y = np.exp(-(x-60)**2)
        r = scan(x, y, wavelength=1.5, model="Gaussian", reference=4,
                 indices=[dict(position=60.05, hkl=[2,0,0]), dict(position=70,hkl=[1,1,1])])
        self.assertAlmostEqual(r["summary"]["a"],3.)
        self.assertAlmostEqual(r["summary"]["mismatch"],-25.)
        self.assertTrue(r["notes"])
        self.assertNotIn("a",scan(x,y)["peaks"][0])

    def test_kiessig_q_and_angles(self):
        q=np.linspace(.01,.3,3201)
        y=5+np.cos(q*250)
        theta=np.rad2deg(np.arcsin(q*1.5406/(4*math.pi)))
        for mode,x in [('q',q),('2theta',2*theta),('theta',theta)]:
            r=scan(x,y,kind="XRR",xrr_axis=mode,log_detect=True)
            self.assertAlmostEqual(r["summary"]["thickness"],25.,delta=.03)

    def test_demo_targets(self):
        for i,n in enumerate((7,16,1,3)):
            data,s,_=example(NAMES[i])
            result=analyze(Job(data=data,settings=s))
            self.assertEqual(len(result["peaks"]), n)
            if i==0:
                self.assertAlmostEqual(result["summary"]["a"],5.431,delta=.001)
            if i==1:
                self.assertAlmostEqual(result["summary"]["thickness"],32.,delta=.2)
            if i==3:
                self.assertGreater(result["peaks"][0]["center"],result["peaks"][-1]["center"])

    def test_pairwise_pearson(self):
        data=Data(name="table",columns=["A","B","C","D","E"],
                  rows=[[1,2,9,3,None],[2,4,7,3,None],[3,6,None,3,1],[4,8,3,3,None]])
        r=correlate(Correlation(data=data,selection=[0,1,2,3,4]))
        self.assertAlmostEqual(r["matrix"][0][1],1.)
        self.assertAlmostEqual(r["matrix"][0][2],-1.)
        self.assertIsNone(r["matrix"][3][3])
        self.assertIsNone(r["matrix"][4][0])
        self.assertEqual(r["counts"][0],[4,4,3,4,1])
        self.assertEqual(r["matrix"],list(map(list,zip(*r["matrix"]))))
        with self.assertRaises(ValueError):
            correlate(Correlation(data=data,selection=[1,1]))
