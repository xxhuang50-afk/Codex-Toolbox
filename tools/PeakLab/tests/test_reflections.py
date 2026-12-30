import math
import itertools
import unittest
import numpy as np
from peaklab.models import Job, Settings
from peaklab.analysis import analyze, _derive


class Reflections(unittest.TestCase):
    def assign(self, centers, refs):
        peaks = [dict(center=x) for x in centers]
        s = Settings(tolerance=0.1, indices=[dict(position=x, hkl=[i+1,0,0])
                                              for i,x in enumerate(refs)])
        _derive(peaks,s,[])
        return [p["hkl"][0]-1 if "hkl" in p else None for p in peaks]

    def test_nearest_collision(self):
        self.assertEqual(self.assign([30,30.12],[29.92,30.03]), [0,1])
        self.assertEqual(self.assign([30,30.12],[31]), [None,None])

    def test_exhaustive_small_reference(self):
        rng = np.random.default_rng(5)
        for _ in range(45):
            p = sorted(rng.uniform(29.7,30.3,4))
            r = rng.uniform(29.7,30.3,3)
            def score(order):
                js = [j for j in order if j is not None]
                d = [abs(x-r[j]) for x,j in zip(p,order) if j is not None]
                return (1,0) if len(js)!=len(set(js)) or any(v>0.1 for v in d) else (-len(js),sum(d))
            best = min(map(score, itertools.product([None,0,1,2], repeat=4)))
            self.assertEqual(score(self.assign(p,r)), best)

    def test_cubic_gaussian_nonuniform_descending(self):
        a, lam, width = 5.431, 1.5406, 0.135
        pos = math.degrees(2*math.asin(math.sqrt(3)*lam/(2*a)))
        x = pos + np.linspace(-1,1,601)**3
        y = 20 - x/3 + 200*np.exp(-0.5*((x-pos)/(width/math.sqrt(8*math.log(2))))**2)
        result = analyze(Job(data=dict(name="synthetic", columns=["deg","counts"],
            rows=np.column_stack((x,y))[::-1].tolist()), settings=dict(model="Gaussian",
            wavelength=lam,reference=5.4, indices=[dict(position=pos,hkl=[1,1,1])])))
        peak, = result["peaks"]
        for key, target in [("center",pos),("fwhm",width),("a",a),("mismatch",100*(a/5.4-1))]:
            self.assertAlmostEqual(peak[key],target,delta=1e-6)
