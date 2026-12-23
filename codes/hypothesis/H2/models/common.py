"""Scaling, PCA, trial medians and the percentile line, shared by every fit."""
import numpy as np
from sklearn.decomposition import PCA

SEED = 42


def fit_inputs(train, k=None):
    """Fit the scaler (and PCA with k components, if given) on the training windows only.
    Returns a transform with .mean, .sd and .pca; call it on any windows."""
    return Inputs(train, k)


class Inputs:
    def __init__(self, train, k=None):
        self.mean = train.mean(axis=0)
        sd = train.std(axis=0, ddof=1)
        self.sd = np.where(sd > 1e-12, sd, 1.0)  # a feature that never changes is left unscaled
        self.pca = None
        if k is not None:
            self.pca = PCA(n_components=k, svd_solver="full").fit((train - self.mean) / self.sd)

    def __call__(self, windows):
        z = (windows - self.mean) / self.sd
        return z if self.pca is None else self.pca.transform(z)


def trial_median(window_scores):
    """Windows must be ordered by trial, six per trial."""
    return np.median(np.asarray(window_scores).reshape(-1, 6), axis=1)


def line(scores, percentile=95):
    return float(np.percentile(scores, percentile))
