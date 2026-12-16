import warnings
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter
import numpy as np
from .loader import DIMS, GROUPS

R, B, G, OCHRE = "#A94740", "#346581", "#658573", "#A67C40"
INK, GRAY, GRID = "#203640", "#536972", "#E1E8E9"
SHAPES = dict(zip(GROUPS, ["D", "o", "s"]))


def style(log):
    fonts = {f.name for f in fm.fontManager.ttflist}
    font = next(
        (
            f
            for f in [
                "Microsoft YaHei",
                "Noto Sans CJK SC",
                "Source Han Sans SC",
                "SimHei",
                "DengXian",
                "Noto Sans CJK JP",
                "PingFang SC",
                "SimSun",
            ]
            if f in fonts
        ),
        None,
    )
    if not font:
        log["notes"].append("未检测到中文字体，请安装思源黑体后重绘")
        warnings.warn(log["notes"][-1])
    log["font"] = font
    mpl.rcParams.update(
        {
            "font.family": font or "sans-serif",
            "svg.fonttype": "none",
            "svg.hashsalt": "milan",
            "pdf.fonttype": 42,
            "axes.unicode_minus": False,
            "font.size": 11,
            "axes.labelcolor": GRAY,
            "xtick.color": GRAY,
            "ytick.color": INK,
            "text.color": INK,
            "axes.edgecolor": GRID,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.axisbelow": True,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 8,
            "ytick.major.pad": 9,
            "axes.labelpad": 10,
            "legend.frameon": False,
            "figure.dpi": 110,
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
            "savefig.transparent": False,
        }
    )


def canvas(title, sub, h=7, left=0.27, right=0.94):
    fig = plt.figure(figsize=(11.8, h))
    fig.text(0.05, 1 - 0.88 / h, title, fontsize=20, weight="bold")
    fig.text(0.05, 1 - 1.24 / h, sub, fontsize=11, color=GRAY)
    ax = fig.add_axes([left, 1.19 / h, right - left, 1 - 2.86 / h])
    ax.grid(axis="x", color=GRID, linewidth=0.75)
    return fig, ax


def rows(ax, labels):
    ax.set_yticks(range(len(labels)), labels)
    ax.set_ylim(len(labels) - 0.45, -0.55)


def ref(ax):
    for x, color in [(3, GRAY), (4, G)]:
        ax.axvline(x, color=color, ls="--", lw=1)


def points(ax, series, labels, cut=3, limits=(1, 5), ci=None, fmt=".3f"):
    rows(ax, labels)
    ax.set_xlim(limits)
    for i, v in enumerate(series):
        if not np.isfinite(v):
            continue
        color = R if v < cut else B
        if ci is not None:
            lo, hi = ci.iloc[i][["lo", "hi"]]
            if np.isfinite(lo + hi):
                ax.errorbar(
                    v, i, xerr=[[v - lo], [hi - v]], color=color, capsize=4, lw=2
                )
        ax.scatter(v, i, s=70, color=color, edgecolor="white", zorder=4)
        ax.text(
            1.02,
            i,
            format(v, fmt),
            transform=ax.get_yaxis_transform(),
            va="center",
            color=color,
            weight="bold",
        )


