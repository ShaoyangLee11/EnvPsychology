import numpy as np
import pandas as pd
from scipy import stats
from .reliability import interval


def rho_boot(x, y, draws):
    a, b = [stats.rankdata(v[draws], axis=1) for v in (x, y)]
    a -= a.mean(1, keepdims=True)
    b -= b.mean(1, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        return interval((a * b).sum(1) / np.sqrt((a * a).sum(1) * (b * b).sum(1)))


def associations(x, y, draws=None):
    out = []
    for code in x:
        v = x[code].to_numpy()
        u = y.to_numpy()
        r, p = (
            stats.spearmanr(v, u)
            if np.ptp(v) and np.ptp(u) and len(v) > 2
            else (np.nan, np.nan)
        )
        ci = (
            rho_boot(v, u, draws)
            if draws is not None and np.isfinite(r)
            else (np.nan, np.nan, 0)
        )
        out.append([code, len(v), r, p, *ci, "常量或样本不足" if np.isnan(r) else ""])
    t = pd.DataFrame(
        out, columns="code n rho p rho_lo rho_hi valid_boot reason".split()
    ).set_index("code")
    # Keep the planned family size even if one test is undefined.
    t["bh_q"] = stats.false_discovery_control(t.p.fillna(1), method="bh")
    t.loc[t.p.isna(), "bh_q"] = np.nan
    return t


def quadrant(p, y, h, v):
    if not np.isfinite([p, y, h, v]).all():
        return "不可判定"
    return ("高" if y >= v else "低") + "轴值·" + ("高绩效" if p >= h else "低绩效")


def classify(m):
    t = m[["mean", "weight", "类别", "rho"]].copy()
    t["w_cut"] = 1 / len(t)
    t["rho_cut"] = t.rho.mean(skipna=False)
    for suffix, h in [("3", 3), ("rel", t["mean"].mean())]:
        t["cut_" + suffix] = h
        for name, v, cut in [
            ("expert", "weight", "w_cut"),
            ("assoc", "rho", "rho_cut"),
        ]:
            t[name + "_" + suffix] = [
                quadrant(p, y, h, z).replace(
                    "轴值", "权重" if name == "expert" else "关联"
                )
                for p, y, z in zip(t["mean"], t[v], t[cut])
            ]
        t["tier_" + suffix] = (
            t.类别 + "·" + np.where(t["mean"] >= h, "高绩效", "低绩效")
        )
    return t
