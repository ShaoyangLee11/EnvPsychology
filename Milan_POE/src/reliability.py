import numpy as np
import pandas as pd
from scipy import stats


def alpha_batch(a):
    # Last two axes are respondents and items.
    n, k = a.shape[-2:]
    if n < 2 or k < 2:
        return np.full(a.shape[:-2], np.nan)
    total = a.sum(-1).var(-1, ddof=1)
    parts = a.var(-2, ddof=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(
            (total > 0) & (parts.min(-1) > 0),
            k / (k - 1) * (1 - parts.sum(-1) / total),
            np.nan,
        )


def alpha(x):
    return float(alpha_batch(pd.DataFrame(x).dropna().to_numpy(float)))


def pearson(a, b):
    return (
        stats.pearsonr(a, b).statistic
        if len(a) > 1 and np.ptp(a) and np.ptp(b)
        else np.nan
    )


def interval(samples):
    good = samples[np.isfinite(samples)]
    if len(good) < max(2, 0.8 * len(samples)):
        return np.nan, np.nan, len(good)
    return *np.quantile(good, [0.025, 0.975]), len(good)


def consistency(x, dimensions, draws):
    summary = []
    detail = []
    for group in ["整体", *dimensions.unique()]:
        g = x if group == "整体" else x.loc[:, dimensions == group]
        a = g.to_numpy(float)
        n, k = a.shape
        estimate = alpha(g)
        lo, hi, valid = interval(alpha_batch(a[draws]))
        pair = pearson(*a.T) if k == 2 else np.nan
        reason = (
            "样本不足、常量项或总分无变异"
            if not np.isfinite(estimate)
            else ("有效重抽不足" if not np.isfinite(lo) else "")
        )
        summary.append([group, n, k, estimate, lo, hi, valid, pair, reason])
        for code in g:
            rest = g.drop(columns=code)
            citc = pearson(g[code].values, rest.sum(axis=1).values)
            deleted = alpha(rest)
            note = (
                "删题后仅一项"
                if k == 2
                else ("删题量表退化" if np.isnan(deleted) else "")
            )
            if np.isnan(citc):
                note += " CITC无变异或样本不足"
            detail.append([group, code, citc, deleted, note])
    return pd.DataFrame(
        summary, columns="group n k alpha lo hi valid_boot pair_r reason".split()
    ).set_index("group"), pd.DataFrame(
        detail, columns="group code CITC alpha_deleted reason".split()
    )


def suitability(x):
    x = x.dropna()
    n, k = x.shape
    r = x.corr()
    info = dict(
        n=n, k=k, KMO=np.nan, chi2=np.nan, df=k * (k - 1) // 2, p=np.nan, reason=""
    )
    item = pd.Series(np.nan, index=x.columns, name="MSA")
    if n <= k or x.nunique().min() < 2:
        info["reason"] = "样本不足或常量项"
    elif np.linalg.matrix_rank(r) < k or np.linalg.slogdet(r)[0] <= 0:
        info["reason"] = "相关矩阵奇异或非正定"
    else:
        inv = np.linalg.inv(r)
        d = np.sqrt(inv.diagonal())
        partial = -inv / np.outer(d, d)
        corr = r.to_numpy(copy=True)
        for arr in (corr, partial):
            np.fill_diagonal(arr, 0)
        a, b = (corr**2).sum(0), (partial**2).sum(0)
        den = a + b
        item[:] = np.divide(a, den, out=np.full_like(a, np.nan), where=den > 0)
        chi = -(n - 1 - (2 * k + 5) / 6) * np.linalg.slogdet(r)[1]
        info.update(
            KMO=a.sum() / den.sum() if den.sum() else np.nan,
            chi2=chi,
            p=stats.chi2.sf(chi, info["df"]),
        )
        if (den == 0).any():
            info["reason"] = "部分或全部相关平方和为零"
    return pd.DataFrame([info]), item, r
