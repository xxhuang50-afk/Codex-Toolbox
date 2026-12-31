"""DEV21 quick-plot only. No filesystem/network access, no mutation of input data."""
import csv
import io
import re
from collections import Counter
from math import cos, radians, sqrt
from pathlib import Path

import numpy as np
from fastapi import APIRouter, Body, Query, Response
from openpyxl import Workbook
from pydantic import Field
from scipy import ndimage
from scipy.integrate import cumulative_trapezoid, trapezoid
from scipy.interpolate import CubicSpline
from scipy.signal import savgol_filter

from .analysis import bragg
from .flow import asls
from .importers import clean_number, from_grid, load_files
from .models import Data, Model
from .readers import MAX_BYTES

router = APIRouter(prefix="/api/bench")

SIGNALS = {
    "XRR": r"xrr|reflectivity|\bqz\b|反射率",
    "RC": r"rocking|omega|ω|摇摆曲线",
    "XPS": r"xps|binding\s*energy|结合能",
    "Raman": r"raman|拉曼",
    "XRD": r"xrd|2\s*[-_ ]?\s*(?:theta|θ|th\b)|two.theta|衍射",
    "NMR": r"nmr|ppm|核磁",
    "FMR": r"fmr|ferromagnetic resonance|铁磁共振",
    "FTIR": r"ft[-_ ]?ir|wavenumber|红外",
    "PL": r"photoluminescence|\bpl\b|光致发光",
    "UV": r"uv[-_ ]?vis|absorbance|transmittance|吸光度|透射率",
    "Hall": r"hall|霍尔",
    "CV": r"capacitance|c[-_ ]?v\b|电容",
    "IV": r"i[-_ ]?v\b|voltage.*current|电压.*电流",
    "Life": r"weibull|lifetime|失效时间|寿命",
    "Temp": r"temperature|温度",
    "Time": r"\btime\b|时间",
}


def decode(raw):
    for encoding in (["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030", "latin1"]):
        try:
            text = raw.decode(encoding)
            if "\0" in text:
                raise ValueError("二进制数据请用仪器软件导出为文本")
            return text, encoding
        except UnicodeDecodeError:
            continue
    raise ValueError("无法判断文本编码")


def number(v, delim):
    v = v.strip().replace("−", "-")
    if delim in (";", "\t") and re.fullmatch(r"[+-]?\d+,\d+(?:[eEdD][+-]?\d+)?", v):
        v = v.replace(",", ".")
    return clean_number(re.sub(r"(?<=\d)[Dd](?=[+-]?\d+$)", "e", v))


