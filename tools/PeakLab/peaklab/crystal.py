"""Materials Research Agent elastic.py / matching.py, isolated from project data.
Rows of R are new Cartesian axes in the original frame. Voigt order 11,22,33,23,13,12.
Stress uses physical shear, strain uses engineering shear. Units follow the input.
"""
import numpy as np

API_VERSION = "1.0"
PAIRS = ((0,0),(1,1),(2,2),(1,2),(0,2),(0,1))
_INDEX = np.array([[0,5,4],[5,1,3],[4,3,2]])


def mismatch(film, template):
    """Percent relative to the template, not coherent strain relative to film."""
    if not np.isfinite([film, template]).all() or min(film, template) <= 0:
        raise ValueError("晶格常数必须为正且有限")
    return 100 * (film - template) / template


def unit(v):
    a = np.asarray(v, dtype=float)
    if a.shape != (3,) or not np.isfinite(a).all() or not np.any(a):
        raise ValueError("请输入非零且有限的三维笛卡尔向量")
    a = a / np.max(np.abs(a))
    return a / np.linalg.norm(a)


def frame(normal, in_plane):
    n, x = unit(normal), unit(in_plane)
    if abs(n @ x) > 1e-9:
        raise ValueError("面内方向必须垂直于法向")
    return np.array([x, np.cross(n,x), n])


def metric(basis):
    x,y = np.asarray(basis, dtype=float)
    angle = np.degrees(np.arccos(np.clip(unit(x) @ unit(y), -1, 1)))
    if np.linalg.norm(np.cross(unit(x),unit(y))) < 1e-12:
        raise ValueError("两个面内方向必须线性无关")
    return np.linalg.norm(x), np.linalg.norm(y), angle, np.linalg.norm(np.cross(x,y))


def epitaxy(film, template, m=1, n=1):
    """Compare two specified in-plane repeat pairs. No search for a preferred orientation."""
    if any(type(i) is not int or i < 1 for i in (m,n)):
        raise ValueError("周期倍率应为正整数")
    fx,fy,fa,farea = metric(np.asarray(film, float)*m)
    sx,sy,sa,sarea = metric(np.asarray(template, float)*n)
    return dict(fx_pct=mismatch(fx,sx), fy_pct=mismatch(fy,sy), delta_angle_deg=fa-sa,
                film_area=farea, template_area=sarea)


def _stiffness(c):
    c = np.asarray(c, float)
    if (c.shape != (6,6) or not np.isfinite(c).all() or
            not np.allclose(c, c.T, atol=1e-10, rtol=1e-10) or np.linalg.eigvalsh(c)[0] <= 0):
        raise ValueError("需要对称正定的 6×6 刚度矩阵")
    return c


def rotate(c, rotation):
    r = np.asarray(rotation, float)
    if (r.shape != (3,3) or not np.allclose(r @ r.T, np.eye(3), atol=1e-8, rtol=0)
            or np.linalg.det(r) <= 0):
        raise ValueError("需要右手正交坐标系")
    d = _stiffness(c)[_INDEX[:,:,None,None],_INDEX[None,None,:,:]]
    e = np.einsum("ip,jq,kr,ls,pqrs->ijkl", r,r,r,r,d, optimize=True)
    return np.array([[e[i,j,k,l] for k,l in PAIRS] for i,j in PAIRS])


def young(c, direction):
    x = unit(direction)
    v = np.array([x[i]*x[j] for i,j in PAIRS])
    return 1 / (v @ np.linalg.solve(_stiffness(c),v))
