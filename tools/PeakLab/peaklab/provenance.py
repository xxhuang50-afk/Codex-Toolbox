"""Local integrity checking only. The manifest is not a digital signature."""
import hashlib
import json
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(data):
    """Identity of the parsed input table, not the original instrument bytes."""
    return digest(data.model_dump_json().encode("utf8"))


def verify(path, inputs=None):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(set(names))!=len(names) or names.count("manifest.json")!=1:
            raise ValueError("缺失清单或存在重复路径")
        if z.getinfo("manifest.json").file_size > 2_000_000:
            raise ValueError("清单超过限制")
        record=json.loads(z.read("manifest.json"))
        hashes=record.get("sha256")
        if (record.get("schema")!="peaklab-integrity/1" or not isinstance(hashes,dict)
                or set(hashes)!=set(names)-{"manifest.json"}):
            raise ValueError("清单版本不支持或文件集合不一致")
        _verify_hashes(z,hashes)
        rows=record["sources"]
        if record["files"]!=[r["name"] for r in rows]:
            raise ValueError("输入顺序不匹配")
        if inputs is not None and [fingerprint(d) for d in inputs]!=[r["table_sha256"] for r in rows]:
            raise ValueError("输入数据不匹配")
        for i,r in enumerate(rows,1):
            if r["folder"] is None:
                continue
            folder=r["folder"]
            if not folder.startswith(f"{i:02d}_") or not all(folder+"/"+name in hashes
                for name in ("settings.json","series.csv","peaks.csv","plot."+record["format"])):
                raise ValueError("图与输入映射不完整")
        return record


def _verify_hashes(z,hashes):
    for name, expected in hashes.items():
        h=hashlib.sha256()
        with z.open(name) as stream:
            for buf in iter(lambda:stream.read(1024*1024),b""):
                h.update(buf)
        if h.hexdigest()!=expected:
            raise ValueError("校验失败 "+name)


def _unique_pairs(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("证据清单含同名字段")
    return obj


def _metadata(z, name):
    if z.getinfo(name).file_size > (20_000_000 if name == "records.json" else 1_000_000):
        raise ValueError("证据清单过大")
    try:
        return json.loads(z.read(name), object_pairs_hook=_unique_pairs)
    except (RecursionError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("证据清单格式无效") from exc


def verify_package(path):
    """Validate the publication ZIP in memory without extracting any path."""
    import re
    try:
        with zipfile.ZipFile(path) as z:
            names=z.namelist()
            if (len(names)>200 or len(set(names))!=len(names) or
                    not {"SHA256.json","records.json"}<=set(names) or
                    any(not re.fullmatch(r"(?:figures/)?[A-Za-z0-9_-]+[.][a-z0-9]+",k) for k in names)):
                raise ValueError("无法识别的包或文件路径")
            if not ({"figure.svg","figure.png","figure.pdf","layout.json"}<=set(names) or
                    {"thesis.docx","report.html","review.json"}<=set(names)):
                raise ValueError("缺失论文或图件")
            if (sum(x.file_size for x in z.infolist())>400_000_000 or
                    z.getinfo("SHA256.json").file_size>1_000_000 or
                    z.getinfo("records.json").file_size>20_000_000):
                raise ValueError("证据包超过校验上限")
            hashes=_metadata(z, "SHA256.json")
            if not isinstance(hashes,dict) or set(hashes)!=set(names)-{"SHA256.json"}:
                raise ValueError("文件清单不符")
            _verify_hashes(z,hashes)
            records=_metadata(z, "records.json")
            if not isinstance(records,dict) or not all(
                isinstance(d,dict) and isinstance(d.get("source"),str) and d.get("schema")=="1.0" and
                re.fullmatch("[a-f0-9]{64}",str(d.get("sha256"))) for d in records.values()):
                raise ValueError("无效的来源记录")
            trace = None
            assets = []
            if "trace.json" in hashes:
                from .lineage import Trace, validate_export, check_embedded_images
                model = Trace.model_validate(_metadata(z, "trace.json"))
                layout = _metadata(z, "layout.json") if "layout.json" in hashes else None
                assets = validate_export(model, records, hashes, layout)
                if model.scope == "paper":
                    check_embedded_images(z, assets, require_alt=not re.fullmatch(r"PeakLab 2\.[0-6]\.\d+",model.software))
                trace = model.model_dump(mode="json")
            elif any("settings_sha256" in r for r in records.values()):
                raise ValueError("新版证据包缺少项目索引")
            return dict(count=len(hashes),trace=trace,assets=assets,sources=[dict(key=k,name=v["source"],sha256=v["sha256"])
                                                   for k,v in records.items()])
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as e:
        raise ValueError("无法校验损坏、加密或不受支持的压缩包") from e
