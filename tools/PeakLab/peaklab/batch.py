"""Export reproducible figure bundles without writing uploaded files to disk."""
import csv
import io
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

from . import __version__
from .provenance import digest, fingerprint
from .analysis import analyze
from .models import Batch, Export
from .plotting import render


def csv_bytes(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    for row in rows:
        writer.writerow([("'" + c) if isinstance(c, str) and c.lstrip().startswith(("=", "+", "-", "@"))
                         else c for c in row])
    return stream.getvalue().encode("utf-8-sig")


def peaks_table(result, settings):
    u, v = settings.unit, settings.y_unit
    labels = dict(center=f"Center ({u})", height=f"Height ({v})", fwhm=f"FWHM ({u})",
                  area=f"Area ({v}·{u})", eta="eta", r2="R²")
    labels.update({"XRD": {"d": "d (Å)", "hkl": "hkl", "a": "a (Å)", "mismatch": "Mismatch (%)"},
                   "RC": {"arcsec": "FWHM (arcsec)"}, "NMR": {"hz": "FWHM (Hz)"},
                   "XRR": {"q": "qz (Å⁻¹)"}}.get(settings.kind, {}))
    return [list(labels.values())] + [[p.get(k) for k in labels] for p in result["peaks"]]


def series_table(result, settings):
    y = np.asarray(result["y"])
    fitted = np.full_like(y, np.nan)
    for seg in result["segments"]:
        fitted[seg["start"]:seg["start"]+len(seg["y"])] = seg["y"]
    yield settings.xlabel, settings.ylabel, f"Fit ({settings.y_unit})", f"Residual ({settings.y_unit})"
    for x, v, fit in zip(result["x"], y, fitted):
        yield (x, v, None, None) if np.isnan(fit) else (x, v, fit, v-fit)


def bundle(request: Batch):
    out = io.BytesIO()
    rows = [["File", "Mode", "Status", "Detected", "Fitted", "Mean a (Å)", "Mismatch (%)",
             "Thickness (nm)", "Notes"]]
    lines = []
    first = request.jobs[0]
    if request.overlay:
        if len(request.jobs) < 2 or any((j.settings.kind, j.settings.xlabel) !=
                (first.settings.kind, first.settings.xlabel) for j in request.jobs):
            raise ValueError("叠加图至少需要两条相同类型和横轴单位的谱线")
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
        hashes, sources = {}, []
        def put(name, payload):
            raw = payload.encode("utf8") if isinstance(payload,str) else payload
            hashes[name] = digest(raw)
            z.writestr(name,raw)
        for i, job in enumerate(request.jobs, 1):
            sources.append(dict(name=job.data.name, table_sha256=fingerprint(job.data), folder=None))
            s, name = job.settings, job.data.name
            folder = f"{i:02d}_" + re.sub(r"[^\w.-]", "_", Path(name).stem)[:70]
            try:
                result = analyze(job)
                fig = render(Export(job=job, style=request.style, fmt=request.fmt), result)
            except (ValueError, RuntimeError, OverflowError) as error:
                rows.append([name, s.kind, "error", "", "", "", "", "", str(error)])
                continue
            sources[-1]["folder"] = folder
            put(f"{folder}/plot.{request.fmt}", fig)
            put(f"{folder}/peaks.csv", csv_bytes(peaks_table(result, s)))
            put(f"{folder}/series.csv", csv_bytes(series_table(result, s)))
            put(f"{folder}/settings.json", s.model_dump_json(indent=2))
            summary = result["summary"]
            rows.append([name, s.kind, "ok" if not result["notes"] else "warning", result["detected"],
                         len(result["peaks"]), summary.get("a"), summary.get("mismatch"),
                         summary.get("thickness"), " / ".join(result["notes"])])
            if request.overlay:
                lines.append((name, result))
        if len(lines) >= 2:
            put(f"overlay.{request.fmt}",
                       render(Export(job=first, style=request.style, fmt=request.fmt), overlay=lines))
        put("summary.csv", csv_bytes(rows))
        put("style.json", request.style.model_dump_json(indent=2))
        z.writestr("manifest.json", json.dumps({"schema":"peaklab-integrity/1",
                   "sources":sources, "sha256":hashes, "build":"recovery-dev05", "peaklab": __version__, "format": request.fmt,
                   "files": [j.data.name for j in request.jobs]}, ensure_ascii=False, indent=2))
    return out.getvalue()
