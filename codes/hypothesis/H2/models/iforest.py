"""Isolation Forest."""
from sklearn.ensemble import IsolationForest

from .common import SEED

NAME = "iforest"
TREES, SAMPLES = 200, 256


def fit(X, log=None):
    return IsolationForest(n_estimators=TREES, max_samples=min(SAMPLES, len(X)), random_state=SEED).fit(X)


def score(model, X):
    return -model.score_samples(X)
