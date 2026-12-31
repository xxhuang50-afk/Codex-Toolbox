"""Stateless figure assembly and thesis export. Always recalculate from local inputs."""
import base64
import csv
from io import StringIO
import html
from io import BytesIO
import json
import re
from typing import Literal
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from docx.shared import Mm, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing_extensions import Annotated

from .navigation import TAG, label as ref_label, mark, link, rich
from .lineage import index, figure_spec
from .knowledge import Documents, check_size
from .references import parse_lines
from .records import Input, compute, digest
from .studio import Plate, Design, render_plate

Key=Annotated[str,Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,39}$")]


class Form(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True,allow_inf_nan=False)


class Item(Form):
    key: Key
    source: Input
    label: str = Field("",max_length=100)


class Figure(Form):
    key: Key
    keys: list[Key] = Field(min_length=1,max_length=6)
    caption: str = Field(min_length=1,max_length=1000)
    width: Literal[89,160,183] = 183
    dpi: Literal[300,600] = 600
    palette: Literal["Nature","Okabe–Ito","Graphite"] = "Okabe–Ito"
    height: float | None = Field(None,ge=55,le=240)
    columns: Literal[0,1,2,3] = 0
    titles: list[Annotated[str,Field(max_length=70)]] = Field(default_factory=list,max_length=6)
    shared: Literal["none","x","y","xy"] = "none"
    editable: bool = False
    residuals: bool = False
    alt: str = Field("",max_length=1200,pattern=r"^[^\x00-\x08\x0b\x0c\x0e-\x1f]*$")


class Chapter(Form):
    key: Key | None = None
    title: str = Field(min_length=1,max_length=200)
    text: str = Field("",max_length=200000)


class Book(Form):
    version: Literal[1]
    abstract: str = Field("",max_length=12000)
    keywords: str = Field("",max_length=600)
    contents: bool = False
    title: str = Field(min_length=1,max_length=250)
    author: str = Field("",max_length=200)
    chapters: list[Chapter] = Field(min_length=1,max_length=100)
    library: Documents = Field(default_factory=list)
    _library_limits=field_validator("library")(check_size)
    bibliography: str = Field("",max_length=320000)
    items: list[Item] = Field(default_factory=list,max_length=48)
    figures: list[Figure] = Field(default_factory=list,max_length=48)


def prepare(entries):
    records={}
    for item in entries:
        if item.key in records:
            raise ValueError("重复数据编号 "+item.key)
        r,ps,layout=compute(item.source)
        if item.source.kind!="Studio":
            ps[0].title=item.label
        records[item.key]=(r,ps,layout)
    return records


def assemble(f, records):
    panels=[]
    design=cols=None
    arrangement="grid"
    kinds=set()
    if f.titles and len(f.titles)!=len(f.keys):
        raise ValueError("请为每个面板设置一行标题或全部留空")
    for key in f.keys:
        if key not in records:
            raise ValueError("图 "+f.key+" 缺少数据 "+key)
        record,ps,(custom,n)=records[key]
        kinds.add(record["datatype"])
        if custom:
            if len(f.keys)!=1:
                raise ValueError("整版快照请单独成图")
            if f.titles or f.shared!="none" or f.height or f.columns:
                raise ValueError("工作台快照使用原布局，请先在可视化工作台编辑")
            design=custom.model_copy(update={"dpi":f.dpi})
            cols=n
        if f.titles:
            if len(ps)!=1:
                raise ValueError("单个面板数据须对应一幅图")
            ps=[ps[0].model_copy(update={"title":f.titles[len(panels)]})]
        panels.extend(ps)
    if f.residuals:
        if len(panels)!=1 or kinds!={"XRD"} or f.shared not in ("none","x") or f.columns not in (0,1):
            raise ValueError("残差图限一组 XRD，单列且只可共用横轴")
        parent=panels[0]
        panels.append(parent.model_copy(update=dict(ys=[3],xrd_view="residual",title="Signal − Fit",
                        ylabel=parent.ylabel.replace("Signal","Residual",1))))
        f=f.model_copy(update=dict(columns=1,shared="x"))
    if not design:
        count=len(panels)
        if f.width==89 and count>2:
            raise ValueError("89 mm 单栏至多两幅")
        if f.shared!="none" and (len(kinds)!=1 or not kinds<={"XRD","NMR","XPS","Raman","FMR","FMR-D"}):
            raise ValueError("共用轴只支持同类光谱或衍射数据")
        cols=f.columns or (1 if f.width==89 or count==1 else 3 if count==6 else 2)
        if count in (3,5):
            arrangement="row" if cols==3 else "lead"
        rows=(count+cols-1)//cols
        height=f.height or ((75 if f.width==89 else 98 if count==1 else 76)*rows if rows<=2 else 165)
        if height/rows<40:
            raise ValueError("给定高度下每行需至少 40 mm，请增加列数或版高")
        design=Design(width=f.width,height=height,dpi=f.dpi,palette=f.palette,
                      size=8,ticksize=7,linewidth=1.15,alternate=False)
    return Plate(panels=panels,columns=cols,design=design,arrangement=arrangement,
                 shared=f.shared,editable=f.editable)


