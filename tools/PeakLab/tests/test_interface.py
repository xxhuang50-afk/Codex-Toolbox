import unittest
import numpy as np
from peaklab.materials import Interface, interface


def sample():
    return dict(film=dict(cell=[4.04]*3+[90]*3, positions=[[0,0,0]],species=[1]),
                substrate=dict(cell=[4]*3+[90]*3))


class CrystalWorkflow(unittest.TestCase):
    def test_cubic_and_right_handed(self):
        a=sample()
        c=np.diag([140.,140.,140.,40.,40.,40.])
        c[:3,:3]+=60*(1-np.eye(3))
        a['stiffness_GPa']=c.tolist()
        r=interface(Interface(**a))
        o=r['results']
        self.assertAlmostEqual(o['fx_pct'],1)
        self.assertAlmostEqual(o['fy_pct'],1)
        self.assertAlmostEqual(o['young_normal_GPa'],104)
        self.assertEqual(o['film']['symmetry']['number'],221)
        self.assertIsNone(o['substrate']['symmetry'])
        self.assertEqual(len(r['plots'][0]['data']['rows']),5)

    def test_hexagonal_101_and_period(self):
        a=sample()
        a['film'].update(cell=[3,3,5,90,90,120],plane=[1,0,1],u=[0,1,0],v=[-1,0,1],repeat=2)
        r=interface(Interface(**a))['results']
        f=r['film']
        self.assertAlmostEqual(1/f['d_A']**2,4/27+1/25)
        np.testing.assert_allclose(np.array(f['axes_rows']) @ np.array(f['axes_rows']).T,np.eye(3),atol=1e-12)
        self.assertAlmostEqual(r['fx_pct'],50)
        self.assertAlmostEqual(r['film_area'],4*3*np.sqrt(25+27/4))

    def test_invalid_geometry(self):
        for change in [dict(cell=[3]*3+[10,20,125]),dict(u=[0,0,1]),dict(v=[1,0,0]),
                       dict(v=[0,-1,0]),dict(species=[]),dict(plane=[0,0,0])]:
            a=sample()
            a['film'].update(change)
            with self.assertRaises(ValueError):
                interface(Interface(**a))
