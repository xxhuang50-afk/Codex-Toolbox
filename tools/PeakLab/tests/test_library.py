from io import BytesIO
from unittest.mock import patch
import unittest
from docx import Document
from matplotlib.figure import Figure
from fastapi.testclient import TestClient
from peaklab.server import app
from peaklab.library import search,extract


class Library(unittest.TestCase):
    def test_pdf_search(self):
        f=Figure()
        f.text(.1,.4,"Epitaxial strain and orientation")
        b=BytesIO()
        f.savefig(b,format='pdf')
        d=extract('paper.pdf',b.getvalue())
        top=search([d],"epitaxial")['hits'][0]
        self.assertEqual(top['page'],1)
        self.assertIn("strain",top["excerpt"])

    def test_docx_and_subtitle(self):
        doc=Document()
        doc.add_paragraph("晶格失配需要参照衬底。缺陷引发松弛。")
        data=BytesIO()
        doc.save(data)
        d=extract('source.docx',data.getvalue())
        a=extract('video.srt',b"1\n00:00:01,000 --> 00:00:02,000\nresonance frequency")
        self.assertEqual(search([a,d],"衬底")['hits'][0]['sha256'],d.sha256)
        self.assertEqual(search([a,d],"notfoundxy")['hits'],[])
        self.assertTrue(search([a,d],"")['hits'])
        d.pages[0]+='?'
        with self.assertRaises(ValueError):
            search([d],"text")

    @patch("peaklab.library.MODEL","")
    def test_off(self):
        client=TestClient(app)
        self.assertEqual(client.post('/api/research/translate',json={"excerpt":"short"}).status_code,422)
        self.assertEqual(client.post('/api/research/import?name=scan.pdf',content=b'bad',
                         headers={'content-type':'application/octet-stream'}).status_code,422)
