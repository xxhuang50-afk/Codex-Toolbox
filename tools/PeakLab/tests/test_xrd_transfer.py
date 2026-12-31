from io import BytesIO
import math,json,unittest,zipfile
from docx import Document
from peaklab.records import compute
from peaklab.publication import Item,Book,publish
from test_record import source
from test_cif_input import embedded


def diffraction():
    # Analytic (200) peak, a = 5 Å. The input is a spectrum, never a supplied fit result.
    center=2*math.degrees(math.asin(1.5406/5))
    rows=[]
    for i in range(-100,101):
        rows.append(f"{center+i*.005},{3+70*math.exp(-(i/18)**2)}")
    return source("XRD",("\n".join(rows)).encode(),indices=[dict(position=center,hkl=[2,0,0])]).model_dump()


def project_input(data):
    return source("Crystal",json.dumps(dict(film=dict(xrd=data),substrate=dict(cif=embedded("salt.cif")))).encode())


class XrdTransfer(unittest.TestCase):
    def test_two_sources(self):
        data=diffraction()
        child=project_input(data)
        r,_,_=compute(child)
        self.assertAlmostEqual(r['sources']['film']['a_A'],5,places=5)
        self.assertAlmostEqual(r['results']['fx_pct'],100*(5/5.64-1),places=4)
        self.assertIsNone(r['results']['film']['symmetry'])
        self.assertNotIn(data['raw'],json.dumps(r))
        b=Book(version=1,title='mix',items=[Item(key='s1',source=child)],chapters=[dict(title='Results',text='[tab:s1]')])
        with zipfile.ZipFile(BytesIO(publish(b,'zip'))) as z:
            doc=Document(BytesIO(z.read('thesis.docx')))
            text='\n'.join(p.text for p in doc.paragraphs)
            for key in ['film','substrate']:
                self.assertIn(r['sources'][key]['sha256'],text)
            self.assertIn("a = 5 Å",text)

    def test_reject(self):
        data=diffraction()
        for invalid in [dict(kind='Crystal'),dict(sha256='a'*64),dict(indices=[]),
                        dict(indices=[dict(position=90,hkl=[3,1,1])])]:
            with self.assertRaises(ValueError):
                compute(project_input(dict(data,**invalid)))
