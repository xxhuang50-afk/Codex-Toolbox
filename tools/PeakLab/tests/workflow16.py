"""Run from PeakLab with a new output directory. Requires Chrome, Node and Playwright."""
from io import BytesIO
from pathlib import Path
import json,os,sys,subprocess,time
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from xrd16_reference import fixture, PRESET, audit
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from peaklab.desktop import LocalService
from peaklab.publication import Book
from peaklab.lineage import Trace, compare
from peaklab.provenance import verify_package
from docx import Document
import pdfplumber


def verify(out):
    def load(n):
        return json.loads((out/n).read_bytes())
    b=Book.model_validate(load('project.json'))
    f=b.figures[0]
    assert f.editable and f.residuals and f.alt
    raw=(out/'synthetic-xrd.csv').read_bytes()
    rec=load('analysis.json')
    result=audit(raw,(out/'residuals.csv').read_bytes(),rec)
    for name in ['figure.zip','publication.zip']:
        with (out/name).open('rb') as handle:
            report=verify_package(handle)
        t=Trace.model_validate(report['trace'])
        assert compare(t,b)['matches']
        with ZipFile(out/name) as z:
            r=json.loads(z.read('records.json'))['s1']
            for field in ['results','fit_parameters','algorithm','sample_id','experiment','sha256','units']:
                assert rec[field]==r[field],field
            if name=='figure.zip':
                for n in ['figure.svg','figure.png','figure.pdf','layout.json','records.json']:
                    (out/n).write_bytes(z.read(n))
                svg=ET.fromstring(z.read('figure.svg'))
                assert svg.find('{*}desc').text==f.alt
                assert svg.get('aria-labelledby')==svg.find('{*}desc').get('id')
                strings=[s.text for s in svg.findall('.//{*}text')]
                assert {'2θ (°)','Signal (counts)','Residual (counts)','Signal − Fit','Signal','Fit'}<=set(strings)
                series=[g for g in svg.findall('.//{*}g') if g.get('id','').startswith('line2d_')]
                assert any(len(g.findall('.//{*}use'))>10 for g in series)
                assert len({p.get('style').split('stroke-dasharray:')[1].split(';')[0] for g in series
                           for p in g.findall('.//{*}path') if 'stroke-dasharray:' in p.get('style','')})>=2
                with pdfplumber.open(BytesIO(z.read('figure.pdf'))) as plots:
                    p=plots.pages[0]
                    assert abs(float(p.width)*25.4/72-160)<.01 and abs(float(p.height)*25.4/72-84)<.01
            else:
                for n in ['thesis.docx','report.html']:
                    (out/n).write_bytes(z.read(n))
                assert z.read('figures/f1.png')==(out/'figure.png').read_bytes()
                doc=Document(out/'thesis.docx')
                paras=[p.text for p in doc.paragraphs]
                assert any('见 图 1 和 表 1' in s for s in paras)
                assert any(f.caption in s and s.startswith('图 1') for s in paras)
                assert len(doc.inline_shapes)==len(doc.tables)==1
                assert doc.inline_shapes[0]._inline.docPr.get('descr')==f.alt
                tree=doc._element
                w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                links=[v.get(w+'anchor') for v in tree.iter(w+'hyperlink')]
                marks=[v.get(w+'name') for v in tree.iter(w+'bookmarkStart')]
                assert links==['Fig1','Table1'] and set(links)<=set(marks)
                result['word']=dict(links=links,bookmarks=marks,alt=f.alt,caption=f.caption,tables=len(doc.tables))
    result['checks']=['Chrome file import','source and fit settings','CSV residuals','project reload',
        'vector text','markers + different dashes','physical page size','embedded PNG sequence','figure and paper ZIP']
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),'utf8')
    print(result['peaks'],result['fitted'],result['rmse_counts'],result['max_ref_curve_counts'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Do not disable assertions')
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/PRESET.name).write_bytes(PRESET.read_bytes())
    (out/'synthetic-xrd.csv').write_bytes(fixture())
    svc=LocalService(0)
    svc.worker.start()
    try:
        for _ in range(600):
            if svc.ready or svc.error:break
            time.sleep(.1)
        if not svc.ready:raise RuntimeError(svc.error or 'startup timeout')
        subprocess.run(['node','tests/workflow16.cjs',str(out)],check=True,timeout=180,
            env={**os.environ,'PEAK_TEST_PORT':str(svc.socket.getsockname()[1])})
    finally:
        svc.close()
    verify(out)
