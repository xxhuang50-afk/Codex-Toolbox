"""Auditable, side-effect-free data processing for the visual workflow."""
import ast
import operator
from typing import Literal

import numpy as np
from pydantic import Field, model_validator
from scipy import ndimage, sparse
from scipy.integrate import cumulative_trapezoid
from scipy.signal import savgol_filter
from scipy.sparse.linalg import spsolve

from .models import Data, Model


class Step(Model):
    op: Literal["sg","median","gauss","mean","fft","asls","linear","minmax","zscore",
                "log","sqrt","abs","derivative","integral","formula","range","drop",
                "interpolate","sort","iqr","resample","center"]
    window: int = Field(11,ge=3,le=501)
    order: int = Field(2,ge=1,le=6)
    sigma: float = Field(2,gt=0,le=80)
    cutoff: float = Field(0.2,gt=0,le=1)
    lam: float = Field(1e5,ge=1,le=1e10)
    asym: float = Field(0.01,gt=0,lt=1)
    expr: str = Field("y",max_length=150)
    low: float | None = None
    high: float | None = None
    count: int = Field(1000,ge=3,le=100000)
    axis: Literal["x","y"] = "x"


class Flow(Model):
    data: Data
    x: int = Field(0,ge=0)
    ys: list[int] = Field(default_factory=lambda:[1],min_length=1,max_length=16)
    steps: list[Step] = Field(default_factory=list,max_length=24)

    @model_validator(mode="after")
    def validate_selection(self):
        cols = [self.x,*self.ys]
        if len(set(cols))!=len(cols) or min(cols)<0 or max(cols)>=len(self.data.columns):
            raise ValueError("请为 X 和 Y 选择不同的有效数据列")
        return self


FILTERS={"sg","median","gauss","mean","fft"}
NAMES={"sg":"Savitzky–Golay","median":"中值滤波","gauss":"高斯滤波","mean":"滑动平均","fft":"FFT 低通",
       "asls":"AsLS 基线","linear":"端点基线","minmax":"归一化","zscore":"标准化","log":"log₁₀",
       "sqrt":"平方根","abs":"绝对值","derivative":"一阶导数","integral":"累计积分","formula":"自定义函数",
       "range":"区间筛选","drop":"去除缺失行","interpolate":"线性填补","sort":"按 X 升序",
       "iqr":"IQR 剔除","resample":"等距重采样","center":"去均值"}

FUNCS={"abs":np.abs,"sqrt":np.sqrt,"log":np.log,"ln":np.log,"log10":np.log10,"exp":np.exp,
       "sin":np.sin,"cos":np.cos,"tan":np.tan,"arcsin":np.arcsin,"arccos":np.arccos,
       "mean":np.mean,"std":np.std,"min":np.min,"max":np.max,"median":np.median}
BINARY={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:np.divide,ast.Pow:np.power}


def formula(expr, x, y, columns):
    """Interpret a restricted numeric expression. No eval, Python statements or attributes."""
    variables={"x":x,"y":y,"pi":np.pi,"e":np.e,**{f"c{i+1}":c for i,c in enumerate(columns.T)}}
    def visit(n):
        if isinstance(n,ast.Constant) and type(n.value) in (float,int):
            return float(n.value)
        if isinstance(n,ast.Name) and n.id in variables:
            return variables[n.id]
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
            v=visit(n.operand)
            return -v if isinstance(n.op,ast.USub) else v
        if isinstance(n,ast.BinOp) and type(n.op) in BINARY:
            return BINARY[type(n.op)](visit(n.left),visit(n.right))
        if (isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in FUNCS
                and len(n.args)==1 and not n.keywords):
            return FUNCS[n.func.id](visit(n.args[0]))
        raise ValueError("只支持数值、x、y、c1…c64、四则运算、幂和手册所列函数")
    try:
        tree=ast.parse(expr.strip().lower().replace("^","**"),mode="eval")
        if sum(1 for _ in ast.walk(tree))>70:
            raise ValueError("表达式过长")
        with np.errstate(all="ignore"):
            return np.broadcast_to(visit(tree.body),y.shape)
    except (SyntaxError,TypeError,OverflowError,ArithmeticError) as exc:
        raise ValueError("请检查公式写法和数值范围") from exc


