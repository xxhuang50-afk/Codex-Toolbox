import unittest
import numpy as np
from peaklab.models import Job
from peaklab.spectra import fit


def run(x,y,centers,w,eta=0,der=False):
    return fit(Job(data=dict(name="test",columns=["x","y"],rows=np.c_[x,y].tolist()),
                   settings=dict(kind="XY")),centers,w,eta,der)


class Spectrum(unittest.TestCase):
    def test_reversed_xps(self):
        x=np.linspace(512,542,801)
        y=4+.04*x+np.exp(-np.log(2)*((x-524)/1.2)**2)*8+3*np.exp(-np.log(2)*((x-527)/.6)**2)
        a=run(x[::-1],y[::-1],[523.5,527.1],1.9)
        p,q=a['results']['peaks']
        np.testing.assert_allclose([p['center'],q['center'],p['fwhm'],q['fwhm']],[524,527,2.4,1.2],atol=1e-6)
        self.assertAlmostEqual(a['results']['slope'],.04)
        self.assertAlmostEqual(p['area'],8*1.2*np.sqrt(np.pi/np.log(2)))

    def test_derivative_numerical_differentiation(self):
        x=np.linspace(270,340,900)
        def absorption(x):
            return 15/(1+((x-300)/2)**2)-8/(1+((x-311)/4)**2)
        h=1e-5
        y=(absorption(x+h)-absorption(x-h))/(2*h)+.001*x
        a=run(x,y,[299.5,312],5,der=True)
        p,q=a['results']['peaks']
        np.testing.assert_allclose([p['center'],q['center'],p['fwhm'],q['fwhm'],q['absorption_amplitude']],
                                   [300,311,4,8,-8],atol=1e-5)
        self.assertAlmostEqual(p['peak_to_peak'],4/np.sqrt(3),places=5)

    def test_raman_noise(self):
        x=np.linspace(1000,1100,601)
        y=9/(1+((x-1040)/2)**2)+np.random.default_rng(4).normal(0,.02,len(x))
        a=run(x,y,[1041],4,1)
        sigma=a['uncertainty']['peaks'][0]['center']
        self.assertGreater(sigma,0)
        self.assertLess(abs(a['results']['peaks'][0]['center']-1040),4*sigma)
        for seeds in ([],[1040,1040],[1090,2000]):
            with self.assertRaises(ValueError):
                run(x,y,seeds,3)
