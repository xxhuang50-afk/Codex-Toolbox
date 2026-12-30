"""Research Studio record contract v1. Raw bytes live only in the local project."""
import base64
import math
from .provenance import digest
import json
import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from . import __version__
from .analysis import analyze
from .materials import interface
from .cif_input import decode_interface
from .models import Job, Settings, Assignment
from .readers import read_data
from .reliability import lifetime, Stress
from .spectra import fit
from .studio import Plate, Panel

API_VERSION = "1.0"


class Input(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False,str_strip_whitespace=True)
    filename: str = Field(min_length=1,max_length=256)
    raw: str = Field(min_length=1,max_length=24_000_000)
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    sample: str = Field(min_length=1,max_length=100)
    experiment: str = Field(min_length=1,max_length=2048)
    kind: Literal["Raman","XPS","FMR-D","XRD","NMR","FMR","Crystal","Weibull","Studio"]
    unit: str = Field(default="mT",max_length=20)
    y_unit: str = Field(default="a.u.",max_length=24)
    centers: list[float] = Field(default_factory=list,max_length=6)
    width: float = Field(1.0,gt=0)
    eta: float = Field(.5,ge=0,le=1)
    wavelength: float = Field(1.5406,gt=0,le=100)
    indices: list[Assignment] = Field(default_factory=list,max_length=100)
    prominence: float = Field(5.0,gt=0,le=100)
    stress: Stress | None = None


def strict_life(raw):
    rows=[]
    for i,line in enumerate(raw.decode('utf-8-sig').splitlines(),1):
        if not line.strip():
            continue
        cells=re.split(r'\s*[,;\t]\s*|\s+',line.strip())
        if not rows and [c.lower() for c in cells] in (['time','event'],['时间','失效']):
            continue
        if len(cells)!=2 or cells[1] not in ('0','1'):
            raise ValueError(f"寿命表第 {i} 行有误，应为 time,event 两列，事件为 0 或 1")
        try:
            rows.append([float(cells[0]),int(cells[1])])
        except ValueError as error:
            raise ValueError(f"寿命表第 {i} 行时间无效") from error
    if not 2<=len(rows)<=200000:
        raise ValueError("需要 2 至 200000 行寿命数据")
    return rows


def _xrd_parent(payload):
    src=Input.model_validate(payload)
    if src.kind!="XRD" or not src.indices:
        raise ValueError("需要带有配对反射指数的 XRD。请先核对立方晶系及波长。")
    record,_,_=compute(src)
    a=record['results']['summary'].get('a')
    matches=[dict(hkl=k['hkl'],position=k['center'],a_A=k['a']) for k in record['results']['peaks'] if 'a' in k]
    if a is None or not matches:
        raise ValueError("反射未匹配，无法推导立方晶格常数")
    return float(a),dict(kind="XRD",name=record['source'],sha256=record['sha256'],
                         sample_id=record['sample_id'],experiment=record['experiment'],
                         parameters=record['fit_parameters'],peaks=matches,a_A=float(a),notes=record['notes'])


