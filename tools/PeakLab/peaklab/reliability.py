"""Right-censored two-parameter Weibull, profiled MLE on log time."""
import numpy as np
from scipy.special import logsumexp
from scipy.optimize import brentq
from scipy.constants import physical_constants
from pydantic import Field

from .models import Model


class Stress(Model):
    test_C: float = Field(ge=-150, le=1500)
    use_C: float = Field(ge=-150, le=1500)
    energy_eV: float = Field(gt=0, le=10)


def lifetime(rows, stress: Stress | None = None):
    if any(len(row)!=2 for row in rows):
        raise ValueError("寿命表只接受两列，时间和事件标志")
    time,event=np.asarray(rows,float).T
    if (not np.isfinite([time,event]).all() or not np.isin(event,[0,1]).all()
            or time.min()<=0 or time.max()>1e100):
        raise ValueError("时间须为正数，1 表示失效，0 表示右删失")
    failed=event==1
    r=int(failed.sum())
    if r<2:
        raise ValueError("至少需要两个实际失效样本")
    logs=np.log(time)
    t=logs-logs.max()
    avg=t[failed].mean()

    def score(k):
        moments=np.exp(k*t)
        return 1/k+avg-np.average(t,weights=moments)

    if score(1e5)>=0:
        raise ValueError("失效时间不足以识别有限形状参数")
    k=brentq(score,1e-6,1e5)
    logscale=logs.max()+(logsumexp(k*t)-np.log(r))/k
    z=k*(logs-logscale)
    u=np.exp(z)
    # Observed negative Hessian wrt (log shape, log scale) at the MLE.
    info=np.array([[r+np.dot(u,z*z),-k*np.dot(u,z)],[-k*np.dot(u,z),k*k*r]])
    if np.linalg.cond(info)>1e12:
        raise ValueError("信息矩阵病态，请增加失效观测")
    cov=np.linalg.inv(info)
    def safe_exp(x):
        if abs(x)>650:
            raise ValueError("外推或区间超出数值范围，请核对输入和单位")
        return float(np.exp(x))
    def interval(value,gradient):
        half=1.95996398454*np.sqrt(gradient@cov@gradient)
        return [safe_exp(value-half),safe_exp(value+half)]
    z10=np.log(-np.log(.9))/k
    scale=safe_exp(logscale)
    b10=safe_exp(logscale+z10)
    results=dict(shape=k,scale=scale,B10=b10,failures=r,right_censored=len(t)-r,
                 log_likelihood=float(r*np.log(k)-logs[failed].sum()+z[failed].sum()-u.sum()))
    uncertainty=dict(method="对数参数观测信息矩阵 + delta 法，近似双侧 95% 区间",
                     shape=interval(np.log(k),[1,0]),scale=interval(logscale,[0,1]),
                     B10=interval(logscale+z10,[-z10,1]))
    notes=["单一失效机理，删失独立。失效数少时区间可能偏差较大。"]
    if stress:
        kb=physical_constants['Boltzmann constant in eV/K'][0]
        log_af=stress.energy_eV/kb*(1/(stress.use_C+273.15)-1/(stress.test_C+273.15))
        results.update(acceleration=safe_exp(log_af),use_scale=safe_exp(logscale+log_af),
                       use_B10=safe_exp(logscale+z10+log_af))
        uncertainty["use_B10"]=interval(logscale+z10+log_af,[-z10,1])
        notes.append("Arrhenius 仅按指定激活能换算。区间未计温度及激活能误差。")
    grid=np.linspace(0,max(time.max(),1.6*scale),321)
    with np.errstate(over="ignore"):
        survival=np.exp(-np.power(grid/scale,k))
    return dict(algorithm="Weibull MLE"+(" + Arrhenius" if stress else ""),
                constraints="位置参数固定 0，事件标志 1 失效 / 0 右删失",
                results=results,uncertainty=uncertainty,notes=notes,
                plots=[dict(data=dict(name="survival",columns=["Time","R(t)"],rows=np.c_[grid,survival].tolist()),
                            ylabel="Survival probability",ymin=0,ymax=1.02)])