def labelpoints(ax, pts, hline=None):
    # Fixed-size labels, tested against all markers and prior labels in display coordinates.
    ax.figure.canvas.draw()
    scale = ax.figure.dpi / 72
    xy = np.array([ax.transData.transform(p[:2]) / scale for p in pts])
    x0, y0, x1, y1 = ax.bbox.extents / scale
    used = []
    for (x, y, code), (px, py) in zip(pts, xy):
        candidates = []
        for dx in (0, 21, -21, 36, -36, 50, -50):
            for dy in (0, 14, -14, 25, -25, 36, -36, 49, -49, 62, -62):
                a, b = px + dx, py + dy
                if not (x0 + 14 < a < x1 - 14 and y0 + 8 < b < y1 - 8):
                    continue
                if (
                    hline is not None
                    and abs(b - ax.transData.transform((0, hline))[1] / scale) < 8
                ):
                    continue
                if any(abs(a - u) < 32 and abs(b - v) < 16 for u, v in used):
                    continue
                if np.any((abs(xy[:, 0] - a) < 19) & (abs(xy[:, 1] - b) < 12)):
                    continue
                candidates.append((dx * dx + dy * dy, dx, dy))
        if not candidates:
            raise RuntimeError("标签空间不足 " + code)
        dist, dx, dy = min(candidates)
        used.append((px + dx, py + dy))
        ax.annotate(
            code,
            (x, y),
            (dx, dy),
            textcoords="offset points",
            fontsize=9.5,
            ha="center",
            va="center",
            bbox=dict(boxstyle="round,pad=.08", fc="white", ec="none", alpha=0.90),
            arrowprops=(
                dict(arrowstyle="-", lw=0.6, color=GRAY, shrinkB=5)
                if dist > 460
                else None
            ),
            zorder=6,
        )


def legend(fig):
    fig.legend(
        handles=[
            Line2D([], [], marker=s, ls="", label=g, color=INK, ms=7)
            for g, s in SHAPES.items()
        ],
        loc="lower right",
        bbox_to_anchor=(0.96, 0.012),
        ncol=3,
        fontsize=9,
        handletextpad=0.3,
    )


def ipa_plot(ax, m, kind, cut, v):
    tier = kind == "tier"
    low, high = min(2.8, m["mean"].min() - 0.12), max(4.1, m["mean"].max() + 0.12)
    if tier:
        bottom, top = -0.5, 2.5
    elif kind == "rho":
        bottom, top = min(0, m.rho.min() - 0.05), max(0.72, m.rho.max() + 0.06)
    else:
        bottom, top = 0, max(0.125, m.weight.max() + 0.01)
    ax.set(
        xlim=(low, high), ylim=(bottom, top), xlabel="题项均值 P（1–5 分，局部放大）"
    )
    ax.grid(False)
    if tier:
        ax.set_yticks([2, 1, 0], GROUPS)
        for y in [0.5, 1.5]:
            ax.axhline(y, color="white", lw=3)
        for y in range(3):
            for x, width, color in [
                (low, cut - low, R if y else OCHRE),
                (cut, high - cut, G if y else B),
            ]:
                ax.add_patch(
                    Rectangle((x, y - 0.5), width, 1, color=color, alpha=0.09, lw=0)
                )
    else:
        ax.set_ylabel(
            "与总体满意度 Q6 的 Spearman ρ" if kind == "rho" else "全局权重 w"
        )
        if kind == "weight":
            ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        for x, y, w, h, color in [
            (low, v, cut - low, top - v, R),
            (cut, v, high - cut, top - v, G),
            (low, bottom, cut - low, v - bottom, OCHRE),
            (cut, bottom, high - cut, v - bottom, B),
        ]:
            ax.add_patch(Rectangle((x, y), w, h, color=color, alpha=0.08, lw=0))
        ax.axhline(v, color=INK, lw=1, ls="--")
    for z, col in [(3, GRAY), (m["mean"].mean(), OCHRE), (4, G)]:
        ax.axvline(
            z,
            color=INK if z == cut else col,
            lw=1.3 if z == cut else 1,
            ls="--" if z == cut else ":",
        )
    pts = []
    for c, row in m.iterrows():
        g = row.类别
        x = row["mean"]
        y = 2 - GROUPS.index(g) if tier else row[kind]
        if tier:
            peers = m[m.类别 == g].sort_values("mean")
            if len(peers) > 1:
                y += [0, 0.20, -0.20, 0.31, -0.31][peers.index.get_loc(c) % 5]
        if not np.isfinite(y):
            continue
        above = y > 0.5 if tier else y >= v
        color = (R if above else OCHRE) if x < cut else (G if above else B)
        ax.scatter(
            x,
            y,
            marker=SHAPES.get(g, "o"),
            color=color,
            s=62,
            edgecolor="white",
            lw=1,
            zorder=5,
        )
        pts.append((x, y, c))
    labelpoints(ax, pts, None if tier else v)
    if "未知" not in m.类别.values:
        legend(ax.figure)


