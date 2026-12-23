"""Autoencoder in PyTorch (CPU): inputs-12-6-12-inputs. Score = mean squared rebuild error."""
import torch
from torch import nn

from .common import SEED

NAME = "autoencoder"
HIDDEN, MIDDLE = 12, 6
EPOCHS, BATCH, LEARNING_RATE, WEIGHT_DECAY = 200, 256, 0.001, 0.0001

torch.set_num_threads(1)  # small network: one thread is fast and repeatable


def fit(X, log=None):
    """log: a function that receives one line of text per epoch (used for the final model)."""
    torch.manual_seed(SEED)
    order = torch.Generator().manual_seed(SEED)
    data = torch.tensor(X, dtype=torch.float32)
    n = data.shape[1]
    middle = max(1, min(MIDDLE, n - 1))
    net = nn.Sequential(nn.Linear(n, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, middle), nn.ReLU(),
                        nn.Linear(middle, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, n))
    optimizer = torch.optim.Adam(net.parameters(), lr=LEARNING_RATE, weight_decay=WEIGHT_DECAY)
    loss_of = nn.MSELoss()
    for epoch in range(1, EPOCHS + 1):
        total = 0.0
        for batch in torch.randperm(len(data), generator=order).split(BATCH):
            optimizer.zero_grad()
            loss = loss_of(net(data[batch]), data[batch])
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch)
        if log:
            log(f"    epoch {epoch:3d}/{EPOCHS}  train loss {total / len(data):.5f}")
    return net.eval()


def score(model, X):
    data = torch.tensor(X, dtype=torch.float32)
    with torch.no_grad():
        return ((model(data) - data) ** 2).mean(dim=1).numpy().astype(float)
