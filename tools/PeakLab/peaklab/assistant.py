"""Local command planner. Only validated visual actions and typed steps can be applied."""
import json
import os
import re
from urllib import request

from pydantic import Field, model_validator

from .flow import Step
from .models import Model
from .studio import KINDS, PALETTES

MODEL=os.environ.get("PEAKLAB_OLLAMA_MODEL","").strip()


class Instruction(Model):
    text:str=Field(min_length=1,max_length=500)
    use_model:bool=False


class Plan(Model):
    steps:list[Step]=Field(default_factory=list,max_length=12)
    kind:str|None=None
    palette:str|None=None
    frame:bool|None=None
    ticks:str|None=None
    grid:bool|None=None
    layout:int|None=None
    size:float|None=Field(None,ge=6,le=20)
    linewidth:float|None=Field(None,ge=.3,le=5)
    note:str|None=None
    place:str|None=None
    x:int|None=Field(None,ge=0,le=63)
    y:int|None=Field(None,ge=0,le=63)
    message:str=""

    @model_validator(mode="after")
    def validate_actions(self):
        for val,allowed in [(self.kind,KINDS),(self.palette,PALETTES),
                            (self.ticks,["in","out","inout"]),(self.layout,[1,2,4,6]),
                            (self.place,["左上","右上","左下","右下","中间"])]:
            if val is not None and val not in allowed:
                raise ValueError("指令参数无法识别，请换一种说法")
        return self


PATTERNS={
 "sg":r"savitzky|s[- ]?g\b|平滑|去噪|降噪|去噪音|滤噪|denoise|smooth",
 "gauss":r"高斯(?:滤波|去噪|平滑)?|gaussian","median":r"中值|中位数滤波|median",
 "mean":r"滑动平均|移动平均|moving average","fft":r"fft|傅里叶|低通",
 "asls":r"asls|基线|扣背景|去背景|baseline","linear":r"线性基线|端点基线",
 "minmax":r"归一化|min.?max|normali[sz]e","zscore":r"标准化|z.?score",
 "log":r"对数变换|取对数|取log|log10变换","sqrt":r"平方根|开方","abs":r"绝对值",
 "integral":r"积分|integral","derivative":r"求导|导数|微分|derivative",
 "drop":r"删.*缺失|去除空值|去空值|去除缺失|dropna","interpolate":r"填补|补齐|填充|插值",
 "iqr":r"异常值|离群点|iqr","sort":r"排序|升序|sort","resample":r"重采样|resample","center":"去均值|中心化"
}
PLOTS={"fit":"峰拟合|拟合峰|寻峰","scatter":"散点|scatter","bar":"柱状|条形|bar chart","area":"面积图",
       "line":"折线|曲线图|line plot","hist":"直方图|histogram","box":"箱线|盒须|box plot",
       "violin":"小提琴","linear":"线性回归|线性拟合|最小二乘","pca":"pca|主成分","cluster":"聚类|k.means",
       "corr":"相关矩阵|热图|热力图|相关性|pearson","predict":"回归预测|随机森林回归","classify":"分类评估|随机森林分类"}


def _ollama(text):
    if not MODEL:
        raise ValueError("尚未启用本机模型，可直接使用离线指令")
    schema=Plan.model_json_schema()
    prompt=("你是数据分析操作翻译器。只生成用户明确要求的操作，严格按 JSON Schema 返回。"
            "未指定的字段用 null 或对应默认值，steps 按处理顺序，列下标从0起，公式仅限x,y,c1...和数学函数。"
            f"图类型{KINDS}，配色{list(PALETTES)}，layout 是1、2、4、6，ticks 是 in、out、inout。"
            "禁止生成代码或声称实际测量结果。")
    payload=json.dumps(dict(model=MODEL,system=prompt,prompt=text,stream=False,
                            format=schema,options={"temperature":0})).encode()
    try:
        req=request.Request("http://127.0.0.1:11434/api/generate",data=payload,
                            headers={"Content-Type":"application/json"})
        opener=request.build_opener(request.ProxyHandler({}))
        with opener.open(req,timeout=45) as response:
            return Plan.model_validate_json(json.load(response)["response"])
    except (OSError,ValueError,KeyError) as exc:
        raise ValueError("本机模型无响应或未返回有效计划，请切换成离线指令") from exc


