import base64
from pathlib import Path
import unittest
from peaklab.records import Input,digest,compute,strict_life


def source(k,raw,**kw):
    return Input(kind=k,raw=base64.b64encode(raw).decode(),sha256=digest(raw),filename="a.csv",
                 sample="T01",experiment="test",**kw)


class Record(unittest.TestCase):
    def test_contract(self):
        raw=(Path(__file__).resolve().parents[1]/"peaklab/examples/Si_Powder_XRD.csv").read_bytes()
        q=source("XRD",raw,indices=[dict(position=28.44,hkl=[1,1,1])])
        r,p,_=compute(q)
        self.assertTrue(set("source datatype units sample_id experiment preprocessing algorithm fit_parameters constraints results uncertainty software processed_utc sha256".split())<=r.keys())
        self.assertAlmostEqual(r["results"]["summary"]["a"],5.431,delta=.003)
        self.assertEqual(p[0].ys,[1,2])
        q.sha256="0"*64
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            compute(q)

    def test_input(self):
        self.assertEqual(strict_life(b"time,event\n1,0\n2,1"),[[1,0],[2,1]])
        for raw in [b"1,1\n2,1\n4,",b"1,1\n2,1\n3,2",b"1,0,1\n2,0"]:
            with self.assertRaises(ValueError):
                strict_life(raw)