def asls(y, lam, asym):
    n=len(y)
    d=sparse.diags([1.,-2.,1.],[0,1,2],shape=(n-2,n),format="csc")
    penalty=lam*(d.T@d)
    weights=np.ones(n)
    for _ in range(10):
        baseline=spsolve(sparse.diags(weights,format="csc")+penalty,weights*y)
        weights=np.where(y>baseline,asym,1-asym)
    return y-baseline


def noise_report(before, after):
    """Curvature-based noise proxy for an approximately uniformly sampled smooth signal."""
    def noise(y):
        d=np.diff(y,n=2)
        return float(np.median(np.abs(d-np.median(d)))/(.67448975*np.sqrt(6)))
    a,b=noise(before),noise(after)
    floor=np.finfo(float).eps*max(np.max(np.abs(before)),1e-200)*10
    def snr(y,n):
        return float(20*np.log10(y.std()/n)) if n>floor and y.std()>floor else None
    return dict(before=a,after=b,rate=float(100*(1-b/a)) if a>floor else None,
                snr_in=snr(before,a),snr_out=snr(after,b),
                rmse=float(np.sqrt(np.mean((before-after)**2))))


def _transform(s,x,y,m):
    op=s.op
    if op in FILTERS and len(y)<5:
        raise ValueError("滤波至少需要 5 个数据点")
    if op in ("sg","median","mean") and (s.window%2!=1 or s.window>len(y)):
        raise ValueError("窗口应为不超过数据长度的奇数")
    if op=="sg":
        if s.order>=s.window:
            raise ValueError("多项式阶数需小于窗口")
        return savgol_filter(y,s.window,s.order)
    if op=="median":
        return ndimage.median_filter(y,size=s.window,mode="reflect")
    if op=="mean":
        return ndimage.uniform_filter1d(y,size=s.window,mode="reflect")
    if op=="gauss":
        return ndimage.gaussian_filter1d(y,s.sigma,mode="reflect")
    if op=="fft":
        if not uniform(x):
            raise ValueError("FFT 需等间距数据，请先等距重采样")
        # Mirror to avoid the jump at the periodic seam.
        z=np.r_[y,y[::-1]]
        freq=np.fft.rfft(z)
        freq[np.fft.rfftfreq(len(z))>s.cutoff/2]=0
        return np.fft.irfft(freq,n=len(z))[:len(y)]
    if op=="linear":
        if x[0]==x[-1]:
            raise ValueError("两个端点的 X 不能相同")
        return y-(y[0]+(x-x[0])*(y[-1]-y[0])/(x[-1]-x[0]))
    if op=="asls":
        if len(y)<4:
            raise ValueError("AsLS 至少需要 4 个点")
        return asls(y,s.lam,s.asym)
    if op=="minmax":
        if np.ptp(y)==0:
            raise ValueError("常量列无法归一化")
        return (y-y.min())/np.ptp(y)
    if op=="zscore":
        if not y.std():
            raise ValueError("常量列无法标准化")
        return (y-y.mean())/y.std()
    if op=="center":
        return y-y.mean()
    if op=="log":
        if y.min()<=0:
            raise ValueError("log₁₀ 要求所有值为正")
        return np.log10(y)
    if op=="sqrt":
        if y.min()<0:
            raise ValueError("平方根要求非负值")
        return np.sqrt(y)
    if op=="abs":
        return np.abs(y)
    if op in ("derivative","integral"):
        if not monotone(x):
            raise ValueError("请按 X 排序并排除重复坐标")
        return np.gradient(y,x) if op=="derivative" else cumulative_trapezoid(y,x,initial=0)
    if op=="formula":
        return formula(s.expr,x,y,m)
    raise ValueError("不支持的步骤")


def monotone(x):
    return np.all(np.diff(x)>0) or np.all(np.diff(x)<0)