def render(t, out, log):
    if "items" not in t:
        return []
    style(log)
    figs = []
    m = t["items"]
    n = int(m.n.iloc[0])
    tag = f"n = {n}    /    "
    labels = [f"{c}   {r.indicator}" for c, r in m.iterrows()]
    avg = m["mean"].mean()

    def chart(num, slug, title, sub, source, *args):
        nonlocal fig
        fig, ax = canvas(title, tag + sub, *args)
        figs.append(dict(file=f"{num:02}_{slug}", title=title, source=source))
        return ax

    def save():
        for ext in ["svg", "pdf", "png"]:
            fig.savefig(
                out / "figures" / ext / (figs[-1]["file"] + "." + ext),
                dpi=max(300, log["config"]["dpi"]),
                bbox_inches="tight",
                pad_inches=0.23,
                metadata=(
                    {"Date": None}
                    if ext == "svg"
                    else {"CreationDate": None} if ext == "pdf" else None
                ),
            )
        plt.close(fig)

    fig = None
    for i, title in enumerate(
        ["受访者身份", "专业分布", "使用频率", "使用时段", "使用目的"], 1
    ):
        d = t["sample"].query("q==@i")
        ax = chart(
            i,
            "sample_Q" + str(i),
            title,
            f"Q{i}    /    "
            + ("单选" if i < 4 else "多选，分母为有效受访者，合计可超过 100%"),
            "sample",
            5.9,
            0.24,
            0.84,
        )
        rows(ax, d.label)
        ax.barh(
            range(len(d)),
            d.pct,
            color=[B if v == d.pct.max() else "#94AFBB" for v in d.pct],
            height=0.49,
        )
        ax.set(xlim=(0, 1), xlabel="占有效受访者比例")
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        for j, (_, r) in enumerate(d.iterrows()):
            ax.text(
                r.pct + 0.016,
                j,
                f"{r['count']:.0f} 人   {r.pct:.1%}",
                va="center",
                fontsize=10,
            )
        save()
    ax = chart(
        6,
        "likert",
        "五级评价分布",
        "中性选项沿零线对半展开，左右分别为不同意和同意    /    右列为 4–5 分比例",
        "items",
        9.1,
        0.27,
        0.88,
    )
    rows(ax, labels)
    left = -(m.p1 + m.p2 + m.p3 / 2) * 100
    colors = [R, "#D78C76", "#D9DFDC", "#88A99A", "#386B62"]
    for i, color in enumerate(colors, 1):
        width = m[f"p{i}"] * 100
        ax.barh(range(len(m)), width, left=left, color=color, height=0.68)
        left += width
    for j, v in enumerate(m.satisfied):
        ax.text(
            1.03,
            j,
            f"{v:.1%}",
            va="center",
            transform=ax.get_yaxis_transform(),
            color=G,
            weight="bold",
        )
    ax.set(xlim=(-max(55, (m.p1 + m.p2 + m.p3 / 2).max() * 100), 100))
    ax.axvline(0, color="white", lw=1.3)
    ax.xaxis.set_major_formatter(lambda x, pos: f"{abs(x):.0f}%")
    fig.legend(
        handles=[
            Patch(color=c, label=s)
            for c, s in zip(colors, "非常不同意 不同意 一般 同意 非常同意".split())
        ],
        ncol=5,
        loc="lower right",
        bbox_to_anchor=(0.96, 0.009),
        fontsize=9,
    )
    save()
    base = "虚线为 3 分中性与 4 分建议目标"
    ax = chart(
        7,
        "forest",
        "各项绩效与估计区间",
        "横线为均值的 95% t 区间    /    " + base + "    /    红色低于总体题均值",
        "items",
        9.2,
        0.27,
        0.88,
    )
    points(ax, m["mean"], labels, avg, ci=m)
    ref(ax)
    ax.set_xlabel("题项均值（分）")
    save()
    if "dimensions" in t:
        s = t["dimensions"]
        ax = chart(
            8,
            "dimensions",
            "五个维度的加权绩效",
            "维度内按全局权重归一    /    " + base + "    /    红色低于总体题均值",
            "dimensions",
            6,
            0.26,
            0.88,
        )
        points(ax, s.performance, [k + "  " + DIMS[k] for k in s.index], avg)
        ref(ax)
        ax.set_xlabel("加权绩效（分）")
        save()
    if "clusters" in t:
        ax = chart(
            9,
            "weights",
            "全局权重的三组分布",
            "沿用原分类，竖线为组中心    /    点位上下错排仅为区分编号",
            "cluster_check + clusters",
            6.6,
            0.16,
            0.94,
        )
        ax.set(
            xlim=(0, max(0.125, m.weight.max() + 0.01)),
            ylim=(-0.5, 2.5),
            yticks=[2, 1, 0],
            yticklabels=GROUPS,
            xlabel="AHP 全局权重",
        )
        ax.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        pts = []
        for i, g in enumerate(GROUPS):
            a = m[m.类别 == g].sort_values("weight")
            ax.vlines(a.weight.mean(), 1.6 - i, 2.4 - i, color=OCHRE, lw=1.6, ls="--")
            for j, (c, r) in enumerate(a.iterrows()):
                y = 2 - i + [0, 0.23, -0.23, 0.1, -0.1][j % 5]
                ax.scatter(r.weight, y, s=70, marker=SHAPES[g], color=B, zorder=4)
                pts.append((r.weight, y, c))
        labelpoints(ax, pts)
        legend(fig)
        save()
    for num, kind, cut, name in [
        (10, "weight", 3, "专家权重"),
        (11, "weight", avg, "专家权重"),
        (12, "tier", avg, "聚类六区域"),
        (13, "rho", 3, "关联"),
        (14, "rho", avg, "关联"),
    ]:
        if kind == "tier" and "clusters" not in t:
            continue
        if kind != "tier" and not m[kind].notna().all():
            continue
        v = m.rho.mean() if kind == "rho" else 1 / len(m)
        desc = (
            "组内纵向错排"
            if kind == "tier"
            else (f"ρ 均值 {v:.3f}" if kind == "rho" else f"等权线 {v:.2%}")
        )
        ax = chart(
            num,
            kind,
            name + " IPA   /   " + ("中性基准" if cut == 3 else "相对基准"),
            f"分界 P = {cut:.3f}    /    {desc}    /    竖线从左到右为中性 3、均值 {avg:.3f}、目标 4",
            "ipa + items",
            8,
            0.15,
            0.95,
        )
        ipa_plot(ax, m, kind, cut, v)
        save()
    if "gap4" in t:
        g = t["gap4"]
        ax = chart(
            15,
            "priority",
            "距 4 分目标的加权缺口",
            "缺口 = 全局权重 × 正向短差    /    右列为缺口值与贡献占比，砖红标出前三项",
            "gap4",
            9,
            0.27,
            0.79,
        )
        rows(ax, [c + "   " + r.indicator for c, r in g.iterrows()])
        ax.barh(
            range(len(g)),
            g.U,
            color=[R if i <= 3 else B for i in g.rank_U],
            height=0.56,
        )
        ax.set(xlabel="加权缺口 U（分）")
        for j, (_, r) in enumerate(g.iterrows()):
            ax.text(
                1.025,
                j,
                f"{r.U:.4f}     {r.share:.1%}",
                transform=ax.get_yaxis_transform(),
                va="center",
                color=R if j < 3 else INK,
            )
        save()
    ax = chart(
        16,
        "pearson",
        "指标间的线性相关",
        "格内为 Pearson r，省略对称上三角    /    五级有序变量近似连续处理",
        "pearson",
        11.6,
        0.095,
        0.88,
    )
    ax.grid(False)
    cm = LinearSegmentedColormap.from_list("poe", [R, "#F9F8F4", B])
    a = t["pearson"].values
    im = ax.imshow(
        np.ma.array(a, mask=np.triu(np.ones_like(a), 1)), vmin=-1, vmax=1, cmap=cm
    )
    ax.set(
        xticks=range(len(m)),
        xticklabels=m.index,
        yticks=range(len(m)),
        yticklabels=m.index,
    )
    for i, j in zip(*np.tril_indices(len(m))):
        ax.text(
            j,
            i,
            f"{a[i,j]:.2f}",
            ha="center",
            va="center",
            color="white" if abs(a[i, j]) > 0.60 else INK,
            fontsize=9,
        )
    fig.colorbar(im, cax=fig.add_axes([0.915, 0.22, 0.015, 0.53]), label="Pearson r")
    save()
    s = t["reliability"]
    ax = chart(
        17,
        "alpha",
        "内部一致性与重抽样区间",
        "横线为受访者 bootstrap 95% 区间    /    0.70 仅作经验参考",
        "reliability",
        6.5,
        0.26,
        0.88,
    )
    points(
        ax,
        s.alpha,
        [k + "  " + DIMS.get(k, "全部题项") for k in s.index],
        0.7,
        (min(0, s.lo.min()), 1),
        s,
    )
    ax.axvline(0.7, ls="--", color=OCHRE)
    ax.set_xlabel("Cronbach α")
    save()
    a = t["citc"].pivot(index="code", columns="group", values="CITC")
    ax = chart(
        18,
        "citc",
        "校正题总相关",
        "实心为整体，空心为维度内    /    虚线 0.30 为经验参考，右列为整体值",
        "citc",
        9,
        0.27,
        0.88,
    )
    points(ax, a.整体, labels, 0.3, (min(0, a.min().min()), 1))
    ax.scatter(
        a.drop(columns="整体").max(axis=1),
        range(len(a)),
        s=46,
        edgecolor=OCHRE,
        facecolor="none",
        lw=1.6,
        zorder=5,
    )
    ax.axvline(0.3, ls="--", color=OCHRE)
    ax.set_xlabel("CITC（Pearson r）")
    save()
    if "sensitivity" in t:
        s = t["sensitivity"].query("target==4").rename_axis("code").reset_index()
        a = s.pivot(index="code", columns="sample", values="mean")
        ax = chart(
            19,
            "screening",
            "样本筛选前后的题项均值",
            "横线连接三组估计的极值    /    横轴局部放大，右列为最大组间差（分）",
            "sensitivity",
            9.4,
            0.27,
            0.88,
        )
        rows(ax, labels)
        idx = np.arange(len(a))
        ax.hlines(idx, a.min(axis=1), a.max(axis=1), color="#9BADB4", lw=2)
        for k, color, marker in zip(
            s["sample"].unique(), [B, R, OCHRE], ["o", "D", "|"]
        ):
            ax.scatter(
                a[k],
                idx,
                marker=marker,
                color=color,
                s=130 if marker == "|" else (35 if marker == "D" else 56),
                zorder=5,
                label=f"{k}  n={s.loc[s['sample']==k,'n'].iloc[0]}",
            )
        for j, v in enumerate(a.max(axis=1) - a.min(axis=1)):
            ax.text(
                1.025, j, f"{v:.3f}", va="center", transform=ax.get_yaxis_transform()
            )
        ax.set_xlabel("题项均值（1–5 分）")
        fig.legend(loc="lower right", bbox_to_anchor=(0.95, 0.01), ncol=3, fontsize=9)
        save()
    return figs
