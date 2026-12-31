from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
import unittest
from zipfile import ZipFile

from docx import Document
from fastapi.testclient import TestClient
from peaklab.lineage import Trace, compare, index
from peaklab.publication import asset, publish
from peaklab.provenance import verify_package
from peaklab.server import app
from test_publication import draft


def rewrite(raw, change):
    """Build a consistent file list after edits to test cross-file checks in isolation."""
    with ZipFile(BytesIO(raw)) as z:
        files = {k:z.read(k) for k in z.namelist() if k != "SHA256.json"}
    change(files)
    content = BytesIO()
    with ZipFile(content, "w") as z:
        for k,b in files.items():
            z.writestr(k,b)
        z.writestr("SHA256.json", json.dumps({k:sha256(b).hexdigest() for k,b in files.items()}))
    return content.getvalue()


def change_json(files, name, change):
    data = json.loads(files[name])
    change(data)
    files[name] = json.dumps(data).encode()


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        book = draft()
        cls.paper = publish(book, "zip")
        cls.figure = asset(book.figures[0], book.items, "zip")

    def test_independent_image_and_input_checks(self):
        data = verify_package(BytesIO(self.paper))
        with ZipFile(BytesIO(self.paper)) as z:
            hashes = {k:sha256(z.read(k)).hexdigest() for k in z.namelist()}
            for file in data["assets"]:
                self.assertEqual(file["sha256"], hashes[file["path"]])
                self.assertEqual(file["keys"], ["a","b"])
            with ZipFile(BytesIO(z.read("thesis.docx"))) as doc:
                self.assertEqual(sha256(doc.read("word/media/image1.png")).hexdigest(), hashes["figures/main.png"])
            self.assertEqual(len(Document(BytesIO(z.read("thesis.docx"))).inline_shapes), 1)
            trace = json.loads(z.read("trace.json"))
            self.assertEqual(trace["scope"], "paper")
            self.assertNotIn('"raw"', z.read("trace.json").decode())
            cfg = draft().items[0].model_dump()
            del cfg["source"]["sha256"], cfg["source"]["raw"]
            b = json.dumps(cfg, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()
            self.assertEqual(sha256(b).hexdigest(), trace["items"][0]["settings_sha256"])

    def test_comparison_matrix(self):
        trace = Trace.model_validate(verify_package(BytesIO(self.paper))["trace"])
        original = draft()
        restored = type(original).model_validate_json(original.model_dump_json())
        self.assertEqual(index(restored.items, restored.figures, restored), trace.model_dump())
        self.assertEqual(compare(trace, draft()), {"matches":True,"issues":[]})
        for label, update in [
            ("分析参数", lambda b:setattr(b.items[1].source,"unit","day")),
            ("标签", lambda b:setattr(b.items[1],"label","revised")),
            ("顺序", lambda b:b.figures[0].keys.reverse()),
            ("图注", lambda b:setattr(b.figures[0],"caption","caption")),
            ("版式", lambda b:setattr(b.figures[0],"width",160)),
            ("正文", lambda b:b.chapters.reverse()),
            ("书目", lambda b:setattr(b,"bibliography","b Another edition")),
            ("编号顺序", lambda b:b.items.reverse()),
            ("项目缺少图件", lambda b:b.figures.clear()),
            ("项目缺少数据", lambda b:b.items.clear()),
        ]:
            b = draft()
            update(b)
            result = compare(trace,b)
            self.assertFalse(result["matches"])
            self.assertIn(label, " ".join(result["issues"]))
        b = draft()
        b.items[0].source.raw = "QQ=="
        with self.assertRaisesRegex(ValueError,"摘要"):
            compare(trace,b)
        b.items[0].source.sha256 = sha256(b"A").hexdigest()
        self.assertIn("项目来源不一致 a",compare(trace,b)["issues"])

    def test_figure_scope_and_http(self):
        client = TestClient(app)
        res = client.post("/api/research/verify",content=self.figure,
                          headers={"Content-Type":"application/octet-stream"})
        self.assertEqual(res.status_code,200)
        trace = res.json()["trace"]
        self.assertEqual(len(res.json()["assets"]),3)
        b = draft()
        b.chapters.reverse()
        b.title = "Different manuscript"
        def compare_http():
            return client.post("/api/research/compare",json={"trace":trace, "book":b.model_dump()})
        self.assertTrue(compare_http().json()["matches"])
        b.figures[0].dpi = 600
        self.assertFalse(compare_http().json()["matches"])
        trace["figures"][0]["keys"] = ["absent"]
        self.assertEqual(compare_http().status_code,422)

    def test_mismapped_assets_and_missing_index(self):
        for raw,update in [
            (self.paper,lambda f:f.pop("figures/main.png")),
            (self.paper,lambda f:f.pop("trace.json")),
            (self.paper,lambda f:change_json(f,"records.json",lambda x:x["b"].update(settings_sha256="1"*64))),
            (self.figure,lambda f:change_json(f,"layout.json",lambda x:x["figure"]["keys"].reverse())),
            (self.figure,lambda f:change_json(f,"trace.json",lambda x:x["figures"][0].update(keys=["x"]))),
            (self.paper,lambda f:f.update({"records.json":b'{"k":{},"k":{}}'})),
        ]:
            with self.assertRaises(ValueError):
                verify_package(BytesIO(rewrite(raw,update)))

    def test_repacked_manuscript_must_embed_the_right_image(self):
        def wrong_word(files):
            files["thesis.docx"] = rewrite(files["thesis.docx"],
                                          lambda d:d.update({"word/media/image1.png":b"different"}))
        def wrong_page(files):
            files["report.html"] = files["report.html"].replace(b"<figure>", b"<div>")
        for fmt, update in [("Word",wrong_word), ("HTML",wrong_page)]:
            with self.assertRaisesRegex(ValueError, fmt):
                verify_package(BytesIO(rewrite(self.paper, update)))
        b = draft()
        f = deepcopy(b.figures[0])
        f.key = "extra"
        f.keys.reverse()
        b.figures.append(f)
        data = publish(b, "zip")
        self.assertEqual(len(verify_package(BytesIO(data))["assets"]),4)
        def swap(files):
            a,b = "figures/main.png", "figures/extra.png"
            files[a],files[b] = files[b],files[a]
        with self.assertRaisesRegex(ValueError, "图序"):
            verify_package(BytesIO(rewrite(data,swap)))

    def test_legacy_and_case(self):
        def legacy(files):
            files.pop("trace.json")
            change_json(files,"records.json",lambda table:[r.pop("settings_sha256") for r in table.values()])
        old = verify_package(BytesIO(rewrite(self.figure,legacy)))
        self.assertIsNone(old["trace"])
        self.assertEqual(old["assets"],[])
        b = draft()
        twin = deepcopy(b.figures[0])
        twin.key = twin.key.upper()
        b.figures.append(twin)
        with self.assertRaisesRegex(ValueError,"大小写"):
            index(b.items,b.figures,b)