def render(plate,fmt,description="",*,vector=False):
    data=render_plate(plate.model_copy(update={"fmt":fmt}),vector=vector)
    if fmt=="svg" and description:
        desc=("<desc id=\"plate-description\">"+html.escape(description)+"</desc>").encode()
        def attach(match):
            return match[0][:-1]+b' role="img" aria-labelledby="plate-description">'+desc
        data=re.sub(rb"<svg\b[^>]*>",attach,data,count=1)
    return data


def manifest(files):
    return {name:digest(content) for name,content in files.items()}


def encoded(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2).encode()


def record_files(records, trace):
    table = {item["key"]: dict(records[item["key"]][0], settings_sha256=item["settings_sha256"])
             for item in trace["items"]}
    return {"trace.json": encoded(trace), "records.json": encoded(table)}


def pack(files):
    out=BytesIO()
    with ZipFile(out,"w",compression=ZIP_DEFLATED) as z:
        for name,data in files.items():
            z.writestr(name,data)
        z.writestr("SHA256.json",encoded(manifest(files)))
    return out.getvalue()


def asset(f,items,fmt,*,vector=False):
    records=prepare(items)
    plate=assemble(f,records)
    if fmt=="csv":
        if not f.residuals:
            raise ValueError("请先启用 XRD 残差图")
        buffer=StringIO(newline="")
        writer=csv.writer(buffer)
        unit=records[f.keys[0]][0]["results"]["residual"]["unit"]
        writer.writerow(["two_theta_deg",f"signal ({unit})",f"fit ({unit})",f"signal_minus_fit ({unit})","window"])
        writer.writerows(plate.panels[0].data.rows)
        return buffer.getvalue().encode("utf-8-sig")
    if fmt=="preview":
        proof=render(plate,fmt,vector=vector)
        design=plate.design
        warnings=[]
        if design.width in (89,183) and design.height>170:
            warnings.append("版高超过 Nature 印刷图 170 mm 参考上限，请调整并核对目标期刊")
        if f.editable:
            warnings.append("SVG 文字可编辑，换机需配齐字体。原始位图不会变为矢量")
        return dict(proof=proof['src'],records={k:r[0] for k,r in records.items()},
                    layout=dict(width=design.width,height=design.height,dpi=design.dpi,
                                columns=plate.columns,arrangement=plate.arrangement,shared=plate.shared,
                                rects=proof['rects'],limits=proof['limits'],warnings=warnings))
    if fmt=="zip":
        files={"figure."+ext:render(plate,ext,f.alt) for ext in ("svg","pdf","png")}
        files.update(record_files(records, index(items, [f])))
        files["layout.json"]=encoded(dict(figure=figure_spec(f),design=plate.design.model_dump(),columns=plate.columns,
                                          arrangement=plate.arrangement,shared=plate.shared))
        return pack(files)
    return render(plate,fmt,f.alt)



