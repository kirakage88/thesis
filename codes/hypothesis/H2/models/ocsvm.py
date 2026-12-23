"""One-Class SVM."""
from sklearn.svm import OneClassSVM

NAME = "ocsvm"
NU, GAMMA = 0.05, "scale"


def fit(X, log=None):
    return OneClassSVM(kernel="rbf", gamma=GAMMA, nu=NU).fit(X)


def score(model, X):
    return -model.decision_function(X)