def compute(q: Input):
    raw=base64.b64decode(q.raw,validate=True)
    if digest(raw)!=q.sha256:
        raise ValueError("原始数据 SHA-256 与项目记录不一致，已拒绝运行")
    k=q.kind
    name=q.filename.replace('\\','/').split('/')[-1]
    params=q.model_dump(exclude={'filename','raw','sha256','sample','experiment','kind'},mode='json',exclude_unset=True)
    prep=[]
    if k=="Crystal":
        spec,sources=decode_interface(raw,_xrd_parent)
        out=interface(spec)
        if sources:
            out["sources"]=sources
            for side,meta in sources.items():
                label="薄膜" if side=="film" else "衬底"
                if meta.get("kind")=="XRD":
                    out["notes"].append(label+"由 XRD 在立方假设下重算，无原子基元。实际应变和物相须另行确认。")
                    out["notes"].extend(label+" XRD · "+note for note in meta["notes"])
                    continue
                if meta['occupancy'].startswith('assumed'):
                    out['notes'].append(label+"的 CIF 未给出占位列，按全占位处理。")
                if out["results"][side]["symmetry"]["number"]!=meta["number"]:
                    out['notes'].append(label+"声明空间群与重算结果不同，请复核原子、容差及设置。")
        params=spec.model_dump(mode='json')
        units="Å, Å², °, %, GPa"
        prep=["直接晶格行向量、倒易面法向、各自右手面内坐标系"]
        if any(m.get("kind")=="XRD" for m in sources.values()):
            prep.insert(0,"按输入波长与 hkl 重新拟合 XRD，取匹配的立方晶格常数均值")
        if any("declared" in m for m in sources.values()):
            prep.insert(0,"Gemmi 对称展开，周期边界同位点去重容差 1e-6 Å，采用 CIF 中心值")
    elif k=="Weibull":
        if q.unit not in {"s","h","day","cycle"}:
            raise ValueError("请选择寿命时间或循环单位")
        units=q.unit
        out=lifetime(strict_life(raw),q.stress)
        out["plots"][0]["xlabel"]="Time ("+q.unit+")" if q.unit!="cycle" else "Cycles"
    elif k=="Studio":
        # The source is the actual plate snapshot. Never claim possession of original bytes.
        obj=json.loads(raw.decode("utf-8-sig"))
        if not isinstance(obj,dict) or set(obj)!={"plate","sources"} or not isinstance(obj["sources"],list):
            raise ValueError("组图快照无效")
        plate=Plate.model_validate(obj['plate'])
        if len(obj["sources"])!=len(plate.panels) or any(not isinstance(x,dict) or
            not all(isinstance(x.get(f),str) for f in ("name","sha256")) for x in obj["sources"]):
            raise ValueError("组图来源不完整")
        units="按各面板坐标轴"
        params={"design":plate.design.model_dump(mode="json"),"sources":obj["sources"]}
        prep=[p.model_dump(mode="json",exclude={"data","compare","image"}) for p in plate.panels]
        out=dict(algorithm="Figure Studio / Plate",constraints="保留原面板、设计及处理步骤",
            uncertainty="组图本身无统计区间",results=dict(panels=len(plate.panels)),plots=plate.panels,
            design=plate.design,columns=plate.columns,notes=["校验对象为当前组图快照。原件摘要仅供比对，未包含原始文件。"])
    else:
        data,_,warnings=read_data(name,raw)
        if len(data.columns)!=2 or any(None in row for row in data.rows):
            raise ValueError("请提供完整的两列 X、Y 数据。多列文件可在可视化工作台选列。")
        unit={"XRD":"°","NMR":"ppm","XPS":"eV","Raman":"cm⁻¹"}.get(k,q.unit)
        units=unit+" / "+q.y_unit
        if k.startswith("FMR") and unit not in ("T","mT","Oe","kOe"):
            raise ValueError("请注明磁场单位 T、mT、Oe 或 kOe")
        prep=["按横轴升序排列，重复值取均值"]
        settings=Settings(kind=k if k in ("XRD","NMR","FMR") else "XY",x_unit=unit,y_unit=q.y_unit,
            wavelength=q.wavelength,indices=q.indices,prominence=q.prominence)
        job=Job(data=data,settings=settings)
        if k in ("XRD","NMR","FMR"):
            a=analyze(job)
            y=[None]*len(a["x"])
            for seg in a["segments"]:
                start=seg["start"]
                y[start:start+len(seg["y"])]=seg["y"]
            rows=list(map(list,zip(a['x'],a['y'],y)))
            if not a["peaks"]:
                raise ValueError("未识别有效峰，请检查信号类别与突出度")
            params=settings.model_dump(mode="json")
            out=dict(algorithm="PeakLab / "+settings.model,constraints="局部线性背景 + 峰组，半高全宽按横轴单位",
                results=dict(peaks=a['peaks'],summary=a["summary"]),uncertainty="旧拟合器不提供区间，R² 仅描述拟合优度。",
                notes=a["notes"],plots=[dict(data=dict(name=name,columns=["x","Signal","Fit"],rows=rows),ys=[1,2])])
            if k=="XRD":
                # Preserve missing predictions. A zero would falsely imply a fitted baseline.
                residual=[]
                windows=[None]*len(rows)
                ranges=[]
                for i,seg in enumerate(a["segments"],1):
                    start=seg["start"]
                    end=start+len(seg["y"])
                    windows[start:end]=[i]*(end-start)
                    ranges.append(dict(first_deg=a['x'][start],last_deg=a['x'][end-1],n=end-start))
                for row,window in zip(rows,windows,strict=True):
                    diff=None if row[2] is None else row[1]-row[2]
                    if diff is not None:
                        residual.append(diff)
                    row.extend((diff,window))
                if not residual:
                    raise ValueError("没有可核对的拟合区间")
                out["results"]["residual"]=dict(definition="Signal - Fit",unit=q.y_unit,
                    n=len(residual),total=len(rows),rmse=math.sqrt(math.fsum(d*d for d in residual)/len(residual)),
                    max_abs=max(map(abs,residual)),windows=ranges)
                out["plots"][0]["data"]["columns"]+=["Residual","Window"]
                out["plots"][0]["xrd_view"]="fit"
        else:
            params=dict(centers=q.centers,width=q.width,eta=None if k=="FMR-D" else q.eta)
            out=fit(job,q.centers,q.width,q.eta,k=="FMR-D")
        out['notes'][:0]=warnings
        out['plots'][0].update(xlabel={"XPS":"Binding energy","Raman":"Raman shift","XRD":"2θ",
            "NMR":"Chemical shift"}.get(k,"Field")+" ("+unit+")",ylabel="Signal ("+q.y_unit+")",
            reverse=k in ("XPS","NMR"))
    panels=[p if isinstance(p,Panel) else Panel.model_validate(p) for p in out.pop('plots')]
    layout=(out.pop('design',None),out.pop('columns',None))
    record=dict(schema=API_VERSION,source=name,datatype=k,units=units,sample_id=q.sample,
        experiment=q.experiment,preprocessing=prep,fit_parameters=params,software="PeakLab "+__version__,
        processed_utc=datetime.now(timezone.utc).isoformat(),sha256=q.sha256,**out)
    json.dumps(record,allow_nan=False)
    return record,panels,layout
