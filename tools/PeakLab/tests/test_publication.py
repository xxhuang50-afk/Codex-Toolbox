from io import BytesIO
import unittest
from zipfile import ZipFile
from docx import Document
from fastapi.testclient import TestClient
from test_figures import pair
from peaklab.server import app
from peaklab.publication import Book, Chapter, review


def draft():
    items,f=pair()
    return Book(title="Materials",author="Test",version=1,items=items,figures=[f],
        chapters=[Chapter(title="讨论",text="见 [fig:main] [tab:b] [@b] <script>alert(1)</script>"),
                  Chapter(title="方法",text="[@a] [@b]")],bibliography="a A. et al.\nb B. et al.")


class Thesis(unittest.TestCase):
    def test_order(self):
        b=draft()
        self.assertEqual(review(b)['references'][0],"[1] B. et al.")
        b.chapters.reverse()
        self.assertEqual(review(b)['references'][0],"[1] A. et al.")
        self.assertIn("图 1 表 2 [2]",review(b)['chapters'][1][1])
        b.bibliography="a A\na A"
        b.chapters[0].text="[tab:z] [fig:bad] [@oops"
        self.assertGreaterEqual(len(review(b)['errors']),5)
        self.assertEqual(TestClient(app).post('/api/research/book?fmt=docx',json=b.model_dump()).status_code,422)

    def test_documents(self):
        r=TestClient(app).post('/api/research/book?fmt=zip',json=draft().model_dump())
        self.assertEqual(r.status_code,200)
        with ZipFile(BytesIO(r.content)) as z:
            doc=Document(BytesIO(z.read("thesis.docx")))
            self.assertEqual(len(doc.tables),2)
            self.assertEqual(len(doc.inline_shapes),1)
            self.assertNotIn(b"<script>",z.read("report.html"))
            self.assertIn("图 1 表 2 [1]",z.read("report.html").decode())
            self.assertIn('figures/main.svg',z.namelist())

    def test_tamper(self):
        b=draft()
        b.items[0].source.raw="QQ=="
        self.assertEqual(TestClient(app).post('/api/research/book?fmt=docx',json=b.model_dump()).status_code,422)
