"""Readers for numeric tables and common single-scan instrument exports."""
import csv
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import numpy as np

from .models import Data, Settings

MAX_BYTES = 16 * 1024 * 1024


def _number(token):
    try:
        n = float(token)
        return n if math.isfinite(n) else None
    except ValueError:
        return None


def _table(text, name):
    lines = [line.strip() for line in text.splitlines()
             if line.strip() and not line.lstrip().startswith(("#", "//", "!", "%", "$"))]
    if not lines:
        raise ValueError("空文件")
    sample = lines[:500]
    delimiter = max([",", ";", "\t"], key=lambda d: sum(d in s for s in sample))
    if sum(";" in s for s in sample) >= max(2, len(sample) / 2):
        delimiter = ";"
    if sum(delimiter in s for s in sample) < min(2, len(sample)):
        delimiter = None

    def split(s):
        if not delimiter:
            return s.split()
        return [c.strip() for c in next(csv.reader([s], delimiter=delimiter))]

    def numeric(c):
        if delimiter == ";" and re.fullmatch(r"[-+]?\d+,\d+([Ee][-+]?\d+)?", c):
            c = c.replace(",", ".")
        return _number(c)

    counts = Counter()
    for line in lines[:2000]:
        tokens = split(line)
        if sum(numeric(c) is not None for c in tokens) >= 2:
            counts[len(tokens)] += 1
    if not counts:
        if any(len(split(line))>1 and any(numeric(v) is not None for v in split(line)) for line in lines):
            from .importers import from_grid
            data, _, warnings = from_grid(name, (split(line) for line in lines))
            return data, warnings
        raise ValueError("未找到两列数值，请检查分隔符、列名与数据格式")
    width = counts.most_common(1)[0][0]
    if width > 64:
        raise ValueError("最多支持 64 列")
    raw_rows = []
    header = None
    rows, skipped = [], 0
    for line in lines:
        tokens = split(line)
        if len(tokens) != width:
            if rows:
                skipped += 1
            continue
        values = [numeric(c) for c in tokens]
        if not any(v is not None for v in values):
            if not rows:
                header = tokens
            else:
                skipped += 1
            continue
        rows.append(values)
        raw_rows.append(tokens)
    cols = [i for i in range(width) if any(r[i] is not None for r in rows)]
    labels = []
    for i in cols:
        label = (header[i] if header else "") or f"Column {i+1}"
        if label in labels:
            label = f"{label}_{i+1}"
        labels.append(label)
    notices = []
    if skipped:
        notices.append(f"跳过 {skipped} 行非数据或列数不一致的记录")
    if len(cols) < width:
        notices.append(f"忽略 {width-len(cols)} 列非数值数据")
    categories=next(([row[j][:100] for row in raw_rows] for j in range(width)
                     if j not in cols and any(row[j] for row in raw_rows)), [])
    return Data(name=name, columns=labels, categories=categories, rows=[[r[i] for i in cols] for r in rows]), notices


def _xrdml(text, name):
    if re.search(r"<!DOCTYPE|<!ENTITY", text, re.I):
        raise ValueError("不支持带 DTD 的 XML")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError("XRDML 解析失败") from exc
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    blocks = root.findall(".//dataPoints")
    if len(blocks) != 1:
        raise ValueError("仅支持单扫描 XRDML，请先拆分多条谱线")
    block = blocks[0]
    y = [float(v) for v in (block.findtext("intensities") or block.findtext("counts") or "").split()]
    for axis in ("2Theta", "Omega"):
        pos = block.find(f"positions[@axis='{axis}']")
        if pos is None:
            continue
        if pos.findtext("listPositions"):
            x = [float(v) for v in pos.findtext("listPositions").split()]
        elif pos.findtext("startPosition") and pos.findtext("endPosition"):
            x = np.linspace(float(pos.findtext("startPosition")), float(pos.findtext("endPosition")), len(y))
        else:
            continue
        if len(x) != len(y) or pos.get("unit", "deg") != "deg":
            raise ValueError("位置与强度数量不匹配或角度单位不是 deg")
        return Data(name=name, columns=[axis, "Intensity"], rows=list(zip(x, y))), []
    raise ValueError("缺少 2Theta 或 Omega 扫描位置")


