"""One Matplotlib renderer for interactive proofs, individual plots and aligned plates."""
import base64
from io import BytesIO
from typing import Literal

import matplotlib as mpl
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import AutoMinorLocator, FuncFormatter, MaxNLocator, NullFormatter, NullLocator
from pydantic import Field, model_validator
from scipy.stats import linregress

from .analysis import analyze, correlate
from .flow import Flow
from .importers import decode_image
from .models import Correlation, Data, Job, Model, Settings, Style
from .plotting import _CJK, _FONTS, _LOCK, _log_tick

PALETTES={
    "Nature": ["#2877B6","#E45B3D","#179F8A","#8357A5","#E6AC35","#40536D","#D2749B","#6EAEC5"],
    "Science": ["#234C87","#C94247","#50A9BC","#F4A04B","#654997","#37976A","#AB7949","#C76197"],
    "Nature · Earth": ["#1B7375","#D8824D","#435B7D","#99A251","#B95D59","#876D9C","#78B2A3","#8A6555"],
    "Science · Soft": ["#586CBD","#D96879","#4DB19B","#EBA754","#946EAB","#6995AD","#C77952","#84B56E"],
    "PeakLab": ["#6046E6","#EC7D44","#009990","#D55183","#488BD4","#AB8939","#7E68AC","#9D4A5B"],
    "Okabe–Ito": ["#0072B2","#D55E00","#009E73","#CC79A7","#E69F00","#56B4E9","#000000","#F0E442"],
    "Graphite": ["#252830","#777B83","#454956","#979CA9","#626776","#BBBFC6","#13161D","#A8AFBA"]
}
FAMILIES=["DejaVu Sans","DejaVu Serif","DejaVu Sans Mono",
          *[f for f in ("Arial","Helvetica","Times New Roman","Georgia","Calibri","Liberation Sans",
                     "Liberation Serif","Open Sans",*_CJK) if f in _FONTS]]
KINDS={"line":"折线图","scatter":"散点图","area":"面积图","bar":"柱状图","hist":"直方图",
       "box":"箱线图","violin":"小提琴图","fit":"峰拟合","linear":"线性回归","corr":"相关热图",
       "pca":"主成分分析","cluster":"K-means 聚类","predict":"回归预测","classify":"分类评估","image":"原图"}
ML={"pca","cluster","predict","classify"}


class Annotation(Model):
    text: str = Field(min_length=1,max_length=120)
    x: float = Field(.5,ge=0,le=1)
    y: float = Field(.85,ge=0,le=1)
    color: str = Field("#202433",pattern="^#[0-9a-fA-F]{6}$")
    size: float = Field(11,ge=5,le=48)
    bold: bool = False
    box: bool = False
    angle: float = Field(0,ge=-180,le=180)


class Panel(Flow):
    xrd_view: Literal["","fit","residual"] = ""
    kind: str = "line"
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    settings: Settings = Field(default_factory=Settings)
    image: str|None = Field(None,max_length=24_000_000)
    notes: list[Annotation] = Field(default_factory=list,max_length=30)
    scale: Literal["auto","linear","logx","logy","logxy"]="auto"
    reverse: bool = False
    compare: Data|None = None
    bins: int = Field(20,ge=2,le=150)
    k: int = Field(3,ge=2,le=10)
    categories: bool = True
    error: int|None = Field(None,ge=0)
    xmin: float|None = None
    xmax: float|None = None
    ymin: float|None = None
    ymax: float|None = None

    @model_validator(mode="after")
    def options(self):
        if self.xrd_view and (self.kind!="line" or self.x!=0 or len(self.data.columns)!=5 or
                              self.ys!=([1,2] if self.xrd_view=="fit" else [3])):
            raise ValueError("XRD 视图要求信号、拟合、残差和窗口编号")
        if self.kind=="interface" and (len(self.data.columns)!=4 or len(self.data.rows)!=5):
            raise ValueError("外延轮廓需要两组封闭的平面坐标")
        if self.kind not in KINDS and self.kind!="interface":
            raise ValueError("未知图形类型")
        if self.error is not None and self.error>=len(self.data.columns):
            raise ValueError("误差列无效")
        for a,b in [(self.xmin,self.xmax),(self.ymin,self.ymax)]:
            if a is not None and b is not None and a>=b:
                raise ValueError("轴下限必须小于上限")
        return self


