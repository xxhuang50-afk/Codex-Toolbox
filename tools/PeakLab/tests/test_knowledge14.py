from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fastapi.testclient import TestClient
from test_publication import draft
from peaklab.publication import publish
from peaklab.server import app
from peaklab.knowledge import export, merge, text_id
from peaklab.library import search,extract


class Exchange(unittest.TestCase):
    def test_videonotes_exports(self):
        root=Path(__file__).resolve().parents[2]/'VideoNotes-Local'
        if not root.is_dir():
            self.skipTest("requires full Toolbox sources")
        program="""from engine import parse_subtitle,write_outputs
import sys
from pathlib import Path
folder=Path(sys.argv[1])
write_outputs(folder,'transcript',parse_subtitle(folder/'test.vtt'))"""
        with tempfile.TemporaryDirectory() as dst:
            Path(dst,'test.vtt').write_text("WEBVTT\n\n00:00:01.020 --> 00:00:05.000\nsignal\n\n00:00:09.340 --> 00:00:11.100\n晶格 <b>应变</b> 3 < 5\n","utf8")
            other=extract("early.txt",b"text elsewhere")
            for system in ("Windows","macOS"):
                subprocess.run([sys.executable,"-c",program,dst],cwd=root/system,check=True)
                data=extract("transcript.json",Path(dst,"transcript.json").read_bytes())
                hit=search([other,data],"应变")['hits'][0]
                self.assertEqual((hit['start'],hit['end'],hit['cue'],hit['segment']),(9.34,11.1,2,2))
                self.assertEqual(hit['text_sha256'],data.text_sha256)
                self.assertIn('3 < 5',hit['excerpt'])

    def test_word_table(self):
        raw=publish(draft(),"docx")
        d=extract("thesis.docx",raw)
        self.assertIn("参数 / 区间 | 数值或说明",search([d],"数值或说明")['hits'][0]['excerpt'])
        self.assertLess(d.pages[0].index("表 1"),d.pages[0].index("参数 / 区间"))

    def test_exchange_validation(self):
        client=TestClient(app)
        docs=[extract(x+".txt",x.encode()) for x in ["alpha","beta"]]
        current=[docs[0].model_dump()]
        archive=client.post('/api/research/knowledge/export',json=[d.model_dump() for d in docs]).json()
        self.assertEqual(archive['schema_id'],'knowledge/1')
        def send():
            return client.post('/api/research/knowledge/merge',json=dict(archive=archive,current=current))
        self.assertEqual(send().json(),dict(added=[docs[1].model_dump()],skipped=['alpha.txt']))
        archive['documents'][0]['filename']='renamed'
        self.assertEqual(send().status_code,422)
        archive['documents'][0]['filename']='alpha.txt'
        archive['documents'][0]['pages'][0]='changed'
        self.assertEqual(send().status_code,422)
        self.assertEqual(client.post('/api/research/book?fmt=restore',
            json=dict(version=1,title='x',chapters=[dict(title='x')],library=archive['documents'])).status_code,422)
        with self.assertRaisesRegex(ValueError,'相同来源'):
            merge([docs[0].model_copy(update=dict(pages=['x'],text_sha256=text_id(['x'])))],export(docs))
        self.assertEqual(len(current),1)

    def test_limits_and_timestamps(self):
        for raw in (b'{}',b'[{"start":8,"end":2,"text":"x"}]',b'[{"start":0,"end":NaN,"text":"x"}]'):
            with self.assertRaises(ValueError):
                extract("video.json",raw)
        big=extract('big.txt',b'A'*750001)
        with self.assertRaisesRegex(ValueError,'150'):
            merge([big],export([extract('next.txt',b'B'*750000)]))
