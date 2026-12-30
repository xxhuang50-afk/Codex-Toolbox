"""Run from tools/PeakLab with Chrome and Playwright. Bind only an ephemeral loopback port."""
import os,sys,time,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from peaklab.desktop import LocalService

test = 'tests/crystal10.cjs' if '--crystal' in sys.argv else 'tests/research.cjs'
if '--trace' in sys.argv:
    from io import BytesIO
    from zipfile import ZipFile
    from test_publication import draft
    from test_lineage import rewrite, change_json
    from peaklab.publication import publish, asset
    out = Path(sys.argv[1])
    book = draft()
    (out/'sample11.json').write_text(book.model_dump_json(),encoding='utf8')
    for name, blob, image, copy in [
        ('paper11.zip', publish(book,'zip'), 'figures/main.png','renamed11.png'),
        ('figure11.zip', asset(book.figures[0],book.items,'zip'), 'figure.pdf','copied11.pdf')]:
        (out/name).write_bytes(blob)
        with ZipFile(BytesIO(blob)) as z:
            (out/copy).write_bytes(z.read(image))
    def legacy(files):
        files.pop('trace.json')
        change_json(files,'records.json',lambda rows:[r.pop('settings_sha256') for r in rows.values()])
    (out/'legacy11.zip').write_bytes(rewrite(blob,legacy))
    test='tests/trace11.cjs'

if '--journey' in sys.argv:
    test='tests/journey.cjs'
    os.environ['PEAK_STAGE']=sys.argv[sys.argv.index('--journey')+1]
if '--save' in sys.argv:test='tests/save18.cjs'
svc=LocalService(0)
svc.worker.start()
try:
    for _ in range(600):
        if svc.ready or svc.error:
            break
        time.sleep(.1)
    if not svc.ready:
        raise RuntimeError(svc.error or 'Server startup timeout')
    os.environ['PEAK_TEST_PORT']=str(svc.socket.getsockname()[1])
    subprocess.run(['node',test,sys.argv[1]],check=True,timeout=160)
finally:
    svc.close()