def read_text(name, raw):
    text, encoding = decode(raw)
    lines = text.splitlines()
    if len(lines) > 240000 or any(len(l) > 100000 for l in lines):
        raise ValueError("文件过大，请按扫描拆分")
    def fields(line, d):
        return next(csv.reader([line], delimiter=d, skipinitialspace=True)) if d else line.split()
    def score(d):
        widths = Counter()
        for line in lines[:1200]+lines[-60:]:
            cells = fields(line, d)
            if len(cells) > 1 and sum(number(v, d) is not None for v in cells) >= 2:
                widths[len(cells)] += 1
        return max((n * min(w, 6) for w, n in widths.items()), default=0)
    delim = max(["\t",";",",","|",""], key=score)
    header, units, rows, dropped, start, dec = [], [], [], [], None, False
    for i,line in enumerate(lines):
        if not line.strip():
            continue
        fields0 = fields(line.strip(" \ufeff").lstrip("#").strip(" "), delim)
        if len(fields0) > 128:
            raise ValueError("数据列超过 128 列，请拆分文件")
        row = [number(v, delim) for v in fields0]
        n = sum(x is not None for x in row)
        if start is None:
            if line.lstrip().startswith(("#","//")) and n:
                continue
            if n and len(row)>1 and row[0] is None and not header and re.search(
                r"temp|time|scan|sample|step|wavelength|voltage|current|range|仪器|温度|日期|波长",fields0[0],re.I):
                continue
            if n < 2 and not (n == 1 and (len(row)==1 or (len(header)==len(row) and any(re.search(r"^(X|Y|Index|Name|标签|样品|时间|名称|2theta|2θ|intensity)\b",c,re.I) for c in header)))):
                if not n and len(row)>1:
                    if header and len(header)==len(row) and all(re.fullmatch(
                        r"[()\[\] °%Åµμ²³⁻¹a-zA-Z0-9./^-]*",v) and (len(v)<9 or v.startswith(("(","["))) for v in fields0) and any(
                        re.search(r"°|^\(|^\[|^counts$|^cps$",v,re.I) for v in fields0):
                        units = fields0
                    else:
                        header,units = fields0,[]
                continue
            start = i
        if line.lstrip().startswith(("#","//")):
            dropped.append(i+1)
            continue
        if not n:
            dropped.append(i+1)
            # An invalid instrument row must interrupt a line, not bridge a gap.
            if len(row) > 1 and rows and len(row)==len(rows[-1]):
                rows.append([None]*len(row))
            continue
        if delim in (";", "\t") and any("," in v and w is not None for v,w in zip(fields0,row)):
            dec = True
        rows.append([v if v is not None else (c.strip() or None) for v,c in zip(row,fields0)])
    if not rows:
        raise ValueError("未识别出数值区，请检查分隔符")
    if units:
        header = [(c.strip()+" "+u.strip()).strip() for c,u in zip(header,units)]
    positions = [j for j,r in enumerate(rows) if any(isinstance(v,float) for v in r)]
    data,settings,notes = from_grid(name, ([header] if header else [])+rows)
    if len(rows)>200000:
        raise ValueError("超出 20 万行，请拆分数据")
    if len(positions) != len(rows):
        out = [[None]*len(data.columns) for _ in rows]
        for j,r in zip(positions,data.rows):
            out[j] = r
        data.rows = out
        if data.categories:
            labels = [""]*len(rows)
            for j,label in zip(positions,data.categories):
                labels[j]=label
            data.categories=labels
    if dec:
        notes.append("按小数逗号解析，请核对预览")
    if dropped:
        notes.append(f"数据区 {len(dropped)} 行非数值或注释（行号 {dropped[:6]}），请核对")
    counts = Counter(map(len,rows))
    if len(counts)>1:
        notes.append("行宽不一致，缺项留空")
    return {"files":[dict(data=data,settings=settings,notices=notes,
        info={"encoding":encoding,"delimiter":delim or "空格","start":start+1,
              "skipped":len(dropped),"decimalComma":dec})],"warnings":[]}, "\n".join(lines[:start])[:32000]


@router.post("/import")
def ingest(name: str = Query(max_length=255), raw: bytes = Body(media_type="application/octet-stream")):
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("每个文件须非空且不超过 16 MiB")
    name = Path(name.replace("\\","/")).name
    suffix = Path(name).suffix.lower()
    meta = ""
    if suffix in (".csv",".txt",".dat",".tsv",".xy",".xye",".asc",".prn",""):
        result,meta = read_text(name,raw)
    else:
        result = load_files(name,raw)
        if suffix in (".xrdml",".uxd",".ras"):
            meta = decode(raw)[0][:32000]
    for item in result["files"]:
        t, settings, notes = item["data"], item["settings"], item["notices"]
        info = item.setdefault("info",{})
        cols = t.columns
        x = next((j for j,c in enumerate(cols) if re.search(
            r"2\s*[-_ ]?(theta|θ|th\b)|raman shift|binding energy|^qz\b|^ppm\b|^x(?:\W|$)|横坐标", c, re.I)),0)
        y = next((j for j,c in enumerate(cols) if x!=j and re.search(
            r"intens|counts|cps|强度|^y(?:\W|$)",c,re.I)),int(x==0))
        settings.x,settings.y = x,y
        label=" ".join(cols)+" "+t.name.replace("_"," ")+" "+meta[:800]
        domain = next((k for k,p in SIGNALS.items() if re.search(p,label,re.I)),settings.kind)
        settings.kind = domain if domain in ("XRD","NMR","XRR","RC") else "XY"
        wave = re.search(r"(?:wavelength|lambda|kalpha1|波长|λ)(?:[^>\n]*>|[ :=_()\[\]ÅA]*)(\d+(?:\.\d+)?)\s*(nm|Å|A|<)",meta,re.I)
        if wave:
            w = float(wave[1])*(10 if wave[2].lower()=="nm" else 1)
            if 0<w<100:
                info["wave"]=w
                settings.wavelength=w
        xs = [r[x] for r in t.rows if r[x] is not None]
        dup = len(xs)-len(set(xs))
        dx = np.diff(xs)
        gaps = sum(any(v is None for v in row) for row in t.rows)
        if dup:
            notes.append(f"{dup} 个重复 X，保留原顺序")
        if np.any(dx<0) and np.any(dx>0):
            notes.append("X 往返变化，未自动排序")
        if gaps:
            notes.append(f"{gaps} 行含空值，曲线断开显示")
        if domain=="NMR":
            settings.model="Lorentzian"
        info.update(domain=domain, x=x, y=y, duplicates=dup, gaps=gaps, descending=bool(len(dx) and np.all(dx<0)))
    return result

