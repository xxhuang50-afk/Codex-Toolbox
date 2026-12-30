import json
import unittest
from fastapi.testclient import TestClient
from peaklab.references import preview,parse_lines
from peaklab.server import app

FULL={"id":"a","title":"Grains\nunder load","author":[{"given":"A.","family":"Wu"},{"literal":"Lab"}],
      "DOI":"https://doi.org/10.5555/DEMO","issued":{"date-parts":[[2022,4]]},"container-title":"Fixture"}


class Citations(unittest.TestCase):
    def test_doi_collision_and_preview(self):
        raw=json.dumps([FULL,dict(FULL,id="b",DOI="doi:10.5555/demo"),{"id":"a","title":"Another"},42])
        out=preview(raw,"a Manual item")
        self.assertEqual(out["added"][0],"a_2 A. Wu, Lab. Grains under load. Fixture. 2022. https://doi.org/10.5555/demo")
        self.assertEqual(len(out["skipped"]),2)
        self.assertTrue(out["added"][1].startswith("a_3 "))
        entries="a Manual item\n"+"\n".join(out["added"])
        self.assertEqual(preview(raw,entries)["added"],[])
        self.assertTrue(parse_lines(entries)[3])
        self.assertTrue(any("重复 DOI" in x for x in parse_lines(entries+"\nd DOI:10.5555/Demo")[3]))

    def test_malformed_and_private(self):
        for raw in ["[", "{}",'[]',json.dumps([FULL]*501)]:
            with self.assertRaises(ValueError):
                preview(raw,"")
        with self.assertRaisesRegex(ValueError,"原书目"):
            preview(json.dumps([FULL]),"bad")
        q=dict(FULL,id=67,note="private",abstract="unpublished")
        payload={"text":"\ufeff"+json.dumps([q]),"bibliography":""}
        r=TestClient(app).post("/api/research/references",json=payload)
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.json()["added"][0].startswith("ref"))
        self.assertNotIn("private",r.text)
        self.assertNotIn("unpublished",r.text)