class Design(Style):
    family: str = "DejaVu Sans"
    palette: str = "Nature"
    colors: list[str] = Field(default_factory=list,max_length=16)
    frame: bool = False
    ticks: Literal["in","out","inout"] = "out"
    minor: bool = True
    opposing: bool = False
    ticksize: float = Field(9,ge=5,le=22)
    axiswidth: float = Field(.85,ge=.3,le=4)
    marker: Literal["","o","s","^","D","x"] = ""
    markersize: float = Field(4,ge=1,le=15)
    linestyle: Literal["-","--",":","-."] = "-"
    legend_at: Literal["best","upper left","upper right","lower left","lower right","center right"]="best"
    letters: bool = True
    alternate: bool = True
    heat: Literal["RdBu_r","viridis","coolwarm","magma","cividis"]="RdBu_r"

    @model_validator(mode="after")
    def design(self):
        import re
        if self.palette not in PALETTES or self.family not in FAMILIES:
            raise ValueError("请选择可用的字体与色板")
        if any(not re.fullmatch(r"#[0-9a-fA-F]{6}",c) for c in self.colors):
            raise ValueError("颜色需要 6 位十六进制值")
        return self


class Plate(Model):
    panels: list[Panel] = Field(min_length=1,max_length=6)
    columns: int = Field(1,ge=1,le=3)
    design: Design = Field(default_factory=Design)
    fmt: Literal["preview","svg","pdf","png"]="preview"
    arrangement: Literal["grid","lead","row"] = "grid"
    shared: Literal["none","x","y","xy"] = "none"
    editable: bool = False

    @model_validator(mode="after")
    def layout(self):
        n = len(self.panels)
        if self.arrangement == "lead":
            if n not in (3,5) or self.columns != 2:
                raise ValueError("首图跨栏需要 3 或 5 幅图和两列")
            rows = (n+1)//2
        else:
            if self.arrangement == "row":
                if n != 3 or self.columns != 3:
                    raise ValueError("三图并排需要三列")
            elif n not in (1,2,4,6) or n%self.columns:
                raise ValueError("常规网格需要 1、2、4 或 6 幅图")
            rows = n//self.columns
        if self.shared!="none" and (n<2 or any(p.kind!="line" or p.steps for p in self.panels)):
            raise ValueError("只有两组以上同类原始曲线才能共用范围")
        if self.design.width/self.columns < 48 or self.design.height/rows<40:
            raise ValueError("画布过小，每格至少需 48 × 40 mm")
        return self


def _learn(ax,p,arr,colors,style):
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits
    columns=[p.x,*p.ys]
    valid=np.isfinite(arr[:,columns]).all(axis=1)
    a=arr[valid][:,columns]
    if not 4<=len(a)<=30000:
        raise ValueError("建模需要 4–30000 行完整数据")
    with threadpool_limits(limits=1):
        if p.kind in ("pca","cluster"):
            from sklearn.decomposition import PCA
            if np.count_nonzero(a.std(axis=0))<2:
                raise ValueError("至少需要两列有变化的变量")
            z=StandardScaler().fit_transform(a)
            model=PCA(n_components=2,svd_solver="full")
            pc=model.fit_transform(z)
            pct=model.explained_variance_ratio_ * 100
            ax.set_xlabel(f"PC1 ({pct[0]:.1f}%)")
            ax.set_ylabel(f"PC2 ({pct[1]:.1f}%)")
            report=f"完整样本 {len(a)} 行，前两个主成分解释 {pct.sum():.2f}% 的方差"
            group=np.zeros(len(a),int)
            if p.kind=="cluster":
                from sklearn.cluster import KMeans
                from sklearn.metrics import silhouette_score
                if p.k>=len(a) or len(np.unique(z,axis=0))<p.k:
                    raise ValueError("不同样本数必须足够支持选定的簇数")
                group=KMeans(n_clusters=p.k,n_init=10,random_state=42).fit_predict(z)
                score=silhouette_score(z,group,sample_size=min(len(z),2000),random_state=42)
                report+=f" · 轮廓系数 {score:.3f}"
            for g in np.unique(group):
                ax.scatter(*pc[group==g].T,s=style.markersize**2,c=colors[g%len(colors)],
                           label=f"Cluster {g+1}" if p.kind=="cluster" else None,alpha=.82)
            return report
        from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
        from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict
        from sklearn.metrics import accuracy_score, confusion_matrix, r2_score
        target=a[:,0]
        features=a[:,1:]
        if len(a)<10 or not np.ptp(target):
            raise ValueError("五折验证至少需要 10 行数据和有变化的 X 目标值")
        if p.kind=="predict":
            cv=KFold(5,shuffle=True,random_state=42)
            est=RandomForestRegressor(n_estimators=60,random_state=42,max_depth=12)
            pred=cross_val_predict(est,features,target,cv=cv)
            ax.scatter(target,pred,color=colors[0],s=style.markersize**2,alpha=.8)
            ax.plot([min(target),max(target)],[min(target),max(target)],ls="--",color=colors[1])
            ax.set_xlabel("Observed")
            ax.set_ylabel("Predicted")
            return f"随机森林 · 五折样本外 R² = {r2_score(target,pred):.4f} · RMSE = {np.mean((pred-target)**2)**.5:.4g}"
        labels,counts=np.unique(target,return_counts=True)
        if len(labels)>12 or min(counts)<5:
            raise ValueError("分类要求 X 为 2–12 个数字类别，每类至少 5 行")
        cv=StratifiedKFold(5,shuffle=True,random_state=42)
        pred=cross_val_predict(RandomForestClassifier(n_estimators=60,random_state=42,max_depth=12),features,target,cv=cv)
        _matrix(ax,confusion_matrix(target,pred,labels=labels),[f"{v:g}" for v in labels],style,False)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Observed")
        return f"随机森林 · 分层五折样本外准确率 {accuracy_score(target,pred)*100:.2f}% · 行为真实类别，列为预测类别"