def _jcamp(text, name):
    fields, rows, mode = {}, [], ""
    error = "仅支持横轴为 ppm 的未压缩 JCAMP-DX XYPOINTS 或等步长 XYDATA"
    for line in text.splitlines():
        line = line.split("$$")[0].strip()
        if line.startswith("##"):
            key, _, value = line[2:].partition("=")
            mode = key.strip().upper()
            fields[mode] = value.strip()
        elif line and mode in ("XYPOINTS", "XYDATA"):
            try:
                values = [float(t) for t in re.split(r"[\s,;]+", line)]
                if mode == "XYPOINTS":
                    if len(values) % 2:
                        raise ValueError(error)
                    rows.extend(zip(values[::2], values[1::2]))
                else:
                    step = float(fields["DELTAX"]) if "DELTAX" in fields else (
                        float(fields["LASTX"]) - float(fields["FIRSTX"])) / (int(fields["NPOINTS"]) - 1)
                    xf = float(fields.get("XFACTOR", 1))
                    rows.extend((values[0] + i * step / xf, v) for i, v in enumerate(values[1:]))
            except (KeyError, ValueError, ZeroDivisionError) as exc:
                raise ValueError(error) from exc
    if fields.get("XUNITS", "").upper() != "PPM" or not rows or int(fields.get("NPOINTS", len(rows))) != len(rows):
        raise ValueError(error)
    return Data(name=name, columns=["ppm", "Intensity"], rows=[
        [x * float(fields.get("XFACTOR", 1)), y * float(fields.get("YFACTOR", 1))]
        for x, y in rows]), []


def read_data(name: str, raw: bytes):
    if len(raw) > MAX_BYTES:
        raise ValueError("文件不能超过 16 MiB")
    name = Path(name.replace("\\", "/")).name
    for encoding in (["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030", "latin1"]):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            pass
    else:
        raise ValueError("无法识别文本编码")
    if "\0" in text:
        raise ValueError("请先将仪器二进制数据导出为文本")
    suffix = Path(name).suffix.lower()
    if suffix == ".ras" and "*RAS_INT_START" in text:
        parts=text.split("*RAS_INT_START")
        if len(parts)!=2:
            raise ValueError("请拆分多段 RAS 扫描")
        text="2theta Intensity\n"+"\n".join(" ".join(row.split()[:2]) for row in parts[1].split("*RAS_INT_END")[0].splitlines())
    if suffix == ".uxd":
        text="\n".join(row for row in text.splitlines() if not row.lstrip().startswith(("_",";")))
    reader = {".xrdml": _xrdml, ".jdx": _jcamp, ".dx": _jcamp}.get(suffix, _table)
    data, notices = reader(text, name)
    return data, suggest(data), notices


def suggest(data):
    key = (data.name + " " + data.columns[0]).lower()
    if "xrr" in key or "qz" in key or "reflectivity" in key:
        kind = "XRR"
    elif re.search(r"rocking|omega|ω|\brc\b|_rc[_.]", key):
        kind = "RC"
    elif "ppm" in key or "nmr" in key:
        kind = "NMR"
    elif re.search(r"xrd|2theta|2θ|2-theta|two.theta", key):
        kind = "XRD"
    else:
        kind = "XY"
    s = Settings(kind=kind, y_unit="counts" if kind in ("XRD", "RC") else "a.u.")
    if kind == "NMR":
        s.model = "Lorentzian"
    if kind == "XRR":
        s.xrr_axis = "q" if "qz" in key else "2theta"
        s.log_detect = all(row[1] is None or row[1] > 0 for row in data.rows)
        s.prominence = 3
    return s
