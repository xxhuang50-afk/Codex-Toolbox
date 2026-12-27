"""Publication figures. Use the object API and serialize access to Matplotlib."""
from io import BytesIO
from threading import Lock

import matplotlib as mpl
import numpy as np
from matplotlib import font_manager
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import AutoMinorLocator, FuncFormatter, MaxNLocator, NullFormatter

from .analysis import analyze, correlate
from .models import Correlation, Export

_LOCK = Lock()
_FONTS = {f.name for f in font_manager.fontManager.ttflist}
_CJK = [f for f in ("Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", "SimHei",
                     "Hiragino Sans GB", "Noto Sans CJK JP") if f in _FONTS]


def _log_tick(value, _):
    """Use literal Unicode exponents while user-supplied math markup stays disabled."""
    if value <= 0:
        return ""
    exponent = np.log10(value)
    if not np.isclose(exponent, round(exponent)):
        return f"{value:g}"
    return "10" + str(round(exponent)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))


def _curve(ax, result, settings, style, residual=False):
    x, y = np.asarray(result["x"]), np.asarray(result["y"])
    if not residual and not (style.raw or (style.fits and result["segments"])):
        raise ValueError("没有可见的曲线，请显示原始数据或检查寻峰结果")
    if residual and not result["segments"]:
        raise ValueError("未找到可用的拟合残差")
    use_log = style.log if style.log is not None else settings.kind == "XRR" and min(y) > 0
    if use_log and not residual:
        if min(y) <= 0:
            raise ValueError("对数坐标需要所有 Y 值为正")
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(_log_tick))
        ax.yaxis.set_minor_formatter(NullFormatter())
    if residual:
        ax.axhline(0, color="#888888", lw=0.6)
    elif style.raw:
        ax.plot(x, y, color=style.color, lw=style.linewidth, label="Data")
    if residual or style.fits:
        for i, seg in enumerate(result["segments"]):
            part = slice(seg["start"], seg["start"] + len(seg["y"]))
            line = y[part] - seg["y"] if residual else seg["y"]
            ax.plot(x[part], line, color=style.color if residual else style.fit_color,
                    lw=style.linewidth, ls="-" if residual or not style.raw else "--",
                    label=None if i else "Residual" if residual else settings.model)
    ax.set_xlim(x[0], x[-1])
    ax.margins(y=0.18 if style.labels and not residual else 0.06)
    if not residual and not use_log and 0 <= min(y) < 0.2 * max(y):
        ax.set_ylim(bottom=0)
    if settings.kind == "NMR":
        ax.invert_xaxis()
    if not residual and style.labels:
        last = -1.
        for peak in result["peaks"]:
            frac = abs((peak["center"] - ax.get_xlim()[0]) / np.ptp(x))
            if frac - last < style.size * 1.04 / style.width:
                continue
            ax.annotate(f"{peak['center']:.3f}", (peak["center"], peak["apex"]),
                        xytext=(0, 4), textcoords="offset points", fontsize=style.size * 0.81,
                        ha="left" if frac < .07 else "right" if frac > .93 else "center")
            last = frac
    ax.set_xlabel(style.xlabel or result["xlabel"])
    ax.set_ylabel(f"Residual ({settings.y_unit})" if residual else style.ylabel or result["ylabel"])


def _heatmap(fig, ax, matrix, style):
    names = matrix["labels"]
    n = len(names)
    values = np.array(matrix["matrix"], dtype=float)
    edges = np.arange(n + 1) - 0.5
    image = ax.pcolormesh(edges, edges, values, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.set_xticks(range(n), names, rotation=45, ha="right", rotation_mode="anchor")
    ax.set_yticks(range(n), names)
    ax.tick_params(length=0, labelsize=min(style.size, style.height * 1.35 / n))
    for spine in ax.spines.values():
        spine.set_visible(False)
    if style.labels:
        for (r, c), value in np.ndenumerate(values):
            ax.text(c, r, "—" if np.isnan(value) else f"{value:.2f}", va="center", ha="center",
                    color="white" if abs(value) > 0.56 else "#181821",
                    fontsize=min(style.size, min(style.width, style.height) * 0.51 / n))
    bar = fig.colorbar(image, ax=ax, shrink=0.88, label="Pearson r")
    bar.solids.set_rasterized(False)


def render(req: Export, result=None, overlay=None):
    """Render bytes, optionally reusing one fit or overlaying compatible spectra."""
    style, settings = req.style, req.job.settings
    if req.view == "matrix":
        matrix = correlate(Correlation(data=req.job.data, selection=req.selection))
    elif result is None and overlay is None:
        result = analyze(req.job)
    family = "DejaVu Serif" if style.font == "Serif" else "DejaVu Sans"
    params = {"font.family": [family, *_CJK[:1]], "font.size": style.size,
              "pdf.fonttype": 42, "svg.fonttype": "path", "axes.linewidth": 0.8,
              "text.parse_math": False, "axes.unicode_minus": True, "path.simplify": False}
    if req.fmt == "png" and style.width * style.height * (style.dpi / 25.4)**2 > 45e6:
        raise ValueError("PNG 超过 4500 万像素，请调低尺寸或 DPI")
    with _LOCK, mpl.rc_context(params):
        fig = Figure(figsize=(style.width/25.4, style.height/25.4), layout="constrained")
        FigureCanvasAgg(fig)
        ax = fig.subplots()
        if req.view == "matrix":
            _heatmap(fig, ax, matrix, style)
        else:
            if overlay is None:
                _curve(ax, result, settings, style, req.view == "residual")
            else:
                for name, line in overlay:
                    y = np.asarray(line["y"])
                    norm = (y-y.min()) / np.ptp(y) if np.ptp(y) else 0*y
                    ax.plot(line["x"], norm, label=name, lw=style.linewidth)
                ax.set_xlabel(style.xlabel or settings.xlabel)
                ax.set_ylabel("Normalized intensity (a.u.)")
                if settings.kind == "NMR":
                    ax.invert_xaxis()
            ax.tick_params(direction="in", top=True, right=True, which="both")
            ax.xaxis.set_minor_locator(AutoMinorLocator(2))
            ax.xaxis.set_major_locator(MaxNLocator(7))
            if ax.get_yscale() != "log":
                ax.yaxis.set_minor_locator(AutoMinorLocator(2))
            if style.grid:
                ax.grid(color="#c7c7ca", linestyle=":", lw=0.55)
                ax.set_axisbelow(True)
            if style.legend:
                ax.legend(frameon=False, fontsize=style.size * 0.8, loc="best")
        if style.title:
            ax.set_title(style.title, fontsize=style.size * 1.1)
        out = BytesIO()
        fig.savefig(out, format=req.fmt, dpi=style.dpi, transparent=style.transparent)
        fig.clear()
        return out.getvalue()
