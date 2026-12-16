import re
import pandas as pd
import numpy as np

DIMS = dict(
    zip(
        ["B1", "B2", "B3", "B4", "B5"],
        "空间组织与可达性 学习功能与行为适配 室内环境舒适性 设施资源与服务支持 安全保障".split(),
    )
)
CODES = [f"C{i}{j}" for i, n in enumerate([4, 4, 4, 3, 2], 1) for j in range(1, n + 1)]
QMAP = dict(enumerate(CODES, 7))
GROUPS = ["高权重", "中权重", "较低权重"]
OPTIONS = {
    1: "本科生 硕士研究生 博士研究生 其他",
    2: "建筑学 工业设计 电气工程及其自动化 材料科学与工程 智能制造工程 其他",
    3: "几乎每天 每周3—5次 每周1—2次 每月几次 偶尔使用",
    4: "上午 中午 下午 晚上 不固定",
    5: "个人阅读、复习 书写及完成作业 电脑学习 小组讨论与交流 临时休息或短暂停留 其他",
}
LABELS = {
    i: OPTIONS.get(i, "非常不同意 不同意 一般 同意 非常同意").split()
    for i in range(1, 24)
}


def locate(root, files):
    return {
        k: next(
            (
                d / n
                for d in [
                    root,
                    root / "Stats",
                    root.parent if root.name == "Stats" else root,
                ]
                if (d / n).is_file()
            ),
            None,
        )
        for k, n in files.items()
    }


def columns(headers):
    out = {}
    for h in headers:
        m = re.match(r"^\s*(\d+)、", str(h))
        if not m:
            continue
        q = key = int(m[1])
        if q in (4, 5):
            opt = re.search(r"[(（]([^()（）]+)[)）]$", h)
            if not opt:
                raise ValueError("多选项无法识别")
            key = f"{q}_{LABELS[q].index(opt[1])+1}"
        if key in out:
            raise ValueError("重复题号或选项")
        out[key] = h
    expected = {i for i in LABELS if i not in (4, 5)} | {
        f"{q}_{j+1}" for q in (4, 5) for j in range(len(LABELS[q]))
    }
    if set(out) != expected:
        raise ValueError("题号或选项不匹配")
    return out


def questionnaire(path):
    raw = pd.read_excel(path, "Sheet1", header=None)
    cols = columns(raw.iloc[0])
    raw = raw.iloc[1:].set_axis(list(raw.iloc[0]), axis=1)
    d = raw[["序号", "所用时间", *cols.values()]].rename(
        columns={v: k for k, v in cols.items()}
    )
    return d, {c: cols[q].split("、", 1)[1] for q, c in QMAP.items()}, raw.shape


def frequencies(path):
    rows = []
    totals = {}
    for a, b, c in pd.read_excel(path, "sheet1", header=None).itertuples(
        index=False, name=None
    ):
        m = re.match(r"第(\d+)题", str(a))
        if m:
            q = int(m[1])
            continue
        if pd.isna(a) or a == "选项":
            continue
        if a == "本题有效填写人次":
            totals[q] = int(b)
            continue
        rows.append(
            (
                q,
                a.split("[")[0].strip(),
                int(b),
                float(str(c).rstrip("%")) / (100 if "%" in str(c) else 1),
            )
        )
    f = pd.DataFrame(rows, columns=["q", "label", "source_count", "source_pct"])
    f["source_n"] = f.q.map(totals)
    return f


def weights(path):
    a = pd.read_excel(path, "SPSS").set_index("code", verify_integrity=True)
    if (
        set(a.index) != set(CODES)
        or not (a.weight > 0).all()
        or abs(a.weight.sum() - 1) > 1e-6
    ):
        raise ValueError("AHP 编号或权重有误")
    return a.loc[CODES]


def clusters(path, a):
    g = pd.read_csv(path, encoding="utf-8-sig").set_index("编号", verify_integrity=True)
    if set(g.index) != set(a.index) or g.类别.value_counts().to_dict() != dict(
        zip(GROUPS, [1, 7, 9])
    ):
        raise ValueError("聚类成员异常")
    g = g.loc[a.index]
    center = a.weight.groupby(g.类别).transform("mean")
    if not g.二级指标.eq(a.indicator).all():
        raise ValueError("聚类名称不匹配")
    for actual, expected in [
        (g.综合权重, a.weight),
        (g.聚类中心, center),
        (g.与中心的距离, (a.weight - center).abs()),
        (g.排名, a.weight.rank(ascending=False)),
    ]:
        if not np.allclose(actual, expected, rtol=0, atol=1.01e-6):
            raise ValueError(f"聚类核验未通过 {actual.name}")
    return g
