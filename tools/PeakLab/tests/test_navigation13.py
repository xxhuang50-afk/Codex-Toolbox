from io import BytesIO
import re
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from test_publication import draft
from peaklab.lineage import Trace, compare, identity, manuscript
from peaklab.provenance import verify_package
from peaklab.publication import publish, review


class Navigation(unittest.TestCase):
    def test_export(self):
        b=draft()
        b.contents=True
        b.chapters[1].key='methods'
        b.abstract='See [sec:methods] [@a] "x"'
        b.keywords='XRD'
        b.figures[0].caption='See [sec:methods]'
        self.assertEqual(review(b)['abstract'],'See 第 2 章 [1] "x"')
        b.chapters.reverse()
        self.assertEqual(review(b)['abstract'],'See 第 1 章 [1] "x"')
        raw=publish(b,'zip')
        with ZipFile(BytesIO(raw)) as z:
            html=z.read("report.html").decode()
            anchors=re.findall(r'<a id="(\w+)"',html)
            links=re.findall(r'<a href="#(\w+)"',html)
            self.assertEqual(set(links),{'Chapter1','Chapter2','Fig1','Table2','Ref1','Ref2'})
            self.assertFalse(set(links)-set(anchors))
            self.assertIn('关键词　XRD',html)
            with ZipFile(BytesIO(z.read("thesis.docx"))) as word:
                tree=ET.fromstring(word.read("word/document.xml"))
                w="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
                self.assertEqual([x.get(w+'anchor') for x in tree.iter(w+'hyperlink')],links)
                self.assertEqual([x.get(w+'name') for x in tree.iter(w+'bookmarkStart')],anchors)
                ids=[x.get(w+'id') for x in tree.iter(w+'bookmarkEnd')]
                self.assertEqual(len(set(ids)),len(anchors))
        trace=Trace.model_validate(verify_package(BytesIO(raw))["trace"])
        self.assertTrue(compare(trace,b)["matches"])
        b.abstract='Changed'
        self.assertFalse(compare(trace,b)["matches"])

    def test_legacy_hash_and_invalid_keys(self):
        b=draft()
        expected=dict(title=b.title,author=b.author,version=1,bibliography=b.bibliography,
                      chapters=[dict(title=c.title,text=c.text) for c in b.chapters],
                      data_order=['a','b'],figure_order=['main'])
        self.assertEqual(manuscript(b),identity(expected))
        b.chapters[0].key=b.chapters[1].key="a"
        b.abstract="[sec:gone] [sec:unfinished"
        self.assertEqual(len(review(b)["errors"]),3)
        with self.assertRaises(ValueError):
            publish(b,"docx")