class Operation(Model):
    data: Data
    x: int = Field(ge=0)
    ys: list[int] = Field(min_length=1,max_length=63)
    op: str
    n: float = 1
    other: int | None = None
    axis: str = "y"
    strength: int = Field(1,ge=0,le=2)
    low: float | None = None
    high: float | None = None
    wave: float | None = Field(None,gt=0,lt=100)
    count: int = Field(1000,ge=3,le=200000)


def numeric(a):
    return [float(v) if np.isfinite(v) else None for v in a]


def require_grid(x):
    dx = np.diff(x)
    if not np.isfinite(x).all() or not (np.all(dx>0) or np.all(dx<0)):
        raise ValueError("此操作需要连续单调的 X，请先检查缺失、往返扫描和重复点")


def shirley(x,y):
    # Build from integrated background-corrected counts; support both scan directions.
    base = np.linspace(y[0],y[-1],len(y))
    for _ in range(100):
        a = cumulative_trapezoid(y-base,x,initial=0)
        if abs(a[-1]) < 1e-14:
            raise ValueError("Shirley 净面积接近零，请框选峰区")
        new = y[0]+(y[-1]-y[0])*a/a[-1]
        if np.allclose(new,base,rtol=1e-8,atol=1e-10):
            return y-new
        base = (base+new)/2
    raise ValueError("Shirley 未收敛，请缩小到单一峰区")


