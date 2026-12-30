"""Compare the inputs to a publication export without sharing raw input in its index."""
import base64
from html import unescape
import json
import re
from io import BytesIO
from zipfile import ZipFile

from lxml import etree
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import __version__
from .provenance import digest

Hex = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
Key = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,39}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Entry(Strict):
    key: Key
    raw_sha256: Hex
    settings_sha256: Hex


class PanelMap(Strict):
    key: Key
    keys: list[Key] = Field(min_length=1, max_length=6)
    figure_sha256: Hex


class Trace(Strict):
    format: Literal["peaklab-trace/1"]
    scope: Literal["figure", "paper"]
    software: str = Field(min_length=1, max_length=80)
    items: list[Entry] = Field(max_length=48)
    figures: list[PanelMap] = Field(max_length=48)
    paper_sha256: Hex | None


def identity(obj):
    return digest(json.dumps(obj, sort_keys=True, allow_nan=False, ensure_ascii=False,
                             separators=(",", ":")).encode("utf8"))


def entry(item):
    # Raw is verified separately. Normalization happens once, in the same typed models as export.
    data = base64.b64decode(item.source.raw, validate=True)
    if digest(data) != item.source.sha256:
        raise ValueError("当前项目数据摘要不一致 " + item.key)
    settings = item.model_dump(mode="json", exclude={"source": {"raw", "sha256"}})
    return Entry(key=item.key, raw_sha256=item.source.sha256, settings_sha256=identity(settings))


def figure_spec(figure):
    # Preserve the exact DEV11 identity when no additional presentation options are used.
    obj=figure.model_dump(mode="json")
    for key, default in (("columns",0),("height",None),("shared","none"),("titles",[]),("editable",False),("residuals",False),("alt","")):
        if obj.get(key)==default:
            obj.pop(key,None)
    return obj


def panel(figure):
    return PanelMap(key=figure.key, keys=figure.keys,
                    figure_sha256=identity(figure_spec(figure)))


def manuscript(book):
    # Text-library documents are not a part of the published manuscript.
    payload = book.model_dump(mode="json", exclude={"items", "figures", "library"})
    for field in ("abstract","keywords","contents"):
        if not payload.get(field):
            payload.pop(field,None)
    for chapter in payload.get("chapters",[]):
        if not chapter.get("key"):
            chapter.pop("key",None)
    payload["data_order"] = [item.key for item in book.items]
    payload["figure_order"] = [figure.key for figure in book.figures]
    return identity(payload)


def lookup(rows, label):
    result = {row.key: row for row in rows}
    if len(result) != len(rows):
        raise ValueError("重复" + label + "编号")
    return result


def index(items, figures, book=None):
    trace = Trace(format="peaklab-trace/1", scope="paper" if book else "figure",
                  software="PeakLab " + __version__, items=[entry(i) for i in items],
                  figures=[panel(f) for f in figures], paper_sha256=manuscript(book) if book else None)
    validate_links(trace)
    return trace.model_dump(mode="json")


def validate_links(trace):
    items = lookup(trace.items, "数据")
    figs = lookup(trace.figures, "图")
    if len({k.casefold() for k in figs}) != len(figs):
        raise ValueError("图编号不能仅有大小写差异，以免解压时混淆")
    if trace.scope == "figure" and (len(figs) != 1 or trace.paper_sha256 is not None):
        raise ValueError("图件索引不完整")
    if trace.scope == "paper" and trace.paper_sha256 is None:
        raise ValueError("缺少文稿摘要")
    for f in trace.figures:
        if not set(f.keys) <= items.keys():
            raise ValueError("图件缺少关联来源 " + f.key)


def validate_export(trace, records, hashes, layout):
    """Cross-check links after all archive bytes have been checked independently."""
    validate_links(trace)
    if [e.key for e in trace.items] != list(records):
        raise ValueError("数据清单与索引不符")
    for item in trace.items:
        r = records[item.key]
        if (item.raw_sha256 != r["sha256"] or item.settings_sha256 != r.get("settings_sha256")
                or r.get("software") != trace.software):
            raise ValueError("来源、参数或软件版本与索引不符 " + item.key)
    expected = {"records.json", "trace.json"}
    if trace.scope == "paper":
        expected.update(("report.html", "thesis.docx", "review.json"))
    else:
        expected.add("layout.json")
        f = trace.figures[0]
        if (not isinstance(layout, dict) or not isinstance(layout.get("figure"), dict)
                or layout["figure"].get("keys") != f.keys or layout["figure"].get("key") != f.key
                or identity(layout["figure"]) != f.figure_sha256):
            raise ValueError("面板顺序或图件设置与索引不一致")
    assets = []
    for f in trace.figures:
        paper = trace.scope == "paper"
        prefix = "figures/" + f.key if paper else "figure"
        for ext in (("png", "svg") if paper else ("png", "pdf", "svg")):
            name = prefix + "." + ext
            expected.add(name)
            assets.append(dict(path=name, key=f.key, keys=f.keys, sha256=hashes.get(name)))
    if set(hashes) != expected:
        raise ValueError("索引与实有图件不一致")
    return assets


