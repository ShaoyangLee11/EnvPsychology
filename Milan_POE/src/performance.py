import pandas as pd
import numpy as np
from scipy import stats


def describe(x):
    m = x.mean()
    n = x.count()
    sd = x.std(ddof=1)
    h = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n)
    t = pd.DataFrame(dict(n=n, mean=m, sd=sd, median=x.median(), lo=m - h, hi=m + h))
    for j in range(1, 6):
        t[f"n{j}"] = x.eq(j).sum()
        t[f"p{j}"] = t[f"n{j}"] / n
    return t.assign(satisfied=t.p4 + t.p5, dissatisfied=t.p1 + t.p2)


def weighted(p, w):
    if p.isna().any() or w.isna().any() or w.sum() <= 0:
        return np.nan
    return p.dot(w) / w.sum()


def summarize(m, by):
    rows = []
    for name, g in m.groupby(by, sort=False):
        rows.append(
            dict(
                group=name,
                codes=" ".join(g.index),
                k=len(g),
                weight=g.weight.sum(),
                center=g.weight.mean(),
                minimum=g.weight.min(),
                maximum=g.weight.max(),
                performance=weighted(g["mean"], g.weight),
            )
        )
    return pd.DataFrame(rows).set_index("group")


def gap(p, w, target):
    u = w * (target - p).clip(lower=0)
    return pd.DataFrame(
        dict(
            target=target,
            U=u,
            share=u / u.sum() if u.sum() > 0 else np.nan,
            rank_U=u.rank(ascending=False, method="min"),
        )
    ).sort_values("U", ascending=False, kind="stable")
