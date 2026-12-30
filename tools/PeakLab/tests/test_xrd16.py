import unittest
import json
from io import BytesIO
from zipfile import ZipFile
from test_record import source
from xrd16_reference import fixture,audit
from peaklab.publication import Figure, Item, asset
from peaklab.provenance import verify_package


def case():
    data=Item(key='s1',source=source('XRD',fixture(),y_unit='counts'))
    return [data],Figure(key='f1',keys=['s1'],caption='Synthetic',editable=True,residuals=True,width=160,dpi=300)


class Diagnostics(unittest.TestCase):
    def test_xrd_residuals(self):
        items,f=case()
        view=asset(f,items,'preview')
        a,b=view['layout']['limits']
        self.assertEqual(a['x'],b['x'])
        self.assertNotEqual(a['y'],b['y'])
        content=asset(f,items,'zip')
        verify_package(BytesIO(content))
        with ZipFile(BytesIO(content)) as z:
            svg=z.read('figure.svg').decode()
            for label in ['2θ (°)','Residual (counts)','Signal (counts)','stroke-dasharray','Signal − Fit','<use']:
                self.assertIn(label,svg)
            r=json.loads(z.read('records.json'))['s1']
            self.assertTrue(json.loads(z.read('layout.json'))['figure']['residuals'])
        result=audit(fixture(),asset(f,items,'csv'),r)
        self.assertLess(result['fitted'],result['n'])

    def test_wrong_inputs(self):
        items,f=case()
        for field in [dict(shared='xy'),dict(columns=2),dict(residuals=False)]:
            with self.assertRaises(ValueError):
                asset(f.model_copy(update=field),items,'csv')
        items[0].source.kind='NMR'
        with self.assertRaisesRegex(ValueError,'XRD'):
            asset(f,items,'preview')