def check_embedded_images(archive, assets, *, require_alt=False):
    """Check the ordered PNG sequence actually used in both of our generated paper formats."""
    expected = [a["sha256"] for a in assets if a["path"].endswith(".png")]
    html = archive.read("report.html")
    images = re.finditer(rb'<figure><img alt="[^"]*" src="data:image/png;base64,([A-Za-z0-9+/=]+)"', html)
    if [digest(base64.b64decode(m[1], validate=True)) for m in images] != expected:
        raise ValueError("HTML 中的图像或图序不符")
    alts=[unescape(x.decode('utf8')) for x in re.findall(rb'<figure><img alt="([^"]*)" src=',html)]
    del images, html
    with ZipFile(BytesIO(archive.read("thesis.docx"))) as word:
        if (len(word.infolist()) > 256 or len(set(word.namelist())) != len(word.namelist()) or
                sum(f.file_size for f in word.infolist()) > 400_000_000):
            raise ValueError("文档结构超限")
        def xml(name):
            if word.getinfo(name).file_size > 24_000_000:
                raise ValueError("文档 XML 超限")
            parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
            return etree.fromstring(word.read(name), parser)
        try:
            rels = xml("word/_rels/document.xml.rels")
            targets = {r.get("Id"):r.get("Target") for r in rels}
            document = xml("word/document.xml")
            prefix = "{http://schemas.openxmlformats.org/"
            attribute = prefix + "officeDocument/2006/relationships}embed"
            if require_alt:
                descriptions=[n.get("descr") for n in document.iter(prefix+"drawingml/2006/wordprocessingDrawing}docPr")]
                if descriptions!=alts or any(not s or not s.strip() for s in descriptions):
                    raise ValueError("Word 与 HTML 图像替代文字缺失或不一致")
            actual = []
            cache = {}
            for blip in document.iter(prefix + "drawingml/2006/main}blip"):
                target = targets[blip.get(attribute)]
                if not re.fullmatch(r"media/image\d+\.png", target or ""):
                    raise ValueError("Word 图像引用与导出格式不符")
                if target not in cache:
                    cache[target] = digest(word.read("word/" + target))
                actual.append(cache[target])
        except (KeyError, etree.XMLSyntaxError) as exc:
            raise ValueError("无法解析 Word 图像关系") from exc
        if actual != expected:
            raise ValueError("Word 中的图像或图序不符")


def compare(trace, book):
    """Report per-input deltas. A one-figure ZIP does not restrict unrelated project work."""
    validate_links(trace)
    items = lookup(book.items, "数据")
    figures = lookup(book.figures, "图")
    issues = []
    for ref in trace.items:
        if ref.key not in items:
            issues.append("项目缺少数据 " + ref.key)
            continue
        local = entry(items[ref.key])
        if ref.raw_sha256 != local.raw_sha256:
            issues.append("项目来源不一致 " + ref.key)
        if ref.settings_sha256 != local.settings_sha256:
            issues.append("分析参数、样品信息或标签已变 " + ref.key)
    for ref in trace.figures:
        if ref.key not in figures:
            issues.append("项目缺少图件 " + ref.key)
            continue
        local = panel(figures[ref.key])
        if ref.keys != local.keys:
            issues.append("面板来源或顺序已变 " + ref.key)
        elif ref.figure_sha256 != local.figure_sha256:
            issues.append("图注、版式或导出设置已变（含替代文字） " + ref.key)
    if trace.scope == "paper" and trace.paper_sha256 != manuscript(book):
        issues.append("正文、书目、标题、作者或图表编号顺序已变")
    if trace.software != "PeakLab " + __version__:
        issues.append("导出软件版本与当前版本不同")
    return dict(matches=not issues, issues=issues)
