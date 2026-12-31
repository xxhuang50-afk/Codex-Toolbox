"""Generate deterministic, synthetic demonstration files (python -m peaklab.samples)."""
from pathlib import Path

import numpy as np

from .analysis import profile
from .models import Assignment
from .readers import read_data

DIRECTORY = Path(__file__).parent / "examples"
NAMES = ["Si_Powder_XRD.csv", "TiN_Film_XRR.txt", "GaN_002_RC.csv", "Ethanol_NMR.txt", "Film_Properties.csv"]
HKL = [(1, 1, 1), (2, 2, 0), (3, 1, 1), (4, 0, 0), (3, 3, 1), (4, 2, 2), (5, 1, 1)]


def positions():
    return 2 * np.rad2deg(np.arcsin(1.5406 * np.linalg.norm(HKL, axis=1) / (2 * 5.431)))


def example(name):
    if name not in NAMES:
        raise ValueError("未知示例")
    data, settings, notices = read_data(name, (DIRECTORY / name).read_bytes())
    if name == NAMES[0]:
        settings.indices = [Assignment(position=x, hkl=h) for x, h in zip(positions(), HKL)]
        settings.reference = 5.430
    return data, settings, notices


def generate():
    rng = np.random.default_rng(1219)

    def write(index, labels, *columns):
        sep = "," if NAMES[index].endswith(".csv") else "\t"
        np.savetxt(DIRECTORY / NAMES[index], np.column_stack(columns), delimiter=sep,
                   header=labels.replace(",", sep), comments="", fmt="%.10g")

    x = np.linspace(20, 100, 4001)
    y = 205 + 540 * np.exp(-(x-20)/14) + 50 * np.sin(x * 0.45)
    for c, a, w in zip(positions(), [11100, 6730, 4540, 2350, 3860, 1700, 2780],
                       [0.38, 0.44, 0.43, 0.52, 0.49, 0.57, 0.61]):
        y += profile(x, c, a, w, 0.58)
    write(0, "2theta,Intensity", x, np.maximum(0, y + rng.normal(0, 62, len(x))))
    x = np.linspace(0.4, 5, 2301)
    q = 4 * np.pi * np.sin(np.deg2rad(x / 2)) / 1.5406
    y = (0.4/x)**3.7 * (0.66 + 0.34*np.cos(q * 320)) * (1 + rng.normal(0, 0.006, len(x)))
    write(1, "2theta,Reflectivity", x, y)
    x = np.linspace(-0.5, 0.5, 1001)
    y = 65 + profile(x, 0.012, 8650, 0.085, 0.35)
    write(2, "Omega,Counts", x, y + rng.normal(0, 28, len(x)))
    x = np.linspace(5, 0, 5001)
    y = 0.02 + rng.normal(0, 0.002, len(x))
    for c, a, w in [(1.19, 0.6, 0.045), (2.68, 0.22, 0.09), (3.65, 0.4, 0.044)]:
        y += profile(x, c, a, w, 1.0)
    write(3, "ppm,Amplitude", x, y)
    t = np.arange(300, 700, 10)

    def noise():
        return rng.normal(0, 1, len(t))

    w = 0.6 - 0.0007*t + 0.041*noise()
    r = 44*w + 2*noise()
    d = 0.06*t + 5*noise()
    write(4, "Temp (C),FWHM (deg),R (ohm),Size (nm),RMS (nm),Power (W)",
          t, w, r, d, d/18 + 0.5*noise(), 80+10*noise())


if __name__ == "__main__":
    generate()