def _matrix(ax,matrix,names,style,pearson):
    n=len(names)
    edges=np.arange(n+1)-.5
    lim=dict(vmin=-1,vmax=1) if pearson else dict(vmin=0,vmax=matrix.max())
    cmap=mpl.colormaps[style.heat if pearson else "Blues"]
    img=ax.pcolormesh(edges,edges,matrix,cmap=cmap,**lim)
    ax.invert_yaxis()
    ax.set_xticks(range(n),names,rotation=40,ha="right",rotation_mode="anchor")
    ax.set_yticks(range(n),names)
    if style.labels:
        for (i,j),v in np.ndenumerate(matrix):
            c=cmap(img.norm(v))
            light=np.isnan(v) or np.dot(c[:3],[.299,.587,.114])>.55
            label="—" if np.isnan(v) else f"{v:.2f}" if pearson else str(v)
            ax.text(j,i,label,ha="center",va="center",fontsize=min(style.ticksize,57/n),
                    color="#202432" if light else "white")


def _units(p, yname):
    labels = {"minmax":"Normalized value", "zscore":"Z-score", "log":"log₁₀(Y)",
              "sqrt":"√Y", "derivative":"dY / dX", "integral":"∫ Y dX", "formula":"f(X, Y)"}
    for step in p.steps:
        yname=labels.get(step.op,yname)
    return yname