def review(book):
    refs,_,errors,warnings=parse_lines(book.bibliography)
    indices={"@":{},"fig:":{},"tab:":{},"sec:":{}}
    for i,c in enumerate(book.chapters,1):
        if c.key:
            if c.key in indices["sec:"]:
                errors.append("重复章节编号 "+c.key)
            indices["sec:"][c.key]=i
    used=set()
    tables=set()
    for prefix,rows in (("tab:",book.items),("fig:",book.figures)):
        for n,row in enumerate(rows,1):
            if row.key in indices[prefix]:
                errors.append("重复编号 "+prefix+row.key)
            indices[prefix][row.key]=n
    for f in book.figures:
        for k in f.keys:
            if k not in indices['tab:']:
                errors.append("图 "+f.key+" 缺少数据 "+k)
            tables.add(k)

    def replace(match):
        prefix,key=match.groups()
        if prefix=="@" and key in refs:
            indices[prefix].setdefault(key,len(indices[prefix])+1)
        if key not in indices[prefix]:
            errors.append("未定义 "+match.group())
            return match.group()
        used.add((prefix,key))
        return ref_label(prefix,indices[prefix][key])

    def expand(text):
        value=TAG.sub(replace,text)
        if re.search(r'\[(?:@|fig:|tab:|sec:)[^\]\n]*(?:\n|$)',value):
            errors.append("引文或图表标记缺少右方括号")
        return value

    chapters=[]
    abstract=expand(book.abstract)
    titles=set()
    for n,c in enumerate(book.chapters,1):
        if c.title in titles:
            warnings.append("章节同名 "+c.title)
        titles.add(c.title)
        if not c.text:
            warnings.append(f"第 {n} 章没有正文")
        chapters.append([f"第 {n} 章  "+c.title,expand(c.text)])
    captions=[expand(f.caption) for f in book.figures]
    for key in refs:
        if ("@",key) not in used:
            warnings.append("未引用文献 "+key)
    for f in book.figures:
        if not f.alt:
            warnings.append("图 "+f.key+" 未写替代文字，导出将沿用图注")
        if ("fig:",f.key) not in used:
            warnings.append("未引用图 "+f.key)
    for key in indices['tab:']:
        if ("tab:",key) not in used and key not in tables:
            warnings.append("未关联数据 "+key)
    return dict(errors=list(dict.fromkeys(errors)),warnings=warnings,chapters=chapters,captions=captions,numbers=indices,abstract=abstract,
                references=[f"[{n}] "+refs[k] for k,n in indices['@'].items()])


def cells(obj,prefix=""):
    if isinstance(obj,dict):
        for key,value in obj.items():
            yield from cells(value,(prefix+"." if prefix else "")+key)
    elif isinstance(obj,list):
        if len(obj)<=6 and all(isinstance(x,(int,float)) for x in obj):
            yield prefix,", ".join(f"{x:.7g}" for x in obj)
        else:
            for n,v in enumerate(obj,1):
                yield from cells(v,f"{prefix}[{n}]")
    elif obj is not None:
        yield prefix,f"{obj:.8g}" if isinstance(obj,float) else str(obj)


def display_parameter(record,key):
    """Use human-readable labels in reports. Retain structured keys in records.json."""
    if record["datatype"]!="XRD":
        return key
    unit=record["fit_parameters"]["y_unit"]
    peak=re.fullmatch(r"peaks\[([0-9]+)\]\.(\w+)",key)
    if peak:
        names={"center":"中心 2θ (°)", "fwhm":"半高全宽 (°)", "height":f"峰高 ({unit})",
               "eta":"洛伦兹线型比例", "area":f"积分面积 ({unit}·°)", "apex":f"中心处总拟合值 ({unit})",
               "r2":"所在窗口 R²", "d":"面间距 (Å)", "a":"立方晶格常数 (Å)"}
        return "峰 "+peak[1]+" · "+names.get(peak[2],peak[2])
    window=re.fullmatch(r"residual\.windows\[([0-9]+)\]\.(\w+)",key)
    if window:
        fields={"first_deg":"起点 (°)","last_deg":"终点 (°)","n":"拟合点数"}
        return "窗口 "+window[1]+" · "+fields.get(window[2],window[2])
    return {"residual.definition":"残差定义","residual.unit":"残差单位","residual.n":"参与拟合的点数",
            "residual.total":"采样点数（合并重复角度后）","residual.rmse":f"均方根误差 ({unit})",
            "residual.max_abs":f"最大绝对残差 ({unit})"}.get(key,key)


