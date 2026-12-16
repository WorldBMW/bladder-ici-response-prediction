import numpy as np, pandas as pd
from pycombat import Combat
rng = np.random.default_rng(0)
G, N = 50, 20
batch = np.array(["A"]*10 + ["B"]*10)
data = rng.normal(0, 1, (N, G))  # samples x genes
data[10:, :] += 2.0
resp = np.array([0,1]*5 + [0,1]*5)
cb = Combat(mode='p')
try:
    out = cb.fit_transform(data, batch, X=resp.reshape(-1,1))
    print("fit_transform with covariate OK, shape:", out.shape)
    print("A mean before:", data[:10].mean().round(3), "after:", out[:10].mean().round(3))
    print("B mean before:", data[10:].mean().round(3), "after:", out[10:].mean().round(3))
except Exception as e:
    print("with cov ERR:", type(e).__name__, str(e)[:200])
cb2 = Combat(mode='p')
try:
    out2 = cb2.fit_transform(data, batch)
    print("fit_transform no-cov OK, shape:", out2.shape,
          "A:", out2[:10].mean().round(3), "B:", out2[10:].mean().round(3))
except Exception as e:
    print("no-cov ERR:", type(e).__name__, str(e)[:200])
