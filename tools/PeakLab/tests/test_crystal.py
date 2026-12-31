import unittest
import numpy as np
from peaklab.crystal import frame, rotate, young, epitaxy, mismatch


class Crystal(unittest.TestCase):
    def test_surface(self):
        r=epitaxy([[1,1,0],[-1,1,0]],[[2,0,0],[0,2,0]],3,2)
        self.assertAlmostEqual(r["fx_pct"],(3*np.sqrt(2)/4-1)*100)
        self.assertAlmostEqual(r["fy_pct"],r["fx_pct"])
        self.assertAlmostEqual(r["delta_angle_deg"],0)
        self.assertAlmostEqual(r["film_area"],18)
        self.assertAlmostEqual(mismatch(4,5),-20)

    def test_isotropic(self):
        # Lame constants 80 and 40, E = mu(3 lambda+2 mu)/(lambda+mu)
        c=np.diag([80.,80,80,40,40,40])
        c[:3,:3]+=80
        r=frame([1,1,1],[1,-1,0])
        np.testing.assert_allclose(rotate(c,r),c,atol=1e-10)
        self.assertAlmostEqual(young(c,[1,2,3]),40*320/120)

    def test_tensor_work(self):
        # Independent check via engineering strain and energy, no 4th-rank indexing.
        rng=np.random.default_rng(25)
        r=frame([1,1,1],[1,-1,0])
        def v(e):
            return np.array([*np.diag(e),2*e[1,2],2*e[0,2],2*e[0,1]])
        for _ in range(12):
            a=rng.normal(size=(6,6))
            c=a.T@a+np.eye(6)
            e=rng.normal(size=(3,3))
            e=e+e.T
            old=v(r.T@e@r)
            self.assertAlmostEqual(old@c@old,v(e)@rotate(c,r)@v(e),places=9)
            self.assertAlmostEqual(young(c,r[0]),1/np.linalg.inv(rotate(c,r))[0,0])

    def test_invalid(self):
        for bad in (lambda: frame([0,0,1],[0,1,1]),lambda: rotate(np.eye(6),-np.eye(3)),
                    lambda: young(-np.eye(6),[1,0,0]),lambda: mismatch(float("nan"),2),
                    lambda: frame([0,0,0],[1,0,0])):
            with self.assertRaises(ValueError):
                bad()
