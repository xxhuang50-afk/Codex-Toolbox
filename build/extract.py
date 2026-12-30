"""Extract only the signed bundle inputs, preserving original Unix modes for repacking."""
import json,os,zipfile
from pathlib import Path
m=Path(__file__).resolve().parent
folder=Path(os.environ["MAC_SIGN"]).resolve()
folder.mkdir(parents=True,exist_ok=False)
modes={}
with zipfile.ZipFile(m/'PeakLab-2.7.2-macOS-arm64.zip') as z:
    for f in z.infolist():
        k=f.filename
        if '/site-packages/' in k and ('/test/' in k or '/tests/' in k):
            continue
        assert not f.is_dir() and (folder/k).resolve().is_relative_to(folder)
        assert k not in modes
        modes[k]=f.external_attr>>16
        z.extract(f, folder)
(m/'modes.json').write_text(json.dumps(modes),'utf-8')