def _draw(ax,p,s,palette):
    arr=np.asarray(p.data.rows,float)
    names=p.data.columns
    x=arr[:,p.x]
    kind=p.kind
    y0=p.ys[0]
    report=""
    settings=p.settings.model_copy(update={"x":p.x,"y":y0})
    regular=kind in {"line","area","scatter","linear","fit"}
    xname=settings.xlabel if settings.kind!="XY" and p.x==p.settings.x else names[p.x]
    yname=settings.ylabel if settings.kind!="XY" and y0==p.settings.y else names[y0]
    if len(p.ys)>1:
        yname="Value"
    yname=_units(p,yname)
    if p.xrd_view:
        if p.xrd_view=="fit":
            ax.plot(x,arr[:,1],color=palette[0],label="Signal",lw=.65*s.linewidth,
                    marker="o",ms=3.2,markerfacecolor="white",markeredgewidth=.7,
                    markevery=max(1,len(x)//62))
        else:
            ax.axhline(0,color="#555555",lw=.85,ls=":")
        win=arr[:,4]
        # Slice contiguous runs so adjacent but separately fitted windows never get joined.
        ids=np.flatnonzero(np.isfinite(win))
        if len(ids):
            breaks=np.flatnonzero((np.diff(ids)!=1)|(np.diff(win[ids])!=0))+1
            for i,idx in enumerate(np.split(ids,breaks)):
                if p.xrd_view=="fit":
                    ax.plot(x[idx],arr[idx,2],color=palette[1],label="Fit" if i==0 else None,
                            ls="--",lw=1.25*s.linewidth)
                else:
                    ax.plot(x[idx],arr[idx,3],color=palette[0],lw=.8*s.linewidth)
    elif kind=="interface":
        for i,(label,ls) in enumerate([("Film","-"),("Substrate","--")]):
            ax.plot(*arr[:,2*i:2*i+2].T, color=palette[i],label=label,ls=ls,lw=s.linewidth,marker="o",ms=3)
        ax.set_aspect("equal",adjustable="box")
        ax.set_xlabel("x (Å)")
        ax.set_ylabel("y (Å)")
        if s.legend:
            ax.legend(fontsize=s.ticksize)
    elif kind=="image":
        if not p.image:
            raise ValueError("请先导入一张图片")
        image=decode_image(p.image)
        ax.imshow(image,aspect="equal",interpolation="nearest")
        ax.set_xticks([])
        ax.set_yticks([])
    elif kind=="corr":
        idx=[p.x,*p.ys]
        r=correlate(Correlation(data=p.data,selection=idx))
        _matrix(ax,np.asarray(r["matrix"],float),r["labels"],s,True)
        report="Pearson r · 成对删除缺失值，常量列不计算"
    elif kind in ML:
        report=_learn(ax,p,arr,palette,s)
    elif kind in ("box","violin"):
        series=[arr[np.isfinite(arr[:,j]),j] for j in p.ys]
        if any(len(y)<2 for y in series):
            raise ValueError("每列至少需要两个有效数据")
        if kind=="box":
            bodies=ax.boxplot(series,patch_artist=True,medianprops={"color":"#202632"})["boxes"]
        else:
            bodies=ax.violinplot(series,showmedians=True)["bodies"]
        for i,body in enumerate(bodies):
            body.set_facecolor(palette[i%len(palette)])
            body.set_alpha(.7)
        ax.set_xticks(np.arange(1,len(series)+1),[names[j] for j in p.ys],rotation=20)
        ax.set_ylabel(yname)
    elif kind=="fit":
        r=analyze(Job(data=p.data,settings=settings))
        ax.plot(r["x"],r["y"],lw=s.linewidth,color=palette[0],label="Data")
        for i,seg in enumerate(r["segments"]):
            a=seg["start"]
            ax.plot(r["x"][a:a+len(seg["y"])],seg["y"],lw=s.linewidth,color=palette[1],
                    ls="--",label=settings.model if i==0 else None)
        if s.labels:
            for peak in r["peaks"]:
                ax.annotate(f"{peak['center']:.2f}",(peak["center"],peak["apex"]),xytext=(0,5),
                            textcoords="offset points",ha="center",fontsize=s.ticksize*.9)
            ax.margins(y=.15)
        report=f"采用首个 Y 列 · {len(r['peaks'])} 个拟合峰。"+" ".join(r["notes"])
        ax.set(xlabel=xname,ylabel=yname)
    else:
        if p.compare and regular:
            raw=np.asarray(p.compare.rows,float)
            ax.plot(raw[:,p.x],raw[:,y0],color="#929EB4",lw=s.linewidth*.85,alpha=.75,label="Original")
        if kind=="bar" and len(x)>150:
            raise ValueError("柱状图最多 150 行，请先筛选或改用直方图")
        stats=[]
        for i,j in enumerate(p.ys):
            y=arr[:,j]
            valid=np.isfinite(x)&np.isfinite(y)
            xx,yy=x[valid],y[valid]
            color=palette[i%len(palette)]
            if not np.isfinite(y).any() or (kind!="hist" and not len(xx)):
                raise ValueError("所选列无有效数值")
            label=names[j]
            if _units(p,""):
                label=label.split("(")[0].strip() or label
            kw=dict(color=color,label=label)
            if kind in ("scatter","linear"):
                ax.scatter(xx,yy,s=s.markersize**2,marker=s.marker or "o",alpha=.84,**kw)
                if kind=="linear":
                    if len(xx)<3 or np.ptp(xx)==0 or np.ptp(yy)==0:
                        raise ValueError("线性回归要求至少三对点且两列均有变化")
                    reg=linregress(xx,yy)
                    limits=np.array([xx.min(),xx.max()])
                    ax.plot(limits,reg.slope*limits+reg.intercept,lw=s.linewidth,color=color,ls=s.linestyle)
                    stats.append(f"{names[j]} = {reg.slope:.5g} x {reg.intercept:+.5g} · R² = {reg.rvalue**2:.4f} · n = {len(xx)}")
            elif kind=="bar":
                w=.78/len(p.ys)
                pos=np.arange(len(x))+(i-(len(p.ys)-1)/2)*w
                ax.bar(pos,y,width=w,**kw)
                labels=p.data.categories if p.categories and p.data.categories else [f"{v:g}" for v in x]
                step=max(1,len(labels)//10)
                ax.set_xticks(np.arange(len(x))[::step],labels[::step],rotation=30 if len(labels)>5 else 0)
            elif kind=="hist":
                ax.hist(y[np.isfinite(y)],bins=p.bins,alpha=.78,**kw)
            else:
                ax.plot(x,y,lw=s.linewidth,ls=s.linestyle,marker=s.marker or None,
                        markersize=s.markersize,markevery=max(1,len(y)//70),**kw)
                if kind=="area":
                    ax.fill_between(x,y,0,color=color,alpha=.15)
            if p.error is not None and kind not in ("hist",):
                e=arr[:,p.error]
                if np.any(e<0):
                    raise ValueError("误差值不能为负")
                ax.errorbar(pos if kind=="bar" else x,y,yerr=e,fmt="none",ecolor=color,capsize=2,lw=.9)
        ax.set_xlabel(yname if kind=="hist" else "" if kind=="bar" and p.data.categories and p.categories else xname)
        ax.set_ylabel("Count" if kind=="hist" else yname)
        report=" / ".join(stats)
    ax.set_title(p.title,fontsize=s.size*1.08,pad=8)
    if p.xlabel:
        ax.set_xlabel(p.xlabel)
    if p.ylabel:
        ax.set_ylabel(p.ylabel)
    if regular:
        if p.scale in ("logx","logxy"):
            if np.nanmin(x)<=0:
                raise ValueError("对数 X 要求横轴为正")
            ax.set_xscale("log")
        if p.scale in ("logy","logxy") or (p.scale=="auto" and settings.kind=="XRR" and np.nanmin(arr[:,p.ys])>0):
            if np.nanmin(arr[:,p.ys])<=0:
                raise ValueError("对数 Y 要求纵轴为正")
            ax.set_yscale("log")
        if ax.get_xscale()=="log" and any(v is not None and v<=0 for v in (p.xmin,p.xmax)):
            raise ValueError("对数 X 范围必须为正")
        if ax.get_yscale()=="log" and any(v is not None and v<=0 for v in (p.ymin,p.ymax)):
            raise ValueError("对数 Y 范围必须为正")
        ax.margins(x=.025)
        if p.xmin is not None or p.xmax is not None:
            ax.set_xlim(p.xmin,p.xmax)
        if p.ymin is not None or p.ymax is not None:
            ax.set_ylim(p.ymin,p.ymax)
        if p.reverse:
            ax.invert_xaxis()
    for spine in ("top","right"):
        ax.spines[spine].set_visible(s.frame)
    if kind=="image":
        for spine in ax.spines.values():
            spine.set_visible(s.frame)
    ax.tick_params(axis="both",which="both",direction=s.ticks,labelsize=s.ticksize,
                   width=s.axiswidth,top=s.opposing and s.frame,right=s.opposing and s.frame)
    if kind not in ("image","corr","classify"):
        for axis in (ax.xaxis,ax.yaxis):
            if axis.get_scale()=="log":
                axis.set_major_formatter(FuncFormatter(_log_tick))
                axis.set_minor_formatter(NullFormatter())
                if not s.minor:
                    axis.set_minor_locator(NullLocator())
            elif axis is ax.yaxis or kind not in ("bar","box","violin"):
                axis.set_major_locator(MaxNLocator(6))
                if s.minor:
                    axis.set_minor_locator(AutoMinorLocator(2))
        if s.grid:
            ax.grid(linestyle="--",linewidth=.55,color="#dfe3eb")
            ax.set_axisbelow(True)
        if s.legend and ax.get_legend_handles_labels()[0] and (
                len(p.ys)>1 or kind in ("fit","cluster") or p.compare):
            ax.legend(frameon=False,loc=s.legend_at,fontsize=s.ticksize*.9)
    for note in p.notes:
        ax.text(note.x,note.y,note.text,transform=ax.transAxes,ha="center",va="center",
                rotation=note.angle,color=note.color,fontsize=note.size,
                fontweight="bold" if note.bold else "normal",zorder=10,in_layout=False,
                bbox=dict(facecolor="white",edgecolor=note.color,alpha=.9,pad=3) if note.box else None)
    return report


def _sync_limits(axes, shared):
    for dim in ("x","y"):
        if dim not in shared:
            continue
        def signature(ax):
            return (getattr(ax,"get_"+dim+"label")(),getattr(ax,"get_"+dim+"scale")(),
                    getattr(ax,dim+"axis_inverted")())
        if len({signature(a) for a in axes})!=1 or not signature(axes[0])[0]:
            raise ValueError(dim.upper()+" 轴标签、单位、尺度和方向必须一致")
        limits=[getattr(a,"get_"+dim+"lim")() for a in axes]
        pair=(min(min(x) for x in limits),max(max(x) for x in limits))
        if signature(axes[0])[-1]:
            pair=pair[::-1]
        for ax in axes:
            getattr(ax,"set_"+dim+"lim")(*pair)


def render_plate(q:Plate, *, vector=False):
    s=q.design
    colors=s.colors or PALETTES[s.palette]
    colors=colors+PALETTES[s.palette][len(colors):]
    dpi=135 if q.fmt=="preview" else s.dpi
    if q.fmt=="png" and s.width*s.height*(dpi/25.4)**2>45e6:
        raise ValueError("PNG 超过 4500 万像素，请降低 DPI 或尺寸")
    params={"font.family":list(dict.fromkeys([s.family,*_CJK[:1],"DejaVu Sans"])),
            "font.size":s.size,"pdf.fonttype":42,"svg.fonttype":"none" if q.editable else "path","text.parse_math":False,
            "axes.linewidth":s.axiswidth,"path.simplify":False}
    with _LOCK,mpl.rc_context(params):
        fig=Figure(figsize=(s.width/25.4,s.height/25.4),dpi=135,layout="constrained")
        canvas=FigureCanvasAgg(fig)
        if q.arrangement=="lead":
            grid=fig.add_gridspec((len(q.panels)+1)//2,2)
            axes=[fig.add_subplot(grid[0,:])]
            axes.extend(fig.add_subplot(grid[1+i//2,i%2]) for i in range(len(q.panels)-1))
        else:
            axes=fig.subplots(len(q.panels)//q.columns,q.columns,squeeze=False).ravel()
        reports=[]
        for i,(p,ax) in enumerate(zip(q.panels,axes)):
            n=i%len(colors) if s.alternate else 0
            try:
                reports.append(_draw(ax,p,s,colors[n:]+colors[:n]))
            except ValueError as exc:
                raise ValueError(f"图 {chr(i+97)} · {exc}") from exc
            if len(axes)>1 and s.letters:
                ax.set_title(f"({chr(97+i)})",loc="left",fontweight="bold",fontsize=s.size*1.08)
        _sync_limits(axes,q.shared)
        if s.title:
            fig.suptitle(s.title,fontsize=s.size*1.2,fontweight="bold")
        out=BytesIO()
        if q.fmt=="preview":
            canvas.draw()
            rects=[list(ax.get_position().bounds) for ax in axes]
            fig.set_layout_engine("none")
            if vector:
                # Freeze the same axes rectangles used by the pointer overlay. Text
                # paths and lines are rerasterized by the browser at its current DPR.
                fig.savefig(out,format="svg",dpi=300,transparent=s.transparent)
            else:
                canvas.print_png(out)
            result=dict(src=base64.b64encode(out.getvalue()).decode("ascii"),rects=rects,reports=reports,
                        limits=[dict(x=list(ax.get_xlim()),y=list(ax.get_ylim())) for ax in axes])
        else:
            fig.savefig(out,format=q.fmt,dpi=dpi,transparent=s.transparent)
            result=out.getvalue()
        fig.clear()
        return result
