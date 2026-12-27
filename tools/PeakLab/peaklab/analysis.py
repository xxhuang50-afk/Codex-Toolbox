"""Numerical core. All widths are FWHM in physical x units, not sample indices."""
from math import log, pi, radians, sin, sqrt

import numpy as np
from scipy.optimize import least_squares
from scipy.signal import find_peaks, savgol_filter

from .models import Correlation, Job


def profile(x, center, height, width, eta=0.0):
    """Height-normalized pseudo-Voigt. eta=0 Gaussian, eta=1 Lorentzian."""
    u2 = ((x - center) / width) ** 2
    return height * ((1 - eta) * np.exp(-4 * log(2) * u2) + eta / (1 + 4 * u2))


def bragg(two_theta, wavelength):
    if not 0 < two_theta < 180 or wavelength <= 0:
        raise ValueError("布拉格计算要求 0° < 2θ < 180°，且波长为正")
    return wavelength / (2 * sin(radians(two_theta / 2)))


def cubic(d, hkl):
    if d <= 0 or len(hkl) != 3 or not any(hkl):
        raise ValueError("需要正的面间距和非零 Miller 指数")
    return d * sqrt(sum(i * i for i in hkl))


def mismatch(a, ref):
    if min(a, ref) <= 0:
        raise ValueError("晶格常数必须为正")
    return 100 * (a - ref) / ref


def _xy(job):
    s = job.settings
    if max(s.x, s.y) >= len(job.data.columns):
        raise ValueError("所选列在此文件中不存在")
    xy = np.asarray(job.data.rows, dtype=float)[:, [s.x, s.y]]
    good = np.all(np.isfinite(xy), axis=1)
    notes = []
    if not good.all():
        notes.append(f"忽略 {np.count_nonzero(~good)} 行缺失值")
    x, y = xy[good].T
    if s.low is not None:
        x, y = x[x >= s.low], y[x >= s.low]
    if s.high is not None:
        x, y = x[x <= s.high], y[x <= s.high]
    x, inverse, counts = np.unique(x, return_inverse=True, return_counts=True)
    if np.any(counts > 1):
        notes.append("重复 X 值已按 Y 的算术平均合并")
    y = np.bincount(inverse, weights=y) / counts
    if len(x) < max(7, s.smoothing):
        raise ValueError("有效采样点不足，至少需要 7 个不同 X 值且不少于平滑窗口长度")
    return x, y, notes


def _fit(x, y, seeds, s):
    # Fit in scaled coordinates, including a common local linear background.
    span = x[-1] - x[0]
    z = (x - x[0]) / span
    scale = np.ptp(y)
    if scale <= 0:
        raise ValueError("窗口内无变化")
    t = (y - y.min()) / scale
    p0, lower, upper = [t[0], t[-1]], [-2, -2], [2, 2]
    fixed_eta = {"Gaussian": 0., "Lorentzian": 1.}.get(s.model)
    stride = 4 if fixed_eta is None else 3
    centers = [(pos - x[0]) / span for pos, _ in seeds]
    for i, (_, w) in enumerate(seeds):
        c = centers[i]
        left = (centers[i-1] + c) / 2 if i else 0
        right = (centers[i+1] + c) / 2 if i+1 < len(seeds) else 1
        p0 += [c, max(0.1, np.interp(c, z, t)), min(0.95, w / span)]
        lower += [left, 0, np.min(np.diff(z)) / 2]
        upper += [right, 3, 1]
        if fixed_eta is None:
            p0.append(0.45)
            lower.append(0)
            upper.append(1)
    if len(x) <= len(p0):
        raise ValueError("拟合窗口内采样点不足")

    def components(p):
        for j in range(2, len(p), stride):
            yield (*p[j:j+3], p[j+3] if fixed_eta is None else fixed_eta)

    def prediction(p):
        curve = p[0] * (1 - z) + p[1] * z
        for args in components(p):
            curve += profile(z, *args)
        return curve

    fit = least_squares(lambda p: prediction(p) - t, np.clip(p0, lower, upper),
                        bounds=(lower, upper), max_nfev=500)
    if not fit.success:
        raise ValueError("最小二乘未收敛")
    fitted = prediction(fit.x) * scale + y.min()
    r2 = 1 - np.sum((y - fitted)**2) / np.sum((y - np.mean(y))**2)
    peaks = []
    for c, a, w, eta in components(fit.x):
        center, height, width = x[0] + span * c, a * scale, w * span
        area = height * width * ((1 - eta) * sqrt(pi / (4 * log(2))) + eta * pi / 2)
        peaks.append(dict(center=center, height=height, fwhm=width, eta=eta, area=area,
                          apex=np.interp(center, x, fitted), r2=r2))
    return peaks, fitted