def transform(o,x,y,col,notes):
    op, k = o.op, o.strength
    arg = o.n if col is None else col
    unary = {
        "log10":np.log10,"ln":np.log,"log2":np.log2,"exp":np.exp,
        "pow10":lambda a:np.power(10.,a),"square":np.square,"cube":lambda a:a**3,
        "sqrt":np.sqrt,"abs":np.abs,"negative":np.negative,"inverse":np.reciprocal,
        "power":lambda a:np.power(a,o.n),"plus":lambda a:a+arg,"minus":lambda a:a-arg,
        "times":lambda a:a*arg,"divide":lambda a:a/arg,"zero":lambda a:a-a[np.isfinite(a)][0],
        "theta":lambda a:a/2,"twotheta":lambda a:a*2,
        "energy":lambda a:np.where(a>0,1239.841984332/a,np.nan),
        "invT":lambda a:np.where(a>0,1000/a,np.nan),
        "absorb":lambda a:np.where(a>0,-np.log10(a/100),np.nan),
        "trans":lambda a:100*np.power(10.,-a),
        "max":lambda a:a/np.nanmax(a),"peak":lambda a:a/np.nanmax(abs(a)),
        "minmax":lambda a:(a-np.nanmin(a))/(np.nanmax(a)-np.nanmin(a)),
        "pct":lambda a:100*a/np.nanmax(a),"l2":lambda a:a/np.linalg.norm(a[np.isfinite(a)]),
        "z":lambda a:(a-np.nanmean(a))/np.nanstd(a),
        "ref":lambda a:a/o.n,
    }
    if np.isfinite(y).sum() < 2:
        raise ValueError("当前列有效点不足")
    if op in unary:
        return unary[op](y)
    if op in ("d","q","fromd","fromq"):
        if not o.wave:
            raise ValueError("先确认 X 射线波长（Å）")
        if op in ("d","q"):
            sine = np.sin(np.deg2rad(y/2))
            return np.where((y>0)&(y<180),o.wave/(2*sine) if op=="d" else 4*np.pi*sine/o.wave,np.nan)
        v = o.wave/(2*y) if op=="fromd" else y*o.wave/(4*np.pi)
        return np.where((v>0)&(v<1),2*np.rad2deg(np.arcsin(v)),np.nan)
    if op=="current":
        if o.n<=0:
            raise ValueError("面积必须为正（cm²）")
        return y/o.n
    if op=="resistance":
        return x/y
    if op=="conductance":
        return y/x
    if op in ("direct","indirect"):
        return np.where((x>0)&(y>=0),(x*y)**(2 if op=="direct" else .5),np.nan)
    keep = np.isfinite(y)&np.isfinite(x)
    if op in ("regress","anomaly"):
        a,b = x[keep],y[keep]
        if len(a)<3 or not np.ptp(a):
            raise ValueError("需要至少三个有效点且 X 存在变化")
        if op=="regress":
            m,c = np.polyfit(a,b,1)
            ss = np.sum((b-b.mean())**2)
            if ss<=0:
                raise ValueError("常量列的 R² 无定义")
            r2 = 1-np.sum((b-m*a-c)**2)/ss
            notes.append(f"Y = {m:.8g} X {c:+.8g} · R² = {r2:.8g} · n = {len(a)}")
            return m*x+c
        r = b-ndimage.median_filter(b,size=5,mode="nearest")
        sigma = 1.4826*np.median(abs(r-np.median(r)))
        flag = abs(r) > max(6*sigma,np.ptp(b)*.02)
        notes.append(f"局部异常候选 {int(flag.sum())} 个（可能是真峰），未删除")
        out = np.full(len(x),np.nan)
        out[keep]=flag.astype(float)
        return out
    if not keep.all():
        raise ValueError("该操作要求选中列无缺失。可先截取完整区段，原始空值不会被自动填补")
    require_grid(x)
    if len(y)<3:
        raise ValueError("该操作至少需要三个连续点")
    if op in ("deriv","deriv2"):
        z = np.gradient(y,x,edge_order=2)
        return z if op=="deriv" else np.gradient(z,x,edge_order=2)
    if op=="integral":
        return cumulative_trapezoid(y,x,initial=0)
    if op=="area":
        return y/abs(trapezoid(y,x))
    if op=="linear":
        return y-y[0]-(x-x[0])*(y[-1]-y[0])/(x[-1]-x[0])
    if op=="poly":
        if len(x)<8:
            raise ValueError("二次背景至少需要 8 个点")
        used=np.ones(len(y),dtype=bool)
        for _ in range(8):
            b = np.polynomial.Polynomial.fit(x[used],y[used],2)(x)
            r=y-b
            used=r<=1.5*np.std(r[used])
            if used.sum()<4:
                break
        return y-b
    if op=="shirley":
        return shirley(x,y)
    if op=="align":
        return x-x[np.argmax(y)]+o.n
    if not np.allclose(np.diff(x),np.diff(x)[0],rtol=1e-3,atol=1e-12):
        raise ValueError("按采样点滤波或扣背景需要等距 X。请先选择「等距重采样」")
    w = min((5,9,17)[k],(len(y)-1)//2*2+1)
    if op=="asls":
        return asls(y,(1e4,1e6,1e8)[k],.01)
    if op=="snip":
        z = y.copy()
        for j in range(min((10,30,80)[k],(len(z)-1)//2),0,-1):
            z[j:-j]=np.minimum(z[j:-j],(z[:-2*j]+z[2*j:])/2)
        return y-z
    if op=="sg":
        if w<5:
            raise ValueError("SG 至少需要 5 点")
        return savgol_filter(y,w,2)
    if op=="median":
        return ndimage.median_filter(y,size=w,mode="nearest")
    if op=="mean":
        return ndimage.uniform_filter1d(y,size=w,mode="nearest")
    if op=="gauss":
        return ndimage.gaussian_filter1d(y,(.8,1.5,3)[k],mode="nearest")
    raise ValueError("不支持该操作")


@router.post("/compute")
def compute(o: Operation):
    a=np.asarray(o.data.rows,dtype=float).T
    if not all(0<=j<len(a) for j in [o.x,*o.ys]+([] if o.other is None else [o.other])) or o.x in o.ys:
        raise ValueError("请检查 X / Y 和运算列")
    x=a[o.x]
    src=a[o.ys]
    op=o.op
    notes=[]
    if op in ("sort","reverse","crop"):
        order=np.arange(len(x))
        if op=="sort":
            order=np.argsort(x,kind="stable")
        elif op=="reverse":
            order=order[::-1]
        else:
            if o.low is None or o.high is None or o.high<=o.low:
                raise ValueError("请选择有效的 X 范围")
            order=order[(x>=o.low)&(x<=o.high)]
            if len(order)<2:
                raise ValueError("所选区间没有足够数据")
        return dict(order=order.tolist(),notes=notes)
    if op in ("interp","cubic","weibull","arrhenius","alignall"):
        if not np.isfinite(src).all():
            raise ValueError("请先选择不含空值的列")
        if op=="weibull":
            if len(src)!=1 or np.any(src[0]<=0):
                raise ValueError("请选择一列完整正寿命数据，不适用于删失样本")
            p=(np.arange(1,len(x)+1)-.3)/(len(x)+.4)
            return dict(grid=numeric(np.log(np.sort(src[0]))),values=[numeric(np.log(-np.log1p(-p)))],notes=["完整失效样本 · Benard 中位秩，非删失估计"])
        if op=="arrhenius":
            if not np.all(x>0) or not np.all(src>0):
                raise ValueError("须使用正绝对温度 K 和正速率")
            return dict(grid=numeric(1000/x),values=[numeric(np.log(y)) for y in src],notes=["X 输入 K，Y 输入速率"])
        require_grid(x)
        if np.any(np.diff(x)<0):
            x=x[::-1]
            src=src[:,::-1]
        if op=="alignall":
            offsets=x[np.argmax(src,axis=1)]-x[np.argmax(src[0])]
            grid=x[(x>=x[0]-offsets.min())&(x<=x[-1]-offsets.max())]
            if len(grid)<2:
                raise ValueError("对齐后无公共区间")
            z=[np.interp(grid+shift,x,y) for y,shift in zip(src,offsets)]
            notes.append("主峰对齐首条，仅显示交集 · X 位移 "+str((-offsets).tolist()))
        else:
            if o.count*len(src)>3_000_000:
                raise ValueError("点数过多，请分批")
            grid=np.linspace(x[0],x[-1],o.count)
            z=[CubicSpline(x,y,extrapolate=False)(grid) if op=="cubic" else np.interp(grid,x,y) for y in src]
            notes.append("新工作表按 X 升序重采样，只保留当前可见曲线，原表可恢复")
        return dict(grid=numeric(grid),values=[numeric(y) for y in z],notes=notes)
    with np.errstate(all="ignore"):
        if op=="repeat":
            if len(src)<2 or not np.isfinite(src).all():
                raise ValueError("重复测量需要至少两条无空值的曲线")
            result=[src.mean(axis=0),src.std(axis=0,ddof=1)]
            notes.append(f"平均值 ± 样本标准差 · n = {len(src)}")
        elif op=="align":
            result=[transform(o,x,src[0],None,notes)]
        else:
            result=[transform(o,x,y,a[o.other] if o.other is not None else None,notes)
                    for y in ([x] if o.axis=="x" else src)]
    masked=[int((~np.isfinite(r)).sum()) for r in result]
    if any(len(x)-n<2 for n in masked):
        raise ValueError("有效点不足，检查非正值、常量列、除数或运算范围。未改变数据")
    if sum(masked):
        notes.append(f"结果含 {sum(masked)} 处空值或超出定义域的值，原列保留")
    return dict(values=[numeric(r) for r in result],masked=sum(masked),notes=notes)


class Reflection(Model):
    angle: float = Field(gt=0,lt=180)
    width: float = Field(gt=0,lt=180)
    wave: float = Field(gt=0,lt=100)
    instrument: float = Field(ge=0,lt=180)
    factor: float = Field(.9,gt=0,le=5)
    hkl: tuple[int,int,int] | None = None


@router.post("/reflection")
def reflection(o: Reflection):
    if o.instrument>=o.width:
        raise ValueError("实测半高宽必须大于仪器展宽")
    d=bragg(o.angle,o.wave)
    beta=sqrt(o.width**2-o.instrument**2)
    result={"d (Å)":d,"Q (Å⁻¹)":2*np.pi/d,"校正 FWHM (°)":beta,
            "Scherrer (nm)":o.factor*o.wave/(10*radians(beta)*cos(radians(o.angle/2)))}
    if o.hkl is not None:
        if not any(o.hkl) or max(map(abs,o.hkl))>999:
            raise ValueError("请确认非零晶面指数")
        result["立方 a (Å)"]=d*sqrt(sum(v*v for v in o.hkl))
    return result

class Export(Model):
    data: Data
    raw: list[Data] = Field(max_length=64)
    history: list[list[str | float | None]] = Field(max_length=5000)
    peaks: list[list[str | float | None]] = Field(max_length=200000)
    fit: list[list[float | None]] = Field(max_length=200000)


@router.post("/excel")
def excel(o: Export):
    book=Workbook(write_only=True)
    def table(name,rows):
        sh=book.create_sheet(name)
        sh.freeze_panes="B2"
        for row in rows:
            # Force all user-controlled text into literal cells.
            from openpyxl.cell import WriteOnlyCell
            cells=[]
            for v in row:
                if isinstance(v,str):
                    v=WriteOnlyCell(sh,value=re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]"," ",v))
                    v.data_type="s"
                cells.append(v)
            sh.append(cells)
    def sheet(name,t):
        table(name,[t.columns,*t.rows])
    sheet("工作数据",o.data)
    table("处理与来源",o.history)
    if o.peaks:
        table("峰表",o.peaks)
    if o.fit:
        table("拟合残差",[["X","Y","拟合","Y - 拟合"],*o.fit])
    for j,t in enumerate(o.raw):
        sheet("原始 "+str(j+1),t)
    buf=io.BytesIO()
    book.save(buf)
    return Response(buf.getvalue(),media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
