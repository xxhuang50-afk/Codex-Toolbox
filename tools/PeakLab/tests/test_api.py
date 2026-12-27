import unittest

from fastapi.testclient import TestClient

from peaklab.server import app


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_offline_assets(self):
        for path in ("/", "/static/app.js", "/static/style.css", "/static/guide.html"):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(len(self.client.get("/api/config").json()["examples"]), 5)

    def test_import_to_figure(self):
        payload = self.client.post("/api/import?name=GaN_RC.csv",
            content=b"Omega,Counts\n-5,1\n-4,1\n-3,2\n-2,4\n-1,8\n0,10\n1,8\n2,4\n3,2\n4,1\n5,1",
            headers={"content-type": "application/octet-stream"}).json()
        payload.pop("notices")
        self.assertEqual(payload["settings"]["kind"], "RC")
        payload["settings"]["model"] = "Gaussian"
        result = self.client.post("/api/analyze", json=payload).json()
        self.assertEqual(len(result["peaks"]), 1)
        self.assertAlmostEqual(result["peaks"][0]["center"], 0, delta=.01)
        figure = self.client.post("/api/figure", json={"job": payload, "fmt": "svg"})
        self.assertEqual(figure.status_code, 200)
        self.assertIn("<svg", figure.text)

    def test_errors(self):
        for name in ["../source", "unknown.csv"]:
            self.assertEqual(self.client.get("/api/example", params={"name": name}).status_code, 422)
        self.assertEqual(self.client.post("/api/analyze", json={}).status_code, 422)
        self.assertEqual(self.client.post("/api/import?name=x", content="bad").status_code, 415)
        self.assertEqual(self.client.post("/api/validate",
            json={"settings": {"wavelength": 0}, "style": {}}).status_code, 422)