def publish(book,fmt):
    check=review(book)
    if fmt=="check":
        return check
    if check['errors']:
        raise ValueError("请先修复引用。"+" / ".join(check["errors"][:5]))
    records=prepare(book.items)
    doc=Document()
    doc.sections[0].left_margin=doc.sections[0].right_margin=Mm(25.4)
    doc.core_properties.title=book.title
    doc.core_properties.author=book.author
    escape=html.escape
    body=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>'+escape(book.title)+
          '</title><style>body{margin:4em auto;max-width:48rem;padding:0 1rem;color:#172937;font:16px/1.8 system-ui;overflow-wrap:anywhere}img{display:block;max-width:100%;margin:auto}figure{margin:2rem 0;break-inside:avoid}figcaption{text-align:center}table{border-collapse:collapse;width:100%}td,th{padding:.35em .6em;text-align:left;border-bottom:1px solid #ccd6df}h2{break-after:avoid}p{white-space:pre-wrap}</style><body>']
    files={}
    def paragraph(text,level=None):
        if level is None:
            doc.add_paragraph(text)
            body.append("<p>"+escape(text)+"</p>")
        else:
            doc.add_heading(text,level)
            body.append(f"<h{level+1}>"+escape(text)+f"</h{level+1}>")
    bookmark_id=0
    def anchor(name):
        nonlocal bookmark_id
        bookmark_id+=1
        mark(doc.paragraphs[-1],name,bookmark_id)
        body.append(f'<a id="{name}"></a>')
    def rich_lines(value,expanded):
        for line,plain in zip(value.splitlines(),expanded.splitlines(),strict=True):
            p=doc.add_paragraph()
            summary=' title="'+escape(plain)+'"' if plain!=line else ""
            body.append("<p"+summary+">"+rich(p,line,check["numbers"])+"</p>")
    paragraph(book.title,0)
    if book.author:
        paragraph(book.author)
    if book.abstract:
        paragraph("摘要",1)
        rich_lines(book.abstract,check["abstract"])
    if book.keywords:
        paragraph("关键词　"+book.keywords)
    if book.contents:
        paragraph("目录",1)
        for i,(title,_) in enumerate(check["chapters"],1):
            body.append("<p>"+link(doc.add_paragraph(),f"Chapter{i}",title)+"</p>")
    for i,(title,expanded) in enumerate(check['chapters'],1):
        paragraph(title,1)
        anchor(f"Chapter{i}")
        rich_lines(book.chapters[i-1].text,expanded)
    if book.figures:
        paragraph("图件",1)
    for i,f in enumerate(book.figures,1):
        plate=assemble(f,records)
        png=render(plate,"png")
        prefix=f"图 {i}　"
        title=prefix+check['captions'][i-1]
        description=f.alt or title
        if fmt=="zip":
            files[f"figures/{f.key}.png"]=png
            files[f"figures/{f.key}.svg"]=render(plate,"svg",description)
        width=min(148,plate.design.width,168*plate.design.width/plate.design.height)
        shape=doc.add_picture(BytesIO(png),width=Mm(width))
        shape._inline.docPr.set("descr",description)
        picture=doc.paragraphs[-1]
        picture.alignment=WD_ALIGN_PARAGRAPH.CENTER
        picture.paragraph_format.keep_with_next=True
        anchor(f"Fig{i}")
        caption=doc.add_paragraph(prefix,style="Caption")
        caption.paragraph_format.keep_together=True
        linked=prefix+rich(caption,f.caption,check["numbers"])
        body.append('<figure><img alt="'+escape(description)+'" src="data:image/png;base64,'+
                    base64.b64encode(png).decode()+'"><figcaption>'+linked+'</figcaption></figure>')
        paragraph("关联数据  "+"、".join(f.keys))
    if records:
        paragraph("数据表与分析依据",1)
    for i,(key,(r,_,_)) in enumerate(records.items(),1):
        paragraph(f"表 {i}　{key} · {r['sample_id']} · {r['datatype']}  ({r['units']})",2)
        anchor(f"Table{i}")
        metadata_start=len(doc.paragraphs)
        paragraph(r['source']+"  SHA-256  "+r['sha256'])
        paragraph(r['experiment']+" · "+r['algorithm']+"\n"+r["software"]+" · "+r["processed_utc"])
        for side,meta in r.get("sources",{}).items():
            if meta.get("kind")=="XRD":
                paragraph(("薄膜" if side=="film" else "衬底")+" XRD  "+meta["name"]+"  SHA-256  "+meta["sha256"])
                paragraph(meta["sample_id"]+" · "+meta["experiment"]+
                          f" · λ = {meta['parameters']['wavelength']:.7g} Å · a = {meta['a_A']:.7g} Å · "+
                          " / ".join(str(m["hkl"]) for m in meta["peaks"]))
                continue
            paragraph(("薄膜" if side=="film" else "衬底")+" CIF  "+meta["name"]+"  SHA-256  "+meta["sha256"]+
                      "  "+meta["declared"]+"  "+str(meta["sites"])+" → "+str(meta["atoms"])+"  "+meta["parser"])
        if r["datatype"]=="XRD":
            fp=r["fit_parameters"]
            paragraph(f"λ = {fp['wavelength']:g} Å · 突出度 {fp['prominence']:g}% · 最小间距 {fp['distance']} 点"
                      f" · 窗口倍数 {fp['window']:g} · 平滑窗口 {fp['smoothing']} 点")
        paragraph(r["constraints"])
        for note in r['notes']:
            paragraph(note)
        for meta_line in doc.paragraphs[metadata_start:]:
            meta_line.paragraph_format.space_after=Pt(4)
            meta_line.paragraph_format.line_spacing=1.1
            for run in meta_line.runs:
                run.font.size=Pt(10)
        table=doc.add_table(rows=0,cols=2)
        table.style="Table Grid"
        body.append("<table>")
        for label,value in [("参数 / 区间","数值或说明"),*cells(r['results']),*cells(r['uncertainty'],"不确定性")]:
            label=display_parameter(r,label)
            row=table.add_row()
            props=row._tr.get_or_add_trPr()
            props.append(OxmlElement("w:cantSplit"))
            header=label=="参数 / 区间"
            if header:
                props.append(OxmlElement("w:tblHeader"))
            for cell,text in zip(row.cells,(label,value)):
                p=cell.paragraphs[0]
                p.paragraph_format.line_spacing=1.0
                p.paragraph_format.space_before=Pt(1)
                p.paragraph_format.space_after=Pt(0)
                run=p.add_run(text)
                run.font.size=Pt(10)
                run.bold=header
                if header:
                    shade=OxmlElement("w:shd")
                    shade.set(qn("w:fill"),"E6EFF7")
                    cell._tc.get_or_add_tcPr().append(shade)
            tag="th" if header else "td"
            body.append("<tr>"+"".join(f"<{tag}>{escape(t)}</{tag}>" for t in (label,value))+"</tr>")
        body.append("</table>")
    if check["references"]:
        paragraph("参考文献",1)
        for i,ref in enumerate(check["references"],1):
            paragraph(ref)
            anchor(f"Ref{i}")
    page=("\n".join(body)+"</body></html>").encode()
    if fmt=="html":
        return page
    buf=BytesIO()
    doc.save(buf)
    if fmt=="docx":
        return buf.getvalue()
    files.update({"report.html":page,"thesis.docx":buf.getvalue(),"review.json":encoded(check),
                  **record_files(records, index(book.items, book.figures, book))})
    return pack(files)
