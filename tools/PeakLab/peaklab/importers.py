"""In-memory spreadsheet, document, instrument and raster data adapters."""
import base64
import io
import json
import math
import re
import shlex
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from pydantic import Field

from .models import Data, Model, Settings
from .readers import MAX_BYTES, read_data, suggest

IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
BOOKS = {".xlsx", ".xlsm", ".xls", ".docx", ".pdf", ".ods", ".json", ".cif"}


def clean_number(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(str(value).replace("−", "-").replace(" ", "").replace(" ", ""))
        return result if math.isfinite(result) else None
    except (ValueError, OverflowError):
        return None


def from_grid(name, grid):
    """Trim metadata, keep numeric columns and first text label column."""
    rows, header, start = [], [], False
    for source in grid:
        if len(source) > 128 or len(rows) >= 200000:
            raise ValueError("表格超过 128 列或 20 万行")
        values = [clean_number(v) for v in source]
        if all(v is None for v in values):
            if not start and any(v is not None and str(v).strip() for v in source):
                header = list(source)
            continue
        start = True
        rows.append((source, values))
    if len(rows) < 2:
        raise ValueError("至少需要两行有效数据")
    width = max(len(v) for _, v in rows)
    keep = [i for i in range(width) if any(i < len(v) and v[i] is not None for _,v in rows)]
    labels = []
    for j in range(width):
        if j not in keep:
            cand = [str(row[j])[:100] if j<len(row) and row[j] is not None else "" for row,_ in rows]
            if any(cand):
                labels = cand
                break
    columns = []
    for j in keep:
        key = str(header[j] or "").strip() if j < len(header) else ""
        key = key or f"Column {j+1}"
        while key in columns:
            key += "_"
        columns.append(key)
    numbers = [[v[i] if i < len(v) else None for i in keep] for _,v in rows]
    notes = []
    if len(keep) == 1:
        columns.insert(0,"Index" if columns[0]!="Index" else "Row")
        numbers = [[i+1,*v] for i,v in enumerate(numbers)]
        notes.append("只有一个数值列，已生成行号 X")
    if width > len(keep):
        notes.append("非数值列不参与计算，首个文本列可用作分类标签")
    data = Data(name=name, columns=columns, rows=numbers, categories=labels)
    return data, suggest(data), notes


def _archive(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if len(z.infolist()) > 4000 or sum(i.file_size for i in z.infolist()) > 70*1024**2:
            raise ValueError("解压内容过大，请拆分文档")


def _sheets(suffix, raw):
    stream = io.BytesIO(raw)
    if suffix in (".xlsx", ".xlsm", ".ods", ".docx"):
        _archive(raw)
    if suffix in (".xlsx", ".xlsm"):
        import openpyxl
        book = openpyxl.load_workbook(stream, read_only=True, data_only=True, keep_links=False)
        try:
            for sheet in book.worksheets:
                if sheet.sheet_state == "visible":
                    if (sheet.max_row or 0) * (sheet.max_column or 0) > 3_000_000:
                        raise ValueError("工作表过大，请清除多余空白行列")
                    yield sheet.title, sheet.values
        finally:
            book.close()
    elif suffix == ".xls":
        import xlrd
        book = xlrd.open_workbook(file_contents=raw, on_demand=True)
        try:
            for sheet in book.sheets():
                if not sheet.visibility:
                    yield sheet.name, (sheet.row_values(i) for i in range(sheet.nrows))
        finally:
            book.release_resources()
    elif suffix == ".docx":
        import docx
        for i, table in enumerate(docx.Document(stream).tables, 1):
            yield f"表 {i}", ([cell.text for cell in row.cells] for row in table.rows)
    elif suffix == ".pdf":
        import pdfplumber
        with pdfplumber.open(stream) as pdf:
            for i, page in enumerate(pdf.pages[:30], 1):
                for j, table in enumerate(page.extract_tables(), 1):
                    yield f"第{i}页 表{j}", table
    elif suffix == ".ods":
        from lxml import etree
        with zipfile.ZipFile(stream) as z:
            tree = etree.fromstring(z.read("content.xml"),parser=etree.XMLParser(
                resolve_entities=False, no_network=True))
        for t in tree.iter("{*}table"):
            rows = []
            for r in t.iter("{*}table-row"):
                cells = []
                for c in r:
                    attr = {k.split("}")[-1]:v for k,v in c.attrib.items()}
                    v = attr.get("value","".join(c.itertext()))
                    if v or len(cells)<128:
                        cells.extend([v]*min(128-len(cells),int(attr.get("number-columns-repeated","1"))))
                if any(cells):
                    rows.append(cells)
            yield next((v for k,v in t.attrib.items() if k.endswith("}name")), "Sheet"), rows
    elif suffix == ".json":
        items = json.loads(raw)
        if isinstance(items,dict) and "columns" in items and "rows" in items:
            yield "表", [items["columns"], *items["rows"]]
        elif isinstance(items,list) and items and isinstance(items[0],dict):
            keys = list(items[0])
            yield "表", [keys,*[[row.get(k) for k in keys] for row in items]]
        elif isinstance(items,list) and items and isinstance(items[0],list):
            yield "表", items
        else:
            raise ValueError("JSON 需为行对象数组、二维数组或含 columns 与 rows 的对象")
    elif suffix == ".cif":
        # Simple CIF loops. Exclude multiline text fields; do not infer symmetry.
        for i,chunk in enumerate(re.split(r"(?im)^\s*loop_\s*$", raw.decode("utf8"))[1:],1):
            headers, rows = [], []
            for line in chunk.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("_") and not rows:
                    headers.append(line.split()[0])
                else:
                    if line.startswith(("_",";","data_","stop_")):
                        break
                    tokens = shlex.split(line,comments=True)
                    if len(tokens)!=len(headers):
                        break
                    rows.append([re.sub(r"(?<=\d)\(\d+\)$","",v) for v in tokens])
            if rows:
                yield f"loop {i}", [headers,*rows]


def _image(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("图片不能超过 16 MiB")
    try:
        with Image.open(io.BytesIO(raw), formats=["PNG","JPEG","TIFF","BMP","WEBP"]) as source:
            if source.width * source.height > 24_000_000 or min(source.size)<2:
                raise ValueError("图片要求宽高至少 2，像素总数不超过 2400 万")
            rgba = ImageOps.exif_transpose(source).convert("RGBA")
            image = Image.new("RGB",rgba.size,"white")
            image.paste(rgba,mask=rgba.getchannel("A"))
            return image
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("图片损坏或格式不受支持") from exc


def decode_image(encoded):
    try:
        return _image(base64.b64decode(encoded,validate=True))
    except ValueError as exc:
        raise ValueError("请重新导入图片") from exc


def _raster(name, raw):
    img = _image(raw)
    original = img.size
    img.thumbnail((3000,3000),Image.Resampling.LANCZOS)
    stream = io.BytesIO()
    img.save(stream,format="PNG")
    image = base64.b64encode(stream.getvalue()).decode("ascii")
    values = np.asarray(img.convert("L")).mean(axis=0)
    data = Data(name=name,columns=["Column (px)","Mean gray (0–255)"],
                rows=[[i,float(v)] for i,v in enumerate(values)])
    notes = ["图像数据列为每列像素的平均灰度。图表截图请先标定坐标并取色。"]
    if original!=img.size:
        notes.append(f"原始尺寸 {original[0]} × {original[1]}，已等比缩至 {img.width} × {img.height}")
    return dict(data=data,settings=Settings(kind="XY",x_unit="px",y_unit="gray"),notices=notes,image=image)


class Digitize(Model):
    image: str = Field(max_length=24_000_000)
    name: str
    bounds: tuple[int,int,int,int]
    limits: tuple[float,float,float,float]
    color: str = Field(pattern="^#[0-9a-fA-F]{6}$")
    tolerance: float = Field(55,gt=0,le=220)
    log_y: bool = False
    log_x: bool = False


def digitize(q: Digitize):
    """Trace a single colour in an axis-aligned plot at pixel resolution."""
    img = decode_image(q.image)
    left, top, right, bottom = q.bounds
    x0,y0,x1,y1 = q.limits
    if not (0 <= left < right < img.width and 0 <= top < bottom < img.height and x0 != x1 and y0 != y1):
        raise ValueError("请检查图像边界和坐标范围，两个端点必须不同")
    if (q.log_y and min(y0,y1)<=0) or (q.log_x and min(x0,x1)<=0):
        raise ValueError("对数坐标的上下限都须为正")
    color = np.array(list(bytes.fromhex(q.color[1:])),dtype=np.float32)
    region = np.asarray(img)[top:bottom+1, left:right+1]
    mask = np.sum((region.astype(np.float32)-color)**2,axis=2)<=q.tolerance**2

    def coord(start, end, f, log):
        return start*(end/start)**f if log else start+(end-start)*f

    pixels, rows = [], []
    for i in np.flatnonzero(mask.any(axis=0)):
        h = float(np.median(np.flatnonzero(mask[:,i])))
        pixels.append([int(i) + left, h + top])
        rows.append([coord(x0,x1,i/(right-left),q.log_x),coord(y0,y1,1-h/(bottom-top),q.log_y)])
    if len(rows)<2:
        raise ValueError("未找到连续的目标颜色，请重新取色或增大容差")
    data=Data(name=q.name[:220]+" · 提取曲线",columns=["X","Y"],rows=rows)
    return dict(data=data,settings=Settings(kind="XY",y_unit="a.u."),pixels=pixels,
                coverage=len(rows)/(right-left+1),notices=["图像提取得到近似坐标，请核对原图、坐标范围和取色结果。"])


def load_files(name: str, raw: bytes):
    """Expand a file into independent tables. Never run formulas or macros."""
    name = Path(name.replace("\\","/")).name
    suffix = Path(name).suffix.lower()
    if len(raw)>MAX_BYTES:
        raise ValueError("单文件不能超过 16 MiB")
    if suffix in IMAGES:
        return {"files":[_raster(name,raw)],"warnings":[]}
    if suffix not in BOOKS:
        data,s,notes=read_data(name,raw)
        return {"files":[dict(data=data,settings=s,notices=notes)],"warnings":[]}
    files, warnings = [], []
    try:
        for i,(title,grid) in enumerate(_sheets(suffix,raw)):
            if i>=30:
                warnings.append("每个文件最多读取 30 个表")
                break
            try:
                d,s,n = from_grid((name+" · "+title)[:255],grid)
            except ValueError as exc:
                warnings.append(f"{title} · {str(exc)[:90]}")
                continue
            if sum(len(f['data'].rows)*len(f['data'].columns) for f in files)+len(d.rows)*len(d.columns)>3_000_000:
                raise ValueError("文件数据过多，请拆成多个文件")
            files.append(dict(data=d,settings=s,notices=n))
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("文件无法解析，请检查格式、加密状态或导出为 CSV") from exc
    if not files:
        raise ValueError("未找到可读数值表。扫描件请导入为图片，表格请检查数值或公式缓存。")
    return dict(files=files,warnings=warnings)