def uniform(x):
    dx=np.diff(x)
    return monotone(x) and np.allclose(dx,np.median(dx),rtol=1e-3,atol=1e-14)


def describe(data):
    matrix=np.asarray(data.rows,float)
    stats=[]
    for name,col in zip(data.columns,matrix.T):
        a=col[np.isfinite(col)]
        item=dict(name=name,count=len(a),missing=len(col)-len(a))
        if len(a):
            q1,med,q3=np.percentile(a,[25,50,75])
            item.update(mean=a.mean(),std=a.std(),minimum=a.min(),maximum=a.max(),median=med,
                        outliers=int(np.sum((a<q1-1.5*(q3-q1))|(a>q3+1.5*(q3-q1)))))
        stats.append(item)
    return stats


def process(flow: Flow):
    m=np.asarray(flow.data.rows,float)
    categories=np.array(flow.data.categories,dtype=object)
    reports, warnings=[],[]
    xi,ys=flow.x,flow.ys
    for i,s in enumerate(flow.steps):
        op=s.op
        prev=len(m)
        report=dict(step=i+1,op=op,label=NAMES[op],input=prev,metrics=[])
        x=m[:,xi]
        if op in ("drop","range","iqr","sort"):
            if op=="sort":
                keep=np.argsort(x,kind="stable")
            elif op=="drop":
                keep=np.isfinite(m[:,[xi,*ys]]).all(axis=1)
            elif op=="range":
                v=x if s.axis=="x" else m[:,ys[0]]
                keep=np.isfinite(v)
                if s.low is not None:
                    keep &= v>=s.low
                if s.high is not None:
                    keep &= v<=s.high
            else:
                q1,q3=np.nanpercentile(m[:,ys],[25,75],axis=0)
                gap=1.5*(q3-q1)
                keep=((m[:,ys]>=q1-gap)&(m[:,ys]<=q3+gap)).all(axis=1)
                warnings.append("IQR 可能误删真实衍射峰，请检查删去的行数")
            m=m[keep]
            if categories.size:
                categories=categories[keep]
        elif op in ("interpolate","resample"):
            if not np.all(np.isfinite(x)) or not monotone(x):
                raise ValueError("插值需要无缺失、无重复且单调的 X")
            if op=="resample":
                q=np.linspace(x[0],x[-1],s.count)
                output=np.empty((s.count,m.shape[1]))
                categories=np.array([])
                warnings.append("已重采样全部数值列，原分类标签不再适用")
            else:
                q=x
                output=m.copy()
            for j,y in enumerate(m.T):
                if op=="interpolate" and j not in ys:
                    continue
                good=np.isfinite(y)
                if good.sum()<2:
                    raise ValueError("插值要求每列至少两个有效点")
                a,b=x[good],y[good]
                if a[0]>a[-1]:
                    a,b=a[::-1],b[::-1]
                output[:,j]=np.interp(q,a,b)
            m=output
        else:
            if not np.all(np.isfinite(m[:,[xi,*ys]])):
                raise ValueError("所选列存在缺失值，请先添加「去除缺失行」或「线性填补」")
            if op in FILTERS|{"asls"} and not uniform(x):
                warnings.append("X 非等间距，窗口以采样点计，噪声估计可能偏差较大")
            result=m.copy()
            for j in ys:
                y=m[:,j]
                z=_transform(s,x,y,m)
                if not np.all(np.isfinite(z)):
                    raise ValueError("结果包含无效数值，请检查公式定义域、分母和缺失值")
                if op in FILTERS:
                    report["metrics"].append(dict(column=flow.data.columns[j],**noise_report(y,z)))
                result[:,j]=z
            m=result
        if len(m)<2:
            raise ValueError("当前步骤保留的数据少于两行")
        report["output"]=len(m)
        reports.append(report)
    data=Data(name=flow.data.name,columns=flow.data.columns,rows=[
        [v if np.isfinite(v) else None for v in row] for row in m],categories=categories.tolist())
    return dict(data=data,reports=reports,warnings=list(dict.fromkeys(warnings)),stats=describe(data))
