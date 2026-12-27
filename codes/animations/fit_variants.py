"""One-Class SVM boundaries at other nu and gamma values, on the same made-up dots as illustration.json.

    python fit_variants.py      needs scikit-learn and matplotlib (codes/python/requirements.txt)

Saves illustration_variants.json. An illustration only; nothing here is a result.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.svm import OneClassSVM

HERE = Path(__file__).resolve().parent
points = np.array(json.loads((HERE / "illustration.json").read_text())["ocsvm_data"]["points"])
z = (points - points.mean(0)) / points.std(0, ddof=1)
grid = np.linspace(-0.05, 1.05, 300)
xx, yy = np.meshgrid(grid, grid)
where = (np.c_[xx.ravel(), yy.ravel()] - points.mean(0)) / points.std(0, ddof=1)

out = {}
# gamma as a multiple of sklearn's "scale"; the values are spread wider than the grid so the effect is visible
for name, nu, times in (("base", 0.05, 1), ("nu_low", 0.01, 1), ("nu_high", 0.3, 1), ("gamma_high", 0.05, 25),
                        ("gamma_low", 0.05, 0.1)):
    model = OneClassSVM(kernel="rbf", nu=nu, gamma=times / (2 * z.var())).fit(z)
    value = model.decision_function(where).reshape(xx.shape)
    loops = plt.contour(xx, yy, value, levels=[0]).allsegs[0]
    out[name] = {"loops": [l[::2].tolist() + [l[-1].tolist()] for l in loops if len(l) > 8],
                 "support": model.support_.tolist()}
    print(name, len(out[name]["loops"]), "loops", len(model.support_), "support vectors")
(HERE / "illustration_variants.json").write_text(json.dumps(out))
