from io import BytesIO
from zipfile import ZipFile
from unittest import TestCase
from peaklab.batch import bundle
from peaklab.models import Batch, Job
from peaklab.provenance import verify


class Trace(TestCase):
    def test_trace_and_replacement(self):
        job=Job(data=dict(name="sim.csv",columns=["a","b"],rows=[[i,i%7] for i in range(21)]),
                settings=dict(kind="XY"))
        raw=bundle(Batch(jobs=[job,job],overlay=True))
        r=verify(BytesIO(raw),[job.data,job.data])
        self.assertIn("overlay.svg",r["sha256"])
        self.assertNotEqual(r["sources"][0]["folder"],r["sources"][1]["folder"])
        job.data.rows[0][1]=23
        with self.assertRaises(ValueError):
            verify(BytesIO(raw),[job.data,job.data])
        for suffix in ["plot.svg","series.csv","settings.json"]:
            fake=BytesIO()
            with ZipFile(BytesIO(raw)) as z, ZipFile(fake,"w") as out:
                for name in z.namelist():
                    out.writestr(name,b"changed" if name.endswith(suffix) else z.read(name))
            fake.seek(0)
            with self.assertRaises(ValueError):
                verify(fake)
