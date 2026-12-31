from io import BytesIO
import json
import unittest
from zipfile import ZipFile
from PIL import Image
from test_record import source
from peaklab.publication import Item,Figure,asset,digest


def pair():
    data=dict(film=dict(cell=[4.04]*3+[90]*3),substrate=dict(cell=[4]*3+[90]*3))
    one=Item(key="a",source=source("Crystal",json.dumps(data).encode()))
    two=Item(key="b",source=source("Weibull",b"1,1\n2,1\n3,0",unit="h"))
    return [one,two],Figure(key="main",caption="Test",width=183,dpi=300,keys=["a","b"])


class PlateTests(unittest.TestCase):
    def test_plate_bundle(self):
        items,f=pair()
        with ZipFile(BytesIO(asset(f,items,'zip'))) as z:
            for n,d in json.loads(z.read('SHA256.json')).items():
                self.assertEqual(digest(z.read(n)),d)
            self.assertIn(b'<svg',z.read('figure.svg')[:1000])
            self.assertTrue(z.read('figure.pdf').startswith(b'%PDF'))
            self.assertAlmostEqual(Image.open(BytesIO(z.read('figure.png'))).width,183*300/25.4,delta=1)
            self.assertEqual(json.loads(z.read('records.json'))['b']['results']['right_censored'],1)

    def test_missing(self):
        items,f=pair()
        with self.assertRaisesRegex(ValueError,'缺少数据'):
            asset(f,items[:1],'svg')
        f.keys=['b','a']
        self.assertTrue(asset(f,items,'preview')['proof'])
