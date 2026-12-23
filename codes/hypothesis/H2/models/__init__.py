"""The four H2 models. Each module has NAME, fit(X, log=None) and score(model, X); higher = more abnormal."""
from . import autoencoder, gmm, iforest, ocsvm

MODELS = {m.NAME: m for m in (iforest, ocsvm, gmm, autoencoder)}
