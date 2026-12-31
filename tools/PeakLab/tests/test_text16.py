import unittest
from io import BytesIO
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from html import escape
from test_publication import draft
from test_lineage import rewrite
from peaklab.lineage import Trace,compare,figure_spec
from peaklab.provenance import verify_package
from peaklab.publication import review,publish


class Descriptions(unittest.TestCase):
    def test_propagation_and_change(self):
        b=draft()
        self.assertNotIn('alt',figure_spec(b.figures[0]))
        self.assertNotIn('residuals',figure_spec(b.figures[0]))
        self.assertTrue(any('替代文字' in t for t in review(b)['warnings']))
        desc='示意图 <test> "film" & substrate'
        b.figures[0].alt=desc
        data=publish(b,'zip')
        t=Trace.model_validate(verify_package(BytesIO(data))['trace'])
        self.assertTrue(compare(t,b)['matches'])
        b.figures[0].alt='revised'
        self.assertFalse(compare(t,b)['matches'])
        with ZipFile(BytesIO(data)) as z:
            self.assertIn('alt="'+escape(desc)+'"',z.read('report.html').decode())
            svg=ET.fromstring(z.read('figures/main.svg'))
            self.assertEqual(svg.find('{*}desc').text,desc)
            self.assertEqual(svg.get('aria-labelledby'),svg.find('{*}desc').get('id'))
            with ZipFile(BytesIO(z.read('thesis.docx'))) as doc:
                tree=ET.fromstring(doc.read('word/document.xml'))
                self.assertEqual(tree.find('.//{*}docPr').get('descr'),desc)
                self.assertEqual(len(tree.findall('.//{*}tblHeader')),2)
        def changed(files):
            files['report.html']=files['report.html'].replace(escape(desc).encode(),b'replaced')
        with self.assertRaisesRegex(ValueError,'替代文字'):
            verify_package(BytesIO(rewrite(data,changed)))
