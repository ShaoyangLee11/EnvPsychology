from itertools import groupby
import re
import pandas as pd
import numpy as np
from .loader import LABELS, QMAP, CODES


def seconds(t):
    m = re.fullmatch(r"(?:(\d+)分)?(\d+(?:\.\d+)?)秒", str(t).strip())
    return int(m[1] or 0) * 60 + float(m[2]) if m else np.nan


def multi(q):
    return [f"{q}_{i+1}" for i in range(len(LABELS[q]))]


def prepare(raw, threshold):
    ids = raw["序号"]
    dur = raw["所用时间"].map(seconds)
    vals = raw.drop(columns=["序号", "所用时间"])
    x = vals.apply(pd.to_numeric, errors="coerce")
    legal = pd.DataFrame(
        {
            k: x[k].isin([0, 1] if isinstance(k, str) else range(1, len(LABELS[k]) + 1))
            for k in x
        }
    )
    empty = (x[multi(4)].sum(axis=1) == 0) | (x[multi(5)].sum(axis=1) == 0)
    ok = legal.all(axis=1) & ~empty & ids.notna() & ~ids.duplicated(False)
    y = x.loc[ok].rename(columns=QMAP)
    runs = y[CODES].apply(lambda r: max(len(list(g)) for _, g in groupby(r)), axis=1)
    short = dur[ok] < threshold
    same = runs == len(CODES)
    audit = dict(
        raw=len(x),
        valid=len(y),
        duplicate_rows=ids.duplicated(False).sum(),
        missing_id=ids.isna().sum(),
        missing_cells=vals.isna().sum().sum(),
        invalid_cells=(~legal & vals.notna()).sum().sum(),
        empty_multi=empty.sum(),
        time_unknown=dur[ok].isna().sum(),
        min_seconds=dur[ok].min(),
        median_seconds=dur[ok].median(),
        max_seconds=dur[ok].max(),
        same=same.sum(),
        short=short.sum(),
        both=(short & same).sum(),
    )
    return (
        x.rename(columns=QMAP),
        {"全样本": y, "排除同分": y[~same], "排除短时": y[~short]},
        pd.DataFrame([audit]),
        runs.value_counts().sort_index().rename_axis("max_run").reset_index(name="n"),
    )


def counts(d):
    out = []
    for q, opts in LABELS.items():
        if q in (4, 5):
            part = d[multi(q)]
            valid = part.isin([0, 1]).all(axis=1) & (part.sum(axis=1) > 0)
            freq = part[valid].sum().tolist()
        else:
            v = d[QMAP.get(q, q)]
            valid = v.isin(range(1, len(opts) + 1))
            freq = [v.eq(i + 1).sum() for i in range(len(opts))]
        n = valid.sum()
        for label, k in zip(opts, freq):
            out.append((q, label, int(k), n, k / n if n else np.nan))
    return pd.DataFrame(out, columns=["q", "label", "count", "n", "pct"])


def reconcile(x, f):
    t = counts(x).merge(f, on=["q", "label"], how="outer", validate="one_to_one")
    t["match"] = (
        t["count"].eq(t.source_count)
        & t.n.eq(t.source_n)
        & (t.pct - t.source_pct).abs().le(0.00005001)
    )
    return t
