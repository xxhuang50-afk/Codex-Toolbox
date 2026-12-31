import unittest
import numpy as np
from scipy.stats import weibull_min, CensoredData
from peaklab.reliability import Stress,lifetime

# NIST/SEMATECH, section 8.4.1.3. Our flag is event, not censor.
NIST=[[t,1] for t in [54,187,216,240,244,335,361,373,375,386]]+[[500,0]]*10


class Lifetime(unittest.TestCase):
    def test_nist(self):
        a=lifetime(NIST)
        b=a['results']
        self.assertAlmostEqual(b['shape'],1.7208,places=4)
        self.assertAlmostEqual(b['scale'],606.528,places=2)
        self.assertAlmostEqual(b['log_likelihood'],-75.135,places=3)
        for k in ('shape','scale','B10'):
            low,high=a['uncertainty'][k]
            self.assertLess(low,b[k])
            self.assertGreater(high,b[k])

    def test_independent_fit_and_acceleration(self):
        times=[.1,1,3,4,5,5,9,12]
        shape,_,scale=weibull_min.fit(CensoredData(uncensored=times,right=[13,14]),floc=0)
        a=lifetime([[x,1] for x in times]+[[13,0],[14,0]],Stress(test_C=125,use_C=25,energy_eV=.7))['results']
        np.testing.assert_allclose([a['shape'],a['scale']],[shape,scale],rtol=.0002)
        self.assertAlmostEqual(a['acceleration'],np.exp(.7/8.617333262e-5*(1/298.15-1/398.15)),places=6)
        self.assertAlmostEqual(a['use_B10']/a['B10'],a['acceleration'])
        self.assertAlmostEqual(lifetime([[t*60,e] for t,e in NIST])['results']['scale']/60,606.528,places=2)

    def test_reject(self):
        for rows in ([[1,1]]*3,[[1,0],[3,0]],[[2,1],[1,-1]],[[4,1],[0,1]]):
            with self.assertRaises(ValueError):
                lifetime(rows)
