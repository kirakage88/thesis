"""Gaussian Mixture Model; the number of components is chosen by BIC on the training windows."""
from sklearn.mixture import GaussianMixture

from .common import SEED

NAME = "gmm"
MAX_COMPONENTS = 5


def fit(X, log=None):
    fits = [GaussianMixture(n, covariance_type="full", random_state=SEED).fit(X)
            for n in range(1, MAX_COMPONENTS + 1)]
    return min(fits, key=lambda m: m.bic(X))


def score(model, X):
    return -model.score_samples(X)  # negative log-likelihood