def plan_command(q:Instruction):
    if q.use_model:
        return _ollama(q.text)
    text=q.text.strip()
    plan=Plan()
    note=re.search(r'(?:标注|添加文字|写上|文字框|文本框|加文字|添加文本)\s*[“"「\'](.+?)[”"」\']',text)
    if note:
        plan.note=note[1]
        text=text.replace(note[0],"")
        place=re.search("左上|右上|左下|右下|中间",text)
        plan.place=place[0] if place else "中间"
    text=text.lower()
    for pat,field in [(r"字号\s*(\d+\.?\d*)","size"),(r"线宽\s*(\d+\.?\d*)","linewidth")]:
        m=re.search(pat,text)
        if m:
            setattr(plan,field,float(m[1]))
    if re.search("内外|双向",text):
        plan.ticks="inout"
    elif re.search("向外|朝外|外刻度|往外",text):
        plan.ticks="out"
    elif re.search("向内|朝内|内刻度|往内",text):
        plan.ticks="in"
    if re.search("封框|边框|开框|四边",text):
        plan.frame=not bool(re.search("不封框|去掉边框|去边框|开框|无边框|不要边框|不加边框",text))
    if "网格" in text:
        plan.grid=not bool(re.search("不要网格|关闭网格|去掉网格|无网格",text))
    for name in sorted(PALETTES,key=len,reverse=True):
        if name.lower().replace(" · "," ") in text.replace(" · "," "):
            plan.palette=name
            break
    m=re.search(r"([1246一二两四六单])\s*(?:个|幅|张)?\s*(?:子图|图|联图|拼图)",text)
    if m:
        plan.layout=int(m[1].translate(str.maketrans("一二两四六单","122461")))
    for m in re.finditer(r"第?\s*(\d+)\s*列\s*(?:作|作为|当|为|当作)?\s*([xy])",text):
        setattr(plan,m[2],int(m[1])-1)
    for clause in re.split(r"[,，；;。\n]|然后|接着|再把|之后|再(?=求|做|用|画|去|归|标|扣|平|取|积)",text):
        expr=re.search(r"(?:y\s*=|函数[：:]|公式[：:])\s*(.+)",clause)
        if expr:
            plan.steps.append(Step(op="formula",expr=expr[1]))
            continue
        for kind,pattern in PLOTS.items():
            if re.search(pattern,clause):
                plan.kind=kind
        found={k:m.start() for k,pat in PATTERNS.items() if (m:=re.search(pat,clause))}
        if any(k in found for k in ("median","gauss","fft","mean")):
            found.pop("sg",None)
        if "linear" in found:
            found.pop("asls",None)
        if "高斯峰" in clause or "高斯拟合" in clause:
            found.pop("gauss",None)
        if "resample" in found:
            found.pop("interpolate",None)
        bounds=re.search(r"(-?\d+\.?\d*)\s*(?:到|至|~|～|–|-)\s*(-?\d+\.?\d*)",clause)
        if bounds and re.search("区间|范围|保留|截取|裁剪|筛选",clause):
            found["range"]=bounds.start()
        for op in sorted(found,key=found.get):
            args=dict(op=op)
            w=re.search(r"(?:窗口|窗长|window)\s*(\d+)|(\d+)\s*点|(?:平滑|去噪|降噪|中值|重采样|sg)\s*(\d+)",clause)
            if w and op in ("sg","median","mean","resample"):
                args["count" if op=="resample" else "window"]=int(next(v for v in w.groups() if v))
            if op=="sg" and (m:=re.search(r"(\d)\s*阶",clause)):
                args["order"]=int(m[1])
            if op=="gauss" and (m:=re.search(r"(?:高斯|sigma|σ)\s*=?\s*(\d+\.?\d*)",clause)):
                args["sigma"]=float(m[1])
            if op=="fft" and (m:=re.search(r"(\d+\.?\d*)\s*%",clause)):
                args["cutoff"]=float(m[1])/100
            if op=="range":
                args.update(low=float(bounds[1]),high=float(bounds[2]),axis="y" if "y" in clause else "x")
            plan.steps.append(Step(**args))
    if not plan.model_dump(exclude_defaults=True):
        plan.message="未识别操作。可输入「先用 11 点平滑，再归一化，画折线图」或「y = sqrt(abs(y))」。"
    return Plan.model_validate(plan.model_dump())
