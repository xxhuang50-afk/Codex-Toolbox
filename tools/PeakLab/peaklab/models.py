"""Shared, serializable settings for the CLI, the GUI and the Python API."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, str_max_length=256)


class Data(Model):
    name: str
    categories: list[str] = Field(default_factory=list, max_length=200_000)
    columns: list[str] = Field(min_length=2, max_length=64)
    rows: list[list[float | None]] = Field(min_length=2, max_length=200_000)

    @model_validator(mode="after")
    def shape(self):
        if self.categories and len(self.categories)!=len(self.rows):
            raise ValueError("标签长度与数据行数不一致")
        if any(len(r) != len(self.columns) for r in self.rows):
            raise ValueError("数据列数不一致")
        if len(set(self.columns)) != len(self.columns):
            raise ValueError("列名不能重复")
        return self


class Assignment(Model):
    position: float
    hkl: tuple[int, int, int]

    @field_validator("hkl")
    @classmethod
    def reflection(cls, v):
        if not any(v) or max(map(abs, v)) > 999:
            raise ValueError("无效的 Miller 指数")
        return v


class Settings(Model):
    kind: Literal["XRD", "XRR", "RC", "NMR", "FMR", "XY"] = "XRD"
    x: int = Field(0, ge=0)
    y: int = Field(1, ge=0)
    model: Literal["Pseudo-Voigt", "Gaussian", "Lorentzian"] = "Pseudo-Voigt"
    prominence: float = Field(5, gt=0, le=100)
    distance: int = Field(20, ge=1, le=200_000)
    smoothing: int = Field(0, ge=0, le=101)
    window: float = Field(3, ge=1, le=15)
    low: float | None = None
    high: float | None = None
    wavelength: float = Field(1.5406, gt=0, le=100)
    reference: float | None = Field(None, gt=0, le=10000)
    indices: list[Assignment] = Field(default_factory=list, max_length=100)
    tolerance: float = Field(0.15, gt=0, le=5)
    frequency: float = Field(400, gt=0, le=2000)
    xrr_axis: Literal["2theta", "theta", "q"] = "2theta"
    log_detect: bool = False
    x_unit: str = Field("a.u.", max_length=24)
    y_unit: str = Field("counts", max_length=24)

    @model_validator(mode="after")
    def check(self):
        if self.kind == "FMR" and self.x_unit not in ("mT", "T", "Oe", "kOe"):
            raise ValueError("FMR 需要标明磁场单位 mT、T、Oe 或 kOe")
        if self.x == self.y:
            raise ValueError("X 和 Y 必须选择不同列")
        if self.smoothing and (self.smoothing < 3 or not self.smoothing % 2):
            raise ValueError("平滑窗口需为 ≥3 的奇数，或 0 关闭")
        if self.low is not None and self.high is not None and self.low >= self.high:
            raise ValueError("起点必须小于终点")
        return self

    @property
    def unit(self):
        if self.kind == "FMR":
            return self.x_unit
        if self.kind == "XY":
            return self.x_unit
        if self.kind == "XRR" and self.xrr_axis == "q":
            return "Å⁻¹"
        return "ppm" if self.kind == "NMR" else "°"

    @property
    def xlabel(self):
        axis = {"XRD": "2θ", "XRR": {"theta": "θ", "q": "qz", "2theta": "2θ"}[self.xrr_axis],
                "RC": "ω", "NMR": "Chemical shift", "FMR": "Field", "XY": "X"}[self.kind]
        return f"{axis} ({self.unit})"

    @property
    def ylabel(self):
        axis = {"FMR": "Absorption", "XRR": "Reflectivity", "XY": "Y"}.get(self.kind, "Intensity")
        return f"{axis} ({self.y_unit})"


class Job(Model):
    data: Data
    settings: Settings


class Correlation(Model):
    data: Data
    selection: list[int] = Field(min_length=2, max_length=24)


class Style(Model):
    width: float = Field(160, ge=70, le=240)
    height: float = Field(96, ge=55, le=240)
    dpi: Literal[300, 600, 1200] = 600
    size: float = Field(10, ge=6, le=20)
    font: Literal["Sans", "Serif"] = "Sans"
    color: str = Field("#5748e7", pattern="^#[0-9a-fA-F]{6}$")
    fit_color: str = Field("#f17c46", pattern="^#[0-9a-fA-F]{6}$")
    linewidth: float = Field(1.2, ge=0.3, le=5)
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    grid: bool = False
    legend: bool = True
    labels: bool = True
    fits: bool = True
    raw: bool = True
    log: bool | None = None
    transparent: bool = False


class Export(Model):
    job: Job
    style: Style = Field(default_factory=Style)
    fmt: Literal["svg", "png", "pdf"] = "svg"
    view: Literal["curve", "residual", "matrix"] = "curve"
    selection: list[int] = Field(default_factory=list, max_length=24)


class Batch(Model):
    jobs: list[Job] = Field(min_length=1, max_length=50)
    style: Style = Field(default_factory=Style)
    fmt: Literal["svg", "png", "pdf"] = "svg"
    overlay: bool = False
