"""Fit One-Class SVM and GMM, with the settings of codes/hypothesis/H2/models, to made-up 2D dots.

    python fit_illustration.py      needs scikit-learn and matplotlib (codes/python/requirements.txt)

Saves illustration.json, which the Manim scenes draw. The dots are invented; nothing here is a result.
"""
import json
import sys
from pathlib import Path

import matplotlib
import matplotlib.path
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hypothesis" / "H2"))
from models import gmm, ocsvm  # noqa: E402
from sklearn.svm import OneClassSVM  # noqa: E402


def curved(rng, n):
    x = rng.uniform(0.12, 0.68, n)
    y = 0.22 + 3.2 * (x - 0.40) ** 2 + rng.normal(0, 0.055, n)
    return np.clip(np.c_[x, y], 0.03, 0.97)


def groups(rng, centres, n):
    return np.clip(np.vstack([rng.normal(c, 0.065, (n, 2)) for c in centres]), 0.03, 0.97)


def boundary(model, scale):
    grid = np.linspace(-0.05, 1.05, 300)
    xx, yy = np.meshgrid(grid, grid)
    z = model.decision_function(scale(np.c_[xx.ravel(), yy.ravel()])).reshape(xx.shape)
    loops = plt.contour(xx, yy, z, levels=[0]).allsegs[0]
    return [loop[::3].tolist() + [loop[-1].tolist()] for loop in loops if len(loop) > 20]


def one_class(points, nu=None):
    mean, sd = points.mean(0), points.std(0, ddof=1)
    scale = lambda p: (p - mean) / sd
    model = ocsvm.fit(scale(points)) if nu is None else OneClassSVM(kernel="rbf", gamma="scale", nu=nu).fit(scale(points))
    return {"points": points.tolist(), "loops": boundary(model, scale)}


def mixture(points):
    model = gmm.fit(points)
    return {"points": points.tolist(), "means": model.means_.tolist(), "covariances": model.covariances_.tolist()}


def first(make, good):
    """The first random set of dots that draws clearly (one rope, or one cloud per group)."""
    for seed in range(500):
        result = make(np.random.default_rng(seed))
        if good(result):
            return result
    raise SystemExit("no clear illustration found")


one_rope = lambda d: len(d["loops"]) == 1


def clearly_outside(d):
    rope = matplotlib.path.Path(d["loops"][0])
    far = [np.hypot(*(np.array(d["loops"][0]) - p).T).min() > 0.025 for p in d["points"]]
    return int(sum(~rope.contains_points(d["points"]) & np.array(far)))


data = {
    "ocsvm_data": first(lambda r: one_class(curved(r, 60)), one_rope),
    "ocsvm_analogy": first(lambda r: one_class(curved(r, 17), nu=0.25),
                           lambda d: one_rope(d) and clearly_outside(d) >= 2),
    "gmm_data": first(lambda r: mixture(groups(r, [(0.24, 0.34), (0.56, 0.66)], 25)),
                      lambda d: len(d["means"]) == 2),
    "gmm_analogy": first(lambda r: mixture(groups(r, [(0.18, 0.28), (0.42, 0.76), (0.66, 0.30)], 6)[:17]),
                         lambda d: len(d["means"]) == 3),
}
(HERE / "illustration.json").write_text(json.dumps(data))
for name, d in data.items():
    print(name, len(d["points"]), "loops" if "loops" in d else "clouds", len(d.get("loops", d.get("means"))))