def _derive(peaks, s, notes):
    summary = {}
    if s.kind == "XRD":
        if any(not 0 < p["center"] < 180 for p in peaks):
            notes.append("超出 0–180° 的峰已跳过布拉格计算，请检查分析类型和单位")
        for p in peaks:
            if 0 < p["center"] < 180:
                p["d"] = bragg(p["center"], s.wavelength)
        pairs = sorted((abs(p["center"] - a.position), i, j)
                       for i, p in enumerate(peaks) if "d" in p for j, a in enumerate(s.indices))
        used = set()
        for delta, i, j in pairs:
            p = peaks[i]
            if delta <= s.tolerance and j not in used and "hkl" not in p:
                used.add(j)
                p["hkl"] = s.indices[j].hkl
                p["a"] = cubic(p["d"], p["hkl"])
                if s.reference is not None:
                    p["mismatch"] = mismatch(p["a"], s.reference)
        if len(used) != len(s.indices):
            notes.append(f"{len(s.indices)-len(used)} 组晶面指数未匹配到峰")
        if used:
            summary["a"] = np.mean([p["a"] for p in peaks if "a" in p])
            if s.reference:
                summary["mismatch"] = mismatch(summary["a"], s.reference)
    if s.kind == "XRR":
        for p in peaks:
            angle = p["center"] / (2 if s.xrr_axis == "2theta" else 1)
            if s.xrr_axis != "q" and not 0 <= angle < 90:
                raise ValueError("XRR 掠入射角 θ 需在 [0°, 90°) 内，请核对横轴类型")
            p["q"] = angle if s.xrr_axis == "q" else 4 * pi * sin(radians(angle)) / s.wavelength
        if len(peaks) > 1:
            dq = np.diff([p["q"] for p in peaks])
            if np.all(dq > 0):
                summary["thickness"] = 2 * pi / np.median(dq) / 10
                if np.max(abs(dq / np.median(dq) - 1)) > 0.2:
                    notes.append("条纹间距偏差超过 20%，请核对漏峰、杂峰与拟合区间")
    if s.kind == "RC":
        for p in peaks:
            p["arcsec"] = p["fwhm"] * 3600
    if s.kind == "NMR":
        for p in peaks:
            p["hz"] = p["fwhm"] * s.frequency
    return summary


def analyze(job: Job):
    s = job.settings
    x, y, notes = _xy(job)
    signal = y
    if s.log_detect:
        if np.any(y <= 0):
            raise ValueError("对数寻峰需要全部 Y 值为正")
        signal = np.log10(y)
    if s.smoothing:
        signal = savgol_filter(signal, s.smoothing, 2)
    ids, props = find_peaks(signal, distance=s.distance, width=0,
                            prominence=s.prominence / 100 * np.ptp(signal))
    if len(ids) > 100:
        raise ValueError("检测到超过 100 个峰，请增大突出度或最小间距")
    windows = []
    for i, left, right in zip(ids, props["left_ips"], props["right_ips"]):
        width = np.diff(np.interp([left, right], np.arange(len(x)), x))[0]
        start = max(0, min(i-4, np.searchsorted(x, x[i] - s.window * width)))
        stop = min(len(x), max(i+5, np.searchsorted(x, x[i] + s.window * width, side="right")))
        # Jointly fit overlapping peaks. For large groups, use a midpoint boundary.
        if windows and windows[-1][1] > start:
            prev = windows[-1]
            if s.kind != "XRR" and len(prev[2]) < 6 and x[i] - prev[2][-1][0] < 2 * max(width, prev[2][-1][1]):
                prev[1] = max(prev[1], stop)
                prev[2].append((x[i], width))
                continue
            mid = np.searchsorted(x, (x[i] + prev[2][-1][0]) / 2)
            prev[1], start = min(mid, prev[1]), max(mid, start)
        windows.append([start, stop, [(x[i], width)]])
    if s.kind == "XRR" and len(ids) > 1:
        # Limit the outer sides too, where there is no neighboring midpoint.
        first = (x[ids[1]] - x[ids[0]]) / 2
        last = (x[ids[-1]] - x[ids[-2]]) / 2
        windows[0][0] = max(windows[0][0], np.searchsorted(x, x[ids[0]] - first))
        windows[-1][1] = min(windows[-1][1], np.searchsorted(x, x[ids[-1]] + last))
    peaks, segments = [], []
    for start, stop, seeds in windows:
        try:
            group, fitted = _fit(x[start:stop], y[start:stop], seeds, s)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:
            notes.append(f"{seeds[0][0]:.5g} 附近拟合失败：{exc}")
            continue
        for peak in group:
            c, half = peak["center"], peak["fwhm"] / 2
            n = np.searchsorted(x, c + half, side="right") - np.searchsorted(x, c - half)
            if n < 3:
                notes.append(f"{c:.5g} 峰的半高宽内仅 {n} 个采样点，结果可能不可靠")
        peaks.extend(group)
        segments.append(dict(start=int(start), y=fitted.tolist()))
    if len(ids) == 0:
        notes.append("未找到峰，请降低突出度或调整分析范围")
    summary = _derive(peaks, s, notes)
    if s.kind == "NMR":
        peaks.reverse()
    return dict(x=x.tolist(), y=y.tolist(), segments=segments, peaks=peaks,
                detected=len(ids), summary=summary, notes=notes, unit=s.unit,
                xlabel=s.xlabel, ylabel=s.ylabel)


def correlate(query: Correlation):
    idx = query.selection
    if min(idx) < 0 or max(idx) >= len(query.data.columns) or len(set(idx)) != len(idx):
        raise ValueError("请选择不同的有效数据列")
    values = np.asarray(query.data.rows, dtype=float)[:, idx].T
    matrix, counts = [], []
    for a in values:
        row, samples = [], []
        for b in values:
            valid = np.isfinite(a) & np.isfinite(b)
            u, v = a[valid], b[valid]
            samples.append(len(u))
            if len(u) < 2 or np.ptp(u) == 0 or np.ptp(v) == 0:
                row.append(None)
            else:
                row.append(float(np.corrcoef(u, v)[0, 1]))
        matrix.append(row)
        counts.append(samples)
    return dict(labels=[query.data.columns[i] for i in idx], matrix=matrix, counts=counts)
