import unittest
import numpy as np
from fractions import Fraction
from itertools import product
from math import gcd
from peaklab.materials import Interface, interface, plane_stress
from peaklab.crystal import rotate


def surface(a,b=None,gamma=90,repeat=1):
    return dict(cell=[a,b or a,3,90,90,gamma],repeat=repeat)


class MatchAndElastic(unittest.TestCase):
    def test_isotropic_limit(self):
        # Lamé constants lambda=60, mu=40 -> E=104, nu=.3
        c=np.diag([80.,80.,80.,40.,40.,40.])
        c[:3,:3]+=60
        q=Interface(film=surface(4),substrate=surface(6),stiffness_GPa=c.tolist(),search_limit=12)
        res=interface(q)['results']
        p=res['plane_stress']
        np.testing.assert_allclose([p['Ex_GPa'],p['Ey_GPa'],p['Gxy_GPa'],p['nu_xy']],[104,104,40,.3],rtol=1e-12)
        np.testing.assert_allclose(np.array(p['Q_GPa'])[:2,:2],104/(1-.3**2)*np.array([[1,.3],[.3,1]]))
        self.assertAlmostEqual(res['fx_pct'],-100/3)
        top=res['periods'][0]
        self.assertEqual((top['m'],top['n']),(3,2))
        self.assertEqual(top['worst_pct'],0)
        self.assertTrue(all(gcd(x['m'],x['n'])==1 for x in res['periods']))

    def test_random_compliance(self):
        rng=np.random.default_rng(151)
        for i in range(15):
            a=rng.standard_normal((6,6))
            c=a@a.T+np.diag([2.,3.,4.,5.,6.,7.])
            r=np.linalg.qr(rng.standard_normal((3,3)))[0]
            if np.linalg.det(r)<0:
                r[2]*=-1
            local=rotate(c,r)
            p=plane_stress(local)
            # Independent load cases on the full stiffness, without block elimination.
            load=np.zeros((6,3))
            load[[0,1,5]]=np.eye(3)
            strain=np.linalg.solve(local,load)[[0,1,5]]
            np.testing.assert_allclose(np.asarray(p['Q_GPa'])@strain,np.eye(3),atol=1e-12)
            self.assertAlmostEqual(p['nu_xy']/p['Ex_GPa'],p['nu_yx']/p['Ey_GPa'],places=12)
        with self.assertRaisesRegex(ValueError,'病态'):
            plane_stress(np.diag([1.,2.,1e-14,4.,5.,6.]))

    def test_rational_reference(self):
        q=Interface(film=surface(5,7,85,3),substrate=surface(8,10,90,2),search_limit=9)
        r=interface(q)['results']
        self.assertAlmostEqual(r['delta_angle_deg'],-5)
        expected=sorted((max(abs(Fraction(5*m,8*n)-1),abs(Fraction(7*m,10*n)-1)),m+n,m,n)
                        for m,n in product(range(1,10),repeat=2) if gcd(m,n)==1)[:8]
        self.assertEqual([(p['m'],p['n']) for p in r['periods']],[(m,n) for _,_,m,n in expected])
        np.testing.assert_allclose([p['worst_pct'] for p in r['periods']],[100*float(x[0]) for x in expected])
        self.assertAlmostEqual(r['fx_pct'],-6.25)

    def test_opt_in(self):
        d=dict(film=surface(3),substrate=surface(4))
        self.assertNotIn("periods",interface(Interface(**d))['results'])
        for limit in [51,True,1.5,-1]:
            with self.assertRaises(ValueError):
                Interface(**d,search_limit=limit)
