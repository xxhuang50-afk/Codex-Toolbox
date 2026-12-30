"""Structure, epitaxy and elastic properties. Lattice vectors are rows in Å."""
from math import gcd
import numpy as np
import spglib
spglib.error.OLD_ERROR_HANDLING = False
from pydantic import Field, StrictInt

from .models import Model
from . import crystal

Indices = tuple[StrictInt, StrictInt, StrictInt]
Vector = tuple[float, float, float]


class Surface(Model):
    cell: tuple[float, float, float, float, float, float]
    plane: Indices = (0, 0, 1)
    u: Indices = (1, 0, 0)
    v: Indices = (0, 1, 0)
    repeat: StrictInt = Field(1, ge=1, le=1000)
    positions: list[Vector] = Field(default_factory=list, max_length=4096)
    species: list[StrictInt] = Field(default_factory=list, max_length=4096)


class Interface(Model):
    film: Surface
    substrate: Surface
    search_limit: StrictInt = Field(0, ge=0, le=50)
    stiffness_GPa: list[list[float]] | None = None
    symprec_A: float = Field(1e-5, ge=1e-8, le=.1)


def basis(params):
    a, b, c, alpha, beta, gamma = params
    if not (.0001 < min(a,b,c) <= max(a,b,c) <= 1e5 and
            0 < min(alpha,beta,gamma) <= max(alpha,beta,gamma) < 180):
        raise ValueError("晶胞长度须为正，三个角须在 0 至 180 度之间")
    ca, cb, cg = np.cos(np.radians([alpha,beta,gamma]))
    sg = np.sin(np.radians(gamma))
    h = (ca - cb*cg)/sg
    z2 = 1 - cb*cb - h*h
    if z2 < 1e-10 or sg < 1e-6:
        raise ValueError("所给晶胞不存在或已退化")
    return np.array([[a,0,0], [b*cg,b*sg,0], [c*cb,c*h,c*np.sqrt(z2)]])


def describe(s, tol):
    cell = basis(s.cell)
    h,u,v = np.array([s.plane, s.u, s.v], dtype=float)
    if np.abs([h,u,v]).max()>10000 or not np.any(h) or h@u or h@v:
        raise ValueError("请核对晶面与面内指数，须同时满足 h·u = h·v = 0，晶面不得为零")
    normal = np.linalg.solve(cell, h)
    xy = np.array([u,v]) @ cell
    axes = crystal.frame(normal, xy[0])
    x, y, angle, area = crystal.metric(xy)
    local = (xy @ axes.T)[:,:2]
    if local[1,1] < 0:
        raise ValueError("请反转 v 指数，使 u、v 与晶面法向构成右手系")
    report = dict(lattice_A=cell.tolist(), d_A=float(1/np.linalg.norm(normal)),
                  axes_rows=axes.tolist(), length_A=[x,y], angle_deg=angle,
                  single_area_A2=area, symmetry=None)
    if len(s.species) != len(s.positions) or any(not 1 <= z <= 10000 for z in s.species):
        raise ValueError("每个分数坐标需要对应一个正整数物种编号")
    if s.species:
        if np.max(np.abs(s.positions)) > 1000 or np.linalg.cond(cell)>1e5:
            raise ValueError("坐标或晶胞超出对称性分析范围")
        try:
            group = spglib.get_symmetry_dataset((cell, np.mod(s.positions,1), s.species), symprec=tol)
        except spglib.SpglibError as error:
            raise ValueError("无法判定空间群，请检查原子重叠与容差") from error
        if group is None:
            raise ValueError("无法判定空间群，请检查原子重叠与容差")
        report['symmetry'] = dict(number=group.number, international=group.international,
                                  pointgroup=group.pointgroup, operations=len(group.rotations))
    return report, local*s.repeat


def period_candidates(film, substrate, limit):
    """Fixed in-plane directions, common scale per side. No azimuthal optimization."""
    lf=np.linalg.norm(film,axis=1)
    ls=np.linalg.norm(substrate,axis=1)
    candidates=[]
    for m in range(1,limit+1):
        for n in range(1,limit+1):
            if gcd(m,n)!=1:
                continue
            dx,dy=100*(m*lf-n*ls)/(n*ls)
            candidates.append(dict(m=m,n=n,fx_pct=float(dx),fy_pct=float(dy),
                                   worst_pct=float(max(abs(dx),abs(dy)))))
    candidates.sort(key=lambda z:(round(z['worst_pct'],12),z['m']+z['n'],z['m']))
    return candidates[:8]


def plane_stress(rotated):
    """Zero sigma33, sigma23 and sigma13. Engineering in-plane shear gamma12."""
    if np.linalg.cond(rotated)>1e12:
        raise ValueError("刚度矩阵病态，无法可靠约化平面应力")
    a=[0,1,5]
    b=[2,3,4]
    coupling=rotated[np.ix_(a,b)]
    q=rotated[np.ix_(a,a)]-coupling@np.linalg.solve(rotated[np.ix_(b,b)],coupling.T)
    compliance=np.linalg.solve(q,np.eye(3))
    return dict(Q_GPa=q.tolist(),Ex_GPa=float(1/compliance[0,0]),Ey_GPa=float(1/compliance[1,1]),
                Gxy_GPa=float(1/compliance[2,2]),nu_xy=float(-compliance[1,0]/compliance[0,0]),
                nu_yx=float(-compliance[0,1]/compliance[1,1]))


def interface(q: Interface):
    f, film = describe(q.film, q.symprec_A)
    s, sub = describe(q.substrate, q.symprec_A)
    match = crystal.epitaxy(np.pad(film, ((0,0),(0,1))), np.pad(sub, ((0,0),(0,1))))
    out = dict(film=f, substrate=s, **match)
    if q.stiffness_GPa is not None:
        rotated=crystal.rotate(q.stiffness_GPa, f['axes_rows'])
        out['rotated_GPa'] = rotated.tolist()
        out['plane_stress'] = plane_stress(rotated)
        out['young_normal_GPa'] = float(crystal.young(q.stiffness_GPa, f['axes_rows'][2]))
    path = np.array([[0,0],[1,0],[1,1],[0,1],[0,0]])
    rows = np.column_stack([path@film, path@sub]).tolist()
    notes = ["指定取向与周期的几何对照。正值表示薄膜更长，未模拟松弛或择优生长。"]
    if q.search_limit:
        out['periods']=period_candidates(film/q.film.repeat,sub/q.substrate.repeat,q.search_limit)
        notes.append("候选 m:n 同时作用于两个面内方向，按最大绝对长度失配排序。倍数不能改变夹角差。")
    if q.stiffness_GPa is not None:
        notes.append("平面应力 Q 的序为 11、22、12，使用工程剪切 γ12，假定 σ33、σ23、σ13 为零。")
    if not f['symmetry'] or not s['symmetry']:
        notes.append("未提供原子基元的一侧不推断空间群。")
    return dict(algorithm="reciprocal normal / crystal 1.0 / spglib "+spglib.__version__,
                constraints="(film − substrate) / substrate × 100；行轴，11 22 33 23 13 12，工程剪切应变",
                results=out, uncertainty="输入未提供协方差。symprec 为几何容差，非统计误差。",
                notes=notes, plots=[dict(kind="interface", data=dict(name="interface",
                  columns=["film x","film y","substrate x","substrate y"],rows=rows))])
