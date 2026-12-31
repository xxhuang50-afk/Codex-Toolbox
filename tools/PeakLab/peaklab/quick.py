"""Stateless import/export helpers for the drag-and-drop editor."""
import io, time, threading, secrets
from pathlib import Path
from fastapi import APIRouter, Body, Query
from fastapi.responses import Response
from PIL import Image, ImageOps
import numpy as np
from scipy.signal import savgol_filter,find_peaks
from .models import Job
router=APIRouter(prefix="/api/quick")
last_seen=time.monotonic()
incoming={}
pdf_lock=threading.Lock()

@router.get("/ping")
def ping():
    global last_seen
    last_seen=time.monotonic()
    return {"studio":"Toolbox-21.1"}

@router.post("/incoming")
def take(key:str=Body(embed=True,max_length=80)):
    # A browser can only consume the one-use transfer prepared by the desktop shell.
    paths=incoming.pop(key,None)
    if not paths:raise ValueError("请重新拖入文件")
    import base64
    if sum(p.stat().st_size for p in paths)>96*1024**2:raise ValueError("请分批拖入，每次不超过 96 MB")
    return [dict(name=p.name,raw=base64.b64encode(p.read_bytes()).decode()) for p in paths]

def checked_image(raw):
    try:
        im=Image.open(io.BytesIO(raw))
        if im.width*im.height>64000000: raise ValueError("单图超过 6400 万像素，请先裁切")
        return ImageOps.exif_transpose(im).convert("RGBA")
    except (OSError,Image.DecompressionBombError) as e: raise ValueError("无法读取图片，请换用 PNG、TIFF 或 JPG") from e

@router.post("/raster")
def raster(pdf:bool=False,raw:bytes=Body(media_type="application/octet-stream")):
    if pdf:
        import pypdfium2 as pdfium
        with pdf_lock:
            try:
                with pdfium.PdfDocument(raw) as doc:
                    p=doc[0]
                    w,h=p.get_size()
                    scale=min(600/72,6000/max(w,h))
                    im=p.render(scale=scale).to_pil().copy()
            except Exception as e:raise ValueError("PDF 无法预览，请检查加密状态或导出 PNG") from e
    else: im=checked_image(raw)
    stream=io.BytesIO()
    im.save(stream,format="PNG")
    return Response(stream.getvalue(),media_type="image/png")

@router.post("/export")
def finish(fmt:str,dpi:int=Query(ge=36,le=2400),title:str=Query("",max_length=250),
           raw:bytes=Body(media_type="application/octet-stream")):
    im=checked_image(raw)
    stream=io.BytesIO()
    if fmt=="docx":
        from docx import Document
        from docx.shared import Mm
        book=Document()
        img=book.add_picture(io.BytesIO(raw),width=Mm(min(155,225*im.width/im.height,25.4*im.width/dpi)))
        img._inline.docPr.set("descr",title or "请填写图像说明")
        book.paragraphs[-1].alignment=1
        book.add_paragraph("图 1　"+(title or "双击此处修改图注"),style="Caption")
        book.save(stream)
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        if fmt not in {"png","tiff","jpeg","pdf"}:raise ValueError("未知格式")
        opts={}
        if fmt in ("jpeg","pdf"):
            bg=Image.new("RGB",im.size,"white")
            bg.paste(im,mask=im.getchannel("A"))
            im=bg
            opts.update(quality=98,subsampling=0)
        if fmt=="tiff": opts["compression"]="tiff_lzw"
        im.save(stream,format=fmt.upper(),dpi=(dpi,dpi),**opts)
        mime="application/pdf" if fmt=="pdf" else "image/"+fmt
    return Response(stream.getvalue(),media_type=mime)

@router.post("/process")
def transform(job:Job,method:str):
    s,d=job.settings,job.data
    if max(s.x,s.y)>=len(d.columns):raise ValueError("请选择有效列")
    data=np.asarray(d.rows,dtype=float)
    x,y=data[:,s.x],data[:,s.y]
    if not np.isfinite(x+y).all():raise ValueError("请在数据表补全选中两列中的缺失值")
    settings={}
    if method=="normalize":
        if np.ptp(y)==0:raise ValueError("常数列无法归一化")
        out=(y-y.min())/np.ptp(y)
        settings={"min":float(y.min()),"max":float(y.max())}
    elif method=="background":
        if x[0]==x[-1]:raise ValueError("首尾横坐标相同，无法连线")
        out=y-(y[0]+(x-x[0])*(y[-1]-y[0])/(x[-1]-x[0]))
        settings={"method":"两端点线性基线","ends":[float(y[0]),float(y[-1])]}
    elif method=="smooth":
        n=min(9,2*((len(y)-1)//2)+1)
        if n<5:raise ValueError("平滑需要至少五行")
        if not np.allclose(np.diff(x),x[1]-x[0],rtol=1e-4,atol=1e-12) or x[0]==x[1]:raise ValueError("平滑仅适用于等间距数据")
        out=savgol_filter(y,n,2)
        settings={"method":"Savitzky–Golay","window":n,"order":2}
    elif method=="peaks":
        i,_=find_peaks(y,prominence=s.prominence*np.ptp(y)/100,distance=s.distance)
        return dict(rows=i.tolist(),settings=s.model_dump())
    else:raise ValueError("未知处理方式")
    if not np.isfinite(out).all():raise ValueError("计算超出数值范围")
    return dict(out=out.tolist(),settings=settings)

@router.post("/notes")
def note_export(text:str=Body(embed=True,max_length=1500000)):
    from docx import Document
    doc=Document()
    for line in text.splitlines():doc.add_paragraph(line)
    out=io.BytesIO()
    doc.save(out)
    return Response(out.getvalue(),media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")

@router.post("/batch")
def renamed(files:list[dict]=Body(embed=True,max_length=150),convert:bool=False):
    import base64,zipfile,re
    stream=io.BytesIO()
    seen=set()
    with zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:
            name=str(f.get("name",""))
            if not re.fullmatch(r"[\w \-().·]{1,160}",name) or name.startswith(".") or name.endswith((" ",".")) or name.casefold() in seen:raise ValueError("请使用简短、不重复且不含特殊符号的文件名")
            seen.add(name.casefold())
            data=base64.b64decode(f["data"],validate=True)
            if convert:
                buf=io.BytesIO()
                checked_image(data).save(buf,format="PNG")
                data=buf.getvalue()
            z.writestr(name,data)
    return Response(stream.getvalue(),media_type="application/zip")
