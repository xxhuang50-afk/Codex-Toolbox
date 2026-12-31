from io import BytesIO
import unittest
from zipfile import ZipFile
from peaklab.provenance import verify_package
from peaklab.publication import publish
from test_publication import draft


class Integrity(unittest.TestCase):
    def test_integrity(self):
        data=publish(draft(),"zip")
        self.assertEqual(verify_package(BytesIO(data))['sources'][0]['key'],'a')
        for option in ('change','extra','remove'):
            out=BytesIO()
            with ZipFile(BytesIO(data)) as src, ZipFile(out,'w') as dest:
                for name in src.namelist():
                    if option=='remove' and name=='thesis.docx':
                        continue
                    dest.writestr(name,b'bad' if option=='change' and name=='report.html' else src.read(name))
                if option=='extra':
                    dest.writestr('../unexpected.txt',b'not allowed')
            with self.assertRaises(ValueError):
                verify_package(out)
