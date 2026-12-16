import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from .loader import CODES
from .performance import gap
from .reliability import alpha
from .ipa import associations, classify


def stability(a, b):
    return spearmanr(a, b).statistic if a.nunique() > 1 and b.nunique() > 1 else np.nan


def compare(groups, base):
    detail = []
    summary = []
    ref = {}
    for label, d in groups.items():
        if len(d) < 2:
            continue
        x = d[CODES]
        m = base[["weight", "类别"]].assign(
            mean=x.mean(), rho=associations(x, d[6]).rho
        )
        t = classify(m)
        t["rank_P"] = t["mean"].rank(method="min")
        for target in (3, 4):
            u = t.join(gap(t["mean"], t.weight, target)).assign(sample=label, n=len(x))
            initial = ref.setdefault(target, u)
            u["delta_P"] = u["mean"] - initial["mean"]
            u["delta_rank"] = u.rank_U - initial.rank_U
            changes = {
                k + "_changes": (u[k] != initial[k]).sum()
                for k in t
                if k.startswith(("expert", "assoc", "tier"))
            }
            order = u[u.U > 0].sort_values("U", ascending=False)
            summary.append(
                dict(
                    sample=label,
                    n=len(x),
                    T=target,
                    Q6=d[6].mean(),
                    P=x.mean().mean(),
                    AHP=(x @ t.weight).mean(),
                    alpha=alpha(x),
                    positive=len(order),
                    top=" ".join(order.index[:3]) or "无",
                    rank_P_rho=stability(t["mean"], initial["mean"]),
                    rank_U_rho=stability(u.U, initial.U),
                    vs_T3=stability(u.U, detail[-1].U) if target == 4 else np.nan,
                    **changes
                )
            )
            detail.append(u)
    return pd.concat(detail), pd.DataFrame(summary)
