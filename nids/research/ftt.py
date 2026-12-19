"""FT-Transformer for tabular flow features (Gorishniy et al., "Revisiting Deep Learning Models for Tabular Data",
NeurIPS 2021), with a scikit-learn style interface for ``xdataset`` (``fit(X, y)`` / ``predict_proba(X)``).

Each feature is embedded as a token (x_j * w_j + b_j), a [CLS] token is prepended, a pre-norm Transformer encoder
mixes the tokens and the [CLS] output gives the attack logit. Inputs get the same signed log1p + standardisation as
the MLP. Training: AdamW, class-weighted BCE, early stopping on a 10% hold-out of the training data.

PyTorch is imported lazily and is only available on Kaggle (never installed on the Ubuntu host); training runs on
Kaggle only, on the GPU when one is present.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import numpy.typing as npt


def _prep(X: npt.NDArray[Any]) -> npt.NDArray[np.float32]:
    return np.asarray(np.sign(X) * np.log1p(np.abs(X)), dtype=np.float32)


def _build_net(n_features: int, d: int, layers: int, heads: int, dropout: float) -> Any:
    import torch
    from torch import nn

    class FTT(nn.Module):  # type: ignore[misc]
        def __init__(self) -> None:
            super().__init__()
            self.w = nn.Parameter(torch.randn(n_features, d) / d**0.5)
            self.b = nn.Parameter(torch.zeros(n_features, d))
            self.cls = nn.Parameter(torch.randn(1, 1, d) / d**0.5)
            layer = nn.TransformerEncoderLayer(d, heads, dim_feedforward=2 * d, dropout=dropout, batch_first=True,
                                               norm_first=True)
            self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
            self.head = nn.Sequential(nn.LayerNorm(d), nn.ReLU(), nn.Linear(d, 1))

        def forward(self, x: Any) -> Any:
            tok = x.unsqueeze(-1) * self.w + self.b  # (batch, features, d)
            tok = torch.cat([self.cls.expand(x.shape[0], -1, -1), tok], dim=1)
            return self.head(self.enc(tok)[:, 0]).squeeze(-1)

    return FTT()


def _build_mlp(n_features: int, dropout: float) -> Any:
    from torch import nn

    return nn.Sequential(nn.Linear(n_features, 128), nn.ReLU(), nn.Dropout(dropout), nn.Linear(128, 64), nn.ReLU(),
                         nn.Dropout(dropout), nn.Linear(64, 1), nn.Flatten(0))


class FTTransformerClassifier:
    """``arch="ftt"``: FT-Transformer; ``arch="mlp"``: 2-layer MLP (128, 64) with the same training loop."""

    def __init__(self, arch: str = "ftt", d: int = 32, layers: int = 2, heads: int = 4, dropout: float = 0.1, epochs: int = 20,
                 batch_size: int = 2048, lr: float = 1e-3, weight_decay: float = 1e-5, patience: int = 3,
                 random_state: int = 0, device: str | None = None) -> None:
        self.arch, self.d, self.layers, self.heads, self.dropout = arch, d, layers, heads, dropout
        self.epochs, self.batch_size, self.lr, self.weight_decay = epochs, batch_size, lr, weight_decay
        self.patience, self.random_state, self.device = patience, random_state, device
        self.classes_ = np.array([False, True])

    def _scale(self, X: npt.NDArray[Any]) -> npt.NDArray[np.float32]:
        return np.asarray((_prep(X) - self.mu_) / self.sd_, dtype=np.float32)

    def fit(self, X: npt.NDArray[Any], y: npt.NDArray[Any]) -> FTTransformerClassifier:
        import torch

        torch.manual_seed(self.random_state)
        rng = np.random.default_rng(self.random_state)
        P = _prep(X)
        self.mu_, self.sd_ = P.mean(axis=0), P.std(axis=0) + 1e-6
        Xs = (P - self.mu_) / self.sd_
        y = np.asarray(y, dtype=np.float32)
        idx = rng.permutation(len(Xs))
        n_va = max(1, len(Xs) // 10)
        va, tr = idx[:n_va], idx[n_va:]
        dev = torch.device(self.device or ("cuda" if torch.cuda.is_available() else "cpu"))
        self.dev_ = dev
        net = (_build_net(Xs.shape[1], self.d, self.layers, self.heads, self.dropout) if self.arch == "ftt"
               else _build_mlp(Xs.shape[1], self.dropout)).to(dev)
        Xt = torch.from_numpy(np.ascontiguousarray(Xs, dtype=np.float32)).to(dev)
        yt = torch.from_numpy(y).to(dev)
        pos = float(y[tr].mean()) if len(tr) else 0.5
        pos_weight = torch.tensor((1 - pos) / max(pos, 1e-6), device=dev)
        loss_fn = torch.nn.BCEWithLogitsLoss(pos_weight=pos_weight)
        opt = torch.optim.AdamW(net.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        tr_t, va_t = torch.from_numpy(tr).to(dev), torch.from_numpy(va).to(dev)
        best, best_state, bad = float("inf"), None, 0
        for _ in range(self.epochs):
            net.train()
            order = tr_t[torch.randperm(len(tr_t), device=dev)]
            for i in range(0, len(order), self.batch_size):
                b = order[i:i + self.batch_size]
                opt.zero_grad(set_to_none=True)
                loss = loss_fn(net(Xt[b]), yt[b])
                loss.backward()
                opt.step()
            net.eval()
            with torch.no_grad():
                vl = sum(float(loss_fn(net(Xt[va_t[i:i + 8192]]), yt[va_t[i:i + 8192]])) * len(va_t[i:i + 8192])
                         for i in range(0, len(va_t), 8192)) / len(va_t)
            if vl < best - 1e-4:
                best, bad = vl, 0
                best_state = {k: v.detach().clone() for k, v in net.state_dict().items()}
            else:
                bad += 1
                if bad >= self.patience:
                    break
        if best_state is not None:
            net.load_state_dict(best_state)
        self.net_ = net.eval()
        return self

    def predict_proba(self, X: npt.NDArray[Any]) -> npt.NDArray[np.float64]:
        import torch

        Xs = torch.from_numpy(self._scale(X)).to(self.dev_)
        out = []
        with torch.no_grad():
            for i in range(0, len(Xs), 8192):
                out.append(torch.sigmoid(self.net_(Xs[i:i + 8192])).float().cpu().numpy())
        p = np.concatenate(out).astype(np.float64) if out else np.zeros(0)
        return np.asarray(np.c_[1 - p, p], dtype=np.float64)
