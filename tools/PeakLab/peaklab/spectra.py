"""Seeded, simultaneous fits. FMR is dL/dH, not an absorption peak."""
import numpy as np
from scipy.optimize import least_squares
from .analysis import profile, _xy
from .models import Job


def fit(job: Job, centers, width, eta, derivative=False):
    x,y,notes = _xy(job)
    if not 1<=len(centers)<=6 or len(x)<max(15,4*len(centers)+4) or len(x)>30000:
        raise ValueError("请指定 1–6 个峰中心和足够的点，单次拟合最多 30000 点")
    span=x[-1]-x[0]
    yscale=np.ptp(y)
    if yscale<=0 or not np.isfinite(span+yscale) or span<=0:
        raise ValueError("信号或横轴没有有效变化")
    step=np.median(np.diff(x))/span
    seeds=(np.sort(centers)-x[0])/span
    if min(seeds)<=0 or max(seeds)>=1 or np.any(np.diff(seeds)<step):
        raise ValueError("初始峰位应在数据内部，且至少相隔一个采样间距")
    if not 2*step < width/span < 1:
        raise ValueError("初始吸收半高全宽须超过两个采样间距且小于数据跨度")
    u=(x-x[0])/span
    y0=np.median(y)
    t=(y-y0)/yscale
    boundaries=np.r_[0,(seeds[1:]+seeds[:-1])/2,1]

    def shape(c,w):
        if not derivative:
            return profile(u,c,1.,w,eta)
        z=2*(u-c)/w
        return -4*z/(1+z*z)**2  # w*dL/du; signed multiplier allowed

    def predict(p):
        return p[0]+p[1]*(u-.5)+sum(a*shape(c,w) for c,a,w in p[2:].reshape(-1,3))

    w=width/span
    coeff=np.linalg.lstsq(np.column_stack([np.ones_like(u),u-.5,*[shape(c,w) for c in seeds]]),
                           t,rcond=None)[0]
    init=list(coeff[:2])
    lo=[-np.inf,-np.inf]
    hi=[np.inf,np.inf]
    for i,c in enumerate(seeds):
        init.extend([c,coeff[2+i] if derivative else max(.02,coeff[2+i]),w])
        lo.extend([boundaries[i],-np.inf if derivative else 0.,2*step])
        hi.extend([boundaries[i+1],np.inf,1.])
    sol=least_squares(lambda p: predict(p)-t,init,bounds=(lo,hi),max_nfev=450,x_scale="jac")
    if not sol.success:
        raise ValueError("拟合未收敛，请核对初值和背景")
    prediction=predict(sol.x)*yscale+y0
    dof=len(y)-len(init)
    _,sing,vt=np.linalg.svd(sol.jac,full_matrices=False)
    se=None
    if np.any(sol.active_mask) or sing[-1]<=sing[0]*1e-9:
        notes.append("触及约束或参数不可辨识，无法可靠估计标准误。")
    else:
        se=np.sqrt(np.diag((vt.T/(sing**2))@vt)*(2*sol.cost/dof))
    peaks=[]
    for i,(c,a,w) in enumerate(sol.x[2:].reshape(-1,3)):
        peak=dict(center=float(x[0]+c*span),fwhm=float(w*span))
        if derivative:
            peak.update(peak_to_peak=float(w*span/np.sqrt(3)),absorption_amplitude=float(a*yscale*w*span))
        else:
            peak.update(height=float(a*yscale),area=float(a*yscale*w*span*((1-eta)*np.sqrt(np.pi/(4*np.log(2)))+eta*np.pi/2)))
        peaks.append(peak)
    stderr=None if se is None else [dict(center=float(a*span),fwhm=float(b*span)) for a,_,b in se[2:].reshape(-1,3)]
    results=dict(peaks=peaks,r2=float(1-2*sol.cost/np.sum((t-t.mean())**2)),rmse=float(np.sqrt(np.mean((prediction-y)**2))),
                 baseline_mid=float(sol.x[0]*yscale+y0),slope=float(sol.x[1]*yscale/span))
    return dict(algorithm="d(Lorentzian)/dH + linear" if derivative else "pseudo-Voigt + linear",
                constraints="相邻初值中点分区，吸收 FWHM ≥ 两倍中位采样间距。"+(
                    "对称吸收的一阶导数，允许反相，峰峰宽 = FWHM / √3。" if derivative else
                    f"峰高非负，固定洛伦兹比例 {eta}。不做元素归属或成分定量。"),
                uncertainty=dict(method="局部线性化 1σ，假定独立同方差残差及正确的模型",peaks=stderr,dof=dof),
                results=results,notes=notes,
                plots=[dict(data=dict(name=job.data.name,columns=["x","Signal","Fit","Residual"],
                        rows=np.column_stack([x,y,prediction,y-prediction]).tolist()),ys=[1,2])])
