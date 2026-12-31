"""Stateless local HTTP adapter. No persistent data store or external services."""
from pathlib import Path

from fastapi import FastAPI, Body, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from . import __version__
from .flow import Flow, process, NAMES as STEP_NAMES
from .importers import Digitize, digitize, load_files
from .studio import Design, Panel, Plate, render_plate, PALETTES, FAMILIES, KINDS
from .assistant import Instruction, plan_command, MODEL
from .analysis import analyze, correlate
from .batch import bundle
from .models import Batch, Correlation, Export, Job, Settings, Style
from .plotting import render
from .readers import read_data
from .samples import NAMES, example

STATIC = Path(__file__).parent / "static"
app = FastAPI(title="PeakLab", version=__version__, docs_url=None, redoc_url=None)
from .quick import router as quick_router
from .bench import router as bench_router
app.include_router(quick_router)
app.include_router(bench_router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def constraints(request, call_next):
    if int(request.headers.get("content-length", 0)) > 64 * 1024 * 1024:
        return JSONResponse({"detail": "单次请求超过 64 MiB，请分批操作"}, status_code=413)
    if request.method == "POST" and request.headers.get("content-type", "").split(";")[0] not in (
            "application/json", "application/octet-stream"):
        return JSONResponse({"detail": "数据类型错误"}, status_code=415)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(ValidationError)
@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    issue = exc.errors()[0]
    msg = ".".join(str(k) for k in issue["loc"] if k != "body")
    return JSONResponse({"detail": f"{msg} {issue['msg']}"}, status_code=422)


@app.exception_handler(ValueError)
async def user_error(request, exc):
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/config")
def config():
    return {"examples": NAMES, "style": Style(), "version": __version__,
            "design": Design(), "palettes": PALETTES, "families": FAMILIES,
            "kinds": KINDS, "ops": STEP_NAMES, "local_model": bool(MODEL)}


def _response(parsed):
    data, settings, notices = parsed
    return dict(data=data, settings=settings, notices=notices)


@app.get("/api/example")
def sample(name: str):
    return _response(example(name))


@app.post("/api/import")
def upload(name: str = Query(max_length=256), raw: bytes = Body(media_type="application/octet-stream")):
    return _response(read_data(name, raw))


@app.post("/api/validate")
def validate_settings(settings: Settings, style: Style):
    return {"settings": settings, "style": style}


@app.post("/api/analyze")
def analysis(job: Job):
    return analyze(job)


@app.post("/api/nmr-similarity")
def compare_nmr(left: Job, right: Job):
    from .analysis import similarity
    return similarity(left, right)


@app.post("/api/correlation")
def pearson(query: Correlation):
    return correlate(query)


@app.post("/api/figure")
def figure(request: Export):
    mime = {"svg": "image/svg+xml", "png": "image/png", "pdf": "application/pdf"}
    return Response(render(request), media_type=mime[request.fmt])


@app.post("/api/batch")
def batch(request: Batch):
    return Response(bundle(request), media_type="application/zip")


@app.post("/api/load")
def load(name: str = Query(max_length=256), raw: bytes = Body(media_type="application/octet-stream")):
    return load_files(name, raw)


@app.post("/api/digitize")
def extract(q: Digitize):
    return digitize(q)


@app.post("/api/process")
def transform(q: Flow):
    return process(q)


@app.post("/api/plan")
def plan(q: Instruction):
    return plan_command(q)


@app.post("/api/plate")
def compose(q: Plate, vector: bool=False):
    result = render_plate(q,vector=vector)
    if q.fmt == "preview":
        return result
    mime = {"svg": "image/svg+xml", "png": "image/png", "pdf": "application/pdf"}
    return Response(result, media_type=mime[q.fmt])


@app.post("/api/verify-flow")
def verify_flow(design: Design, panel: Panel):
    return dict(design=design, panel=panel.model_dump(exclude={"settings","image","data","compare"}))


@app.get("/api/studio-example")
def studio_example(name: str):
    if name not in ("Materials_demo.xlsx", "Raman_trace.png"):
        raise ValueError("未知示例")
    return load_files(name, (STATIC.parent/"examples"/name).read_bytes())


from typing import Literal
from .lineage import Trace, compare
from .publication import Book, Item, Figure as ResearchFigure, asset, publish

MIMES={"csv":"text/csv","docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",
       "html":"text/html","zip":"application/zip","pdf":"application/pdf","png":"image/png","svg":"image/svg+xml"}


@app.post("/api/research/figure")
def research_figure(figure: ResearchFigure,items: list[Item]=Body(max_length=6),
                    fmt: Literal["preview","zip","svg","pdf","png","csv"]="preview", vector: bool=False):
    data=asset(figure,items,fmt,vector=vector)
    if fmt=="preview":
        return data
    return Response(data,media_type=MIMES[fmt])


@app.post("/api/research/references")
def reference_preview(text:str=Body(max_length=4_000_000),bibliography:str=Body(max_length=320000)):
    from .references import preview
    return preview(text,bibliography)


@app.post("/api/research/book")
def research_book(book: Book,fmt: Literal["check","html","docx","zip","restore"]="check"):
    if fmt=="restore":
        return book
    data=publish(book,fmt)
    if fmt=="check":
        return data
    return Response(data,media_type=MIMES[fmt],headers={"Content-Disposition":"attachment"})

from .knowledge import Archive, Documents, DocumentText, export, merge
from .library import extract, search, translate


@app.post("/api/research/knowledge/export")
def library_export(library: Documents):
    return export(library)


@app.post("/api/research/knowledge/merge")
def library_merge(current: Documents, archive: Archive):
    return merge(current,archive)


@app.post("/api/research/compare")
def compare_export(trace: Trace, book: Book):
    return compare(trace, book)


@app.post("/api/research/verify")
def verify_export(raw: bytes=Body(media_type="application/octet-stream")):
    from io import BytesIO
    from .provenance import verify_package
    return verify_package(BytesIO(raw))


@app.post("/api/research/import")
def import_paper(name: str=Query(max_length=256), raw: bytes=Body(media_type="application/octet-stream")):
    return extract(name,raw)


@app.post("/api/research/search")
def retrieve(library:list[DocumentText]=Body(max_length=40), query:str=Body(max_length=300)):
    return search(library,query)


@app.post("/api/research/translate")
def translate_excerpt(excerpt:str=Body(embed=True,min_length=1,max_length=800)):
    return translate(excerpt)
