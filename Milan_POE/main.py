from pathlib import Path
import argparse
import json
import hashlib
import platform
import os
from datetime import datetime
import yaml
import pandas as pd
import numpy as np
from src import loader as L
from src.preprocessing import prepare, reconcile, counts
from src.performance import describe, summarize, gap
from src.reliability import consistency, suitability
from src.ipa import associations, classify
from src.sensitivity import compare
from src.review import review

ROOT = Path(__file__).resolve().parent


def compute(paths, cfg, log):
    tables = {}
    notes = log["notes"]
    codes = L.CODES
    w = L.weights(paths["ahp"]) if paths["ahp"] else None
    if w is not None:
        tables["weights"] = w
        log["weight_sum"] = w.weight.sum()
        log["weight_source"] = "团队已确认的 SPSS 全局权重，所有样本情景固定使用"
    else:
        notes.append("缺少AHP，跳过依赖权重的分析")
    cluster = None
    if paths["cluster"]:
        table = pd.read_csv(paths["cluster"]).set_index("编号")
        cluster = L.clusters(
            paths["cluster"],
            (
                w
                if w is not None
                else table.rename(
                    columns={"综合权重": "weight", "二级指标": "indicator"}
                )
            ),
        )
        tables["cluster_check"] = cluster
    else:
        notes.append("缺少聚类明细，不推断类别")
    if not paths["slides"]:
        notes.append("当前路径缺课件，方法沿用任务书")
    if not paths["raw"]:
        notes.append("缺少逐人问卷，无法计算绩效和相关")
        if paths["freq"]:
            tables["source_counts"] = L.frequencies(paths["freq"])
        return tables
    raw, text, shape = L.questionnaire(paths["raw"])
    log["shape"] = shape
    x, groups, tables["audit"], tables["runs"] = prepare(raw, cfg["short_seconds"])
    if paths["freq"]:
        check = reconcile(x, L.frequencies(paths["freq"]))
        tables["frequency_check"] = check
        log["mismatches"] = int((~check.match).sum())
        if log["mismatches"]:
            notes.append("汇总表存在差异，见 frequency_check，仍用原始答卷")
    else:
        notes.append("缺少汇总表，未完成频数比对")
    d = groups["全样本"]
    if len(d) < 3:
        notes.append("合法样本不足")
        return tables
    X = d[codes]
    tables["sample"] = counts(d).query("q<=5")
    tables["ratings"] = describe(d[[6, *codes]].rename(columns={6: "Q6"}))
    draws = np.random.default_rng(cfg["seed"]).integers(
        len(X), size=(cfg["bootstrap"], len(X))
    )
    dim = pd.Series(["B" + c[1] for c in codes], index=codes)
    tables["reliability"], tables["citc"] = consistency(X, dim, draws)
    tables["factorability"], msa, tables["pearson"] = suitability(X)
    tables["association"] = associations(X, d[6], draws)
    m = (
        tables["ratings"]
        .loc[codes]
        .join([dim.rename("dimension"), msa, tables["association"].drop(columns="n")])
    )
    m["indicator"] = (
        w.indicator
        if w is not None
        else (cluster.二级指标 if cluster is not None else codes)
    )
    tables["review"], tables["review_template"] = review(text, m.indicator)
    m["类别"] = cluster.类别 if cluster is not None else "未知"
    m["weight"] = w.weight if w is not None else np.nan
    tables["items"] = m
    tables["ipa"] = classify(m)
    scores = pd.DataFrame({"Q6": d[6], "等权": X.mean(axis=1)})
    if w is not None:
        scores["AHP"] = X @ w.weight
        tables["criterion"] = associations(scores[["AHP"]], d[6], draws).drop(
            columns="bh_q"
        )
        tables["dimensions"] = summarize(m, "dimension")
        if cluster is not None:
            tables["clusters"] = summarize(m, "类别").loc[L.GROUPS]
        for target in [3, 4]:
            tables[f"gap{target}"] = gap(m["mean"], w.weight, target).join(
                m[["indicator", "weight", "mean"]]
            )
        tables["sensitivity"], tables["stability"] = compare(groups, m)
    tables["scores"] = scores.agg(["count", "mean", "std", "median"]).T.rename_axis(
        "measure"
    )
    return tables


def run(root, out):
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf8"))
    paths = L.locate(root, cfg["files"])
    for folder in [
        "tables",
        "reports",
        "logs",
        "figures/svg",
        "figures/png",
        "figures/pdf",
    ]:
        (out / folder).mkdir(parents=True, exist_ok=True)
    log = dict(
        start=datetime.now().astimezone().isoformat(),
        python=platform.python_version(),
        config=cfg,
        notes=[],
        sha256={
            k: hashlib.sha256(v.read_bytes()).hexdigest() if v else None
            for k, v in paths.items()
        },
    )

    def record():
        (out / "logs/run.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2, default=str), encoding="utf8"
        )

    record()
    try:
        t = compute(paths, cfg, log)
        for key, table in t.items():
            if not isinstance(table.index, pd.RangeIndex):
                table = table.rename_axis(table.index.name or "code").reset_index()
            table.to_csv(
                out / "tables" / f"{key}.csv",
                index=False,
                encoding="utf-8-sig",
                na_rep="NA",
            )
        os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".mplcache"))
        from src.visualization import render
        from src.reporting import report

        figs = render(t, out, log)
        report(t, out, log, figs)
        log.update(
            end=datetime.now().astimezone().isoformat(), tables=list(t), figures=figs
        )
        print(f"{len(t)} tables, {len(figs)} figures", out)
    except Exception as exc:
        log["failure"] = type(exc).__name__
        raise
    finally:
        record()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=ROOT.parent)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    run(args.data_dir.resolve(), args.output_dir.resolve())
