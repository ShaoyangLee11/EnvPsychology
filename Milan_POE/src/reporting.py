from .loader import DIMS, CODES
import pandas as pd


def show(df, dec=3):
    df = df.rename_axis(
        {"group": "分组", "sample": "样本", "code": "编号", "measure": "口径"}.get(
            df.index.name, df.index.name
        )
    ).copy()
    for key in ["人数", "题数", "n", "名次"]:
        if key in df:
            df[key] = df[key].astype(int)
    for col in df.select_dtypes(include="float"):
        df[col] = df[col].map(lambda v: f"{v:.{dec}f}" if pd.notna(v) else "NA")
    return df.to_markdown(disable_numparse=True)


def codes(index):
    return "、".join(index) or "无"


def report(t, out, log, figs):
    folder = out / "reports"

    def write(name, lines):
        import markdown

        text = "\n\n".join(lines) + "\n"
        (folder / (name + ".md")).write_text(text, encoding="utf8")
        html = markdown.markdown(text, extensions=["tables", "toc"]).replace(
            "design_handoff.md", "design_handoff.html"
        )
        page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>米兰楼 · 使用后评价</title><style>
  body{margin:0 auto;padding:4vw;max-width:1060px;font:17px/1.85 "Microsoft YaHei",sans-serif;color:#203640}
  nav{border-bottom:2px solid #a94740;padding-bottom:12px;letter-spacing:.08em;font-size:14px}
  a{color:#346581;text-underline-offset:4px}h1{line-height:1.4}h2{border-top:1px solid #cddada;padding-top:1em;margin-top:2em}
  strong,h3{color:#a94740}table{width:100%;font-size:15px;border-collapse:collapse;display:block;overflow:auto}
  td,th{padding:.45em .75em;border-bottom:1px solid #d8e2e4;white-space:nowrap}th{background:#edf2f3}
  img{display:block;width:100%;height:auto;margin:36px 0;border:1px solid #e5ecee}
  @media print{nav{display:none}h2,h3{break-after:avoid}img,table{break-inside:avoid}body{font-size:11pt}}
  </style><nav>MILAN　/　POE　　 <a href="analysis_report.html">研究报告</a>　　 <a href="design_handoff.html">设计交接</a></nav>"""
        (folder / (name + ".html")).write_text(page + html + "</html>", encoding="utf8")

    def images(*nums):
        return "\n\n".join(
            f"![{f['title']}](../figures/png/{f['file']}.png)"
            for f in figs
            if int(f["file"][:2]) in nums
        )

    notes = ["> " + n for n in log["notes"]]
    title = "# 米兰楼室内公共自习空间使用后评价"
    if "items" not in t:
        write("analysis_report", [title, *notes, "可用表格见 tables。"])
        return
    cfg = log["config"]
    m = t["items"]
    a = t["audit"].iloc[0]
    r = t["review"]
    ipa = t["ipa"]
    avg = m["mean"].mean()
    s = t["scores"]
    alpha = t["reliability"]
    k = t["factorability"].iloc[0]
    lead = [
        title,
        "西安交通大学创新港 · 环境心理学课程研究  |  结论仅适用于本次受访者对室内公共自习空间的评价。",
        *notes,
    ]

    def top(q):
        f = t["sample"].query("q==@q").nlargest(1, "count").iloc[0]
        return f"{f.label} {f['count']} 人（{f.pct:.1%}）"

    body = [
        "## 6.6　从建筑指标到问卷",
        f"依据课件第 36、44–46、49–52 页的 AHP 评价流程、分层案例、问卷审查和设计反馈思路。下列章节按本项目组织。{len(r)} 个指标对应 {r.question.nunique()} 道正向题，映射覆盖率 {r.question.nunique()/len(CODES):.0%}。每项只有一道复合题，覆盖率仅描述对应关系。",
        "例如 Q14 同时询问高峰等待和长期闲置。两者可能出现在不同时间或座型，仅凭总分无法判断应当增加座位还是改善周转。Q22、Q23 反映受访者感知，不能据此确认消防或无障碍合规。",
        "仅完成[逐题回顾](../tables/review.csv)。现有问卷材料未附题项与指标的相关性评审记录及试调查记录，故不计算 CVI 或表意效度分数。后续可复制[空白模板](../tables/review_template.csv)，请专家分别按 1（无关）至 4（高度相关）独立评定并说明缺项。记录有效人数后逐题计算 3–4 分人数占比，再报告题均值。另请不同使用经验者复述、说明意愿与无法判断之处，拆分复合题后复测。",
        "## 7.1　样本与答卷质量",
        f"主表 {a.raw:.0f} 份、{log['shape'][1]} 列。仅保留编号非空且唯一、Q1–Q23 全部合法的完整案例。Q4、Q5 必须为 0/1 且每题至少选择一项。重复编号涉及 {a.duplicate_rows:.0f} 行，缺编号 {a.missing_id:.0f} 行，缺答 {a.missing_cells:.0f} 格、非法 {a.invalid_cells:.0f} 格、多选空答 {a.empty_multi:.0f} 行。纳入 {a.valid:.0f} 人，不补中性分，不重分权重。",
        f"时长中位数 {a.median_seconds:g} 秒，范围 {a.min_seconds:g}–{a.max_seconds:g} 秒，无法解析 {a.time_unknown:.0f} 份。Q7–Q23 同分 {a.same:.0f} 份，用时严格少于 {cfg['short_seconds']} 秒 {a.short:.0f} 份，重叠 {a.both:.0f} 份。两者仅作探索标记，分别排除，未知时长保留。",
        f"各题中人数最多的选项分别为{top(1)}、{top(2)}、{top(3)}。时段以{top(4)}最多，用途以{top(5)}最多。多选比例按有效人数计算，可合计超过 100%。本科生及部分专业集中，缺抽样框和未响应信息，少数群体不作推断。",
    ]
    if "frequency_check" in t:
        check = t["frequency_check"]
        body.append(
            f"筛选前逐选项复核频数、分母及显示比例，{check.match.sum()}/{len(check)} 一致。[核验明细](../tables/frequency_check.csv)仅用于比对。"
        )
    body.extend(
        [
            images(1, 2, 3, 4, 5),
            "## 7.2–7.3　独立总体题与加权绩效",
            "Q6 直接问整体满意度。等权分数取每人 17 项算术平均，AHP 分数取同一人的题项向量与原全局权重的点积。三者测量角度不同，均为 1–5 分。",
            show(
                s.rename(
                    columns=dict(
                        count="人数", mean="均值", std="样本标准差", median="中位数"
                    )
                )
            ),
            "1–2 分计不满意，4–5 分计满意。均值区间使用样本标准差与双侧 t 分位数，仅描述抽样误差，无法校正样本选择偏差。[完整五级频数、比例与区间](../tables/ratings.csv)。",
            images(6, 7),
        ]
    )
    if "dimensions" in t:
        dim = t["dimensions"].copy()
        dim.insert(0, "维度", dim.index.map(DIMS))
        body.extend(
            [
                f"维度和类别内部均以 Σ(wᵢPᵢ) / Σwᵢ 计算。{DIMS[dim.performance.idxmin()]}得分最低。",
                show(
                    dim[["维度", "weight", "performance"]].rename(
                        columns={"weight": "累计权重", "performance": "加权绩效"}
                    )
                ),
                images(8),
            ]
        )
    if "weights" in t:
        body.append(
            "研究团队已与专家多次核验并确定 AHP 权重。本研究直接采用团队提供的 17 项全局权重，在综合评分、专家权重 IPA、绩效缺口和各样本筛选情景中保持权重不变。"
        )
    body.append("## 7.4–7.5　权重分层和双重 IPA")
    if "clusters" in t:
        body.extend(
            [
                "沿用研究团队提供的高、中、较低权重三组分类，比较各组的加权绩效。高权重组仅含 C51，该组得分即为这项指标的均值。",
                show(
                    t["clusters"].rename(
                        columns=dict(
                            codes="成员",
                            k="项数",
                            weight="累计权重",
                            center="中心",
                            minimum="最小",
                            maximum="最大",
                            performance="加权绩效",
                        )
                    ),
                    4,
                ),
                images(9),
            ]
        )
    body.append(
        f"课件以 3 分为基础值。项目另以题均值 {avg:.4f} 分辨别相对短板，以 4 分为建议目标。等于分界归入高侧。低于 3 分有 {codes(m.index[m['mean']<3])}，低于题均值有 {codes(m.index[m['mean']<avg])}。"
    )
    if "gap4" in t:
        g = t["gap4"]
        first = g.index[0]
        v = m.loc[first]
        lead.extend(
            [
                "## 优先核查的问题",
                f"按 4 分目标，{codes(g.indicator.head(3))}合占加权缺口的 **{g.share.head(3).sum():.1%}**。{first} 均值 {v['mean']:.3f}，95% 区间 {v.lo:.3f}–{v.hi:.3f}，满意率 {v.satisfied:.1%}，不满意率 {v.dissatisfied:.1%}。"
                + (
                    "区间包含 3 分，不能据此断定总体低于中性。"
                    if v.lo <= 3 <= v.hi
                    else ""
                ),
                "[查看逐项设计交接](design_handoff.md)",
            ]
        )
        body.extend(
            [
                f"专家轴取 1/17 = {1/len(m):.2%}。高于或等于等权线、低于题均值的项目为 {codes(ipa.index[ipa.expert_rel=='高权重·低绩效'])}。专家轴二分和原聚类三分的含义不同。六区域按原类别再分绩效，两种基准均见 [IPA 对照表](../tables/ipa.csv)。",
                images(10, 11, 12),
            ]
        )
    body.extend(
        [
            f"关联轴使用各题与 Q6 的 Spearman ρ，以均值 {m.rho.mean():.4f} 作相对分界。高关联、低相对绩效项为 {codes(ipa.index[ipa.assoc_rel=='高关联·低绩效'])}。17 项双侧近似检验经 BH 校正后 {int((m.bh_q<.05).sum())} 项 q < 0.05。高低分区与显著性回答不同问题，相关强弱不代表因果效应。[相关与区间](../tables/association.csv)。",
            images(13, 14),
        ]
    )
    if "gap4" in t:
        body.extend(
            [
                "### 加权缺口与现场优先级",
                "Uᵢ = wᵢ × max(0, T − Pᵢ)，贡献率以所有正缺口之和为分母。4 分为项目建议，3 分为基础对照。排序不计改造成本、可行性或法定义务，消防、安全和无障碍须单独核查。",
                show(
                    g.head(5)
                    .join(ipa[["expert_rel", "assoc_rel"]])
                    .rename(
                        columns=dict(
                            target="目标",
                            rank_U="名次",
                            indicator="指标",
                            weight="权重",
                            mean="绩效",
                            share="份额",
                            expert_rel="专家",
                            assoc_rel="关联",
                        )
                    ),
                    4,
                ),
                f"C13 与 Q6 的 ρ 为 {m.at['C13','rho']:.3f}，C24 和 C32 分别为 {m.at['C24','rho']:.3f}、{m.at['C32','rho']:.3f}。可以同时追踪找座过程、交谈声与穿行事件，分开询问干扰来源，避免将同一事件重复解释成多个独立问题。",
                images(15),
            ]
        )
    if "gap4" in t:
        common = ipa.index[
            (ipa.expert_rel == "高权重·低绩效") & (ipa.assoc_rel == "高关联·低绩效")
        ]
        body.append(
            f"两个相对 IPA 共同指向的重点是 {codes(common)}。低于平均相关线仍可能有统计关联，权重较高也不代表使用者普遍不满。"
        )
    body.extend(
        [
            "## 7.6　内部一致性、效度证据与敏感性",
            f"按受访者整行有放回重抽 {cfg['bootstrap']} 次，种子 {cfg['seed']}。α 和 ρ 采用百分位 95% 区间。每次重新计算秩，重复值取平均秩。有效重抽少于八成不报区间。",
            show(
                alpha[["n", "k", "alpha", "lo", "hi"]].rename(
                    columns=dict(k="题数", lo="下限", hi="上限")
                )
            ),
            f"B5 题间 Pearson r = {alpha.at['B5','pair_r']:.3f}，删一题后无法定义 α。α 0.70、CITC 0.30 仅作经验参考。各项与其余题总分的相关及删题后 α 见[诊断表](../tables/citc.csv)。建筑属性可各自独立，不能借高 α 认定单维，也不据此删项。",
            f"Pearson 矩阵先检查常量与可逆性。KMO = {k.KMO:.3f}，Bartlett χ²({k.df}) = {k.chi2:.2f}，p = {k.p:.3g}。{k.reason} 题项 MSA 见 [items](../tables/items.csv)。两项检验仅衡量因子分析适用性。{len(m)} 项仅有 {a.valid:.0f} 个案例，五级序数近似连续可能引入偏差，未做探索性因子提取，不据此确认五维结构。",
            images(16, 17, 18),
        ]
    )
    if "criterion" in t:
        c = t["criterion"].iloc[0]
        body.append(
            f"个人 AHP 得分与 Q6 的 Spearman ρ = {c.rho:.3f}（95% 区间 {c.rho_lo:.3f}–{c.rho_hi:.3f}，p = {c.p:.3g}）。同一问卷可能产生共同方法偏差，仅作初步关联证据。"
        )
    if "stability" in t:
        z = t["stability"]
        z4 = z[z["T"] == 4].set_index("sample")
        body.extend(
            [
                "### 筛选是否改变排序",
                show(
                    z4[
                        [
                            "n",
                            "P",
                            "AHP",
                            "alpha",
                            "top",
                            "rank_U_rho",
                            "expert_rel_changes",
                            "assoc_rel_changes",
                        ]
                    ].rename(
                        columns=dict(
                            P="题均值",
                            top="正缺口前三",
                            rank_U_rho="与主排序ρ",
                            expert_rel_changes="权重 IPA 变项数",
                            assoc_rel_changes="关联变项数",
                        )
                    )
                ),
                f"各子样本均沿用相同权重和原聚类，分别重算绩效均值线和关联线。变项数按相对分区与全样本比较。T=3 时各组正缺口项数依次为 {', '.join(z.loc[z['T']==3,'positive'].astype(str))}。全样本两目标下的缺口秩相关为 {z4.iloc[0].vs_T3:.3f}，零缺口并列较多，不应解读为完整的优先次序。名次并列取最小名次，Spearman 计算使用平均秩。[六组逐项结果](../tables/sensitivity.csv)。",
                images(19),
            ]
        )
    if "sensitivity" in t:
        details = t["sensitivity"].query("target==4")
        for sample in z4.index[1:]:
            test = details.loc[details["sample"] == sample].reindex(ipa.index)

            def shifted(key):
                return codes(ipa.index[test[key] != ipa[key]])

            body.append(
                f"{sample}后，权重 IPA 相对分区变化项为{shifted('expert_rel')}，关联分区变化项为{shifted('assoc_rel')}。C24 得分 {test.at['C24','mean']:.3f}。"
            )
    write(
        "analysis_report",
        lead
        + body
        + [
            "## 8.0　交接",
            "[设计核查清单](design_handoff.md)按指标列出待验证的问题。后续将现场定位、分时记录与试点前后反馈分别归档。",
        ],
    )
    hand = [
        "# 设计交接　|　米兰楼室内公共自习空间",
        "下列均为待核查问题，缺平面定位、分时观测和访谈，无法指认具体楼层或座位。按 4 分加权缺口排序。两类 IPA 均用相对绩效线，q 为 17 项 BH 校正值。任何安全、疏散和无障碍要求独立核查，不能按名次延后。",
        *notes,
    ]
    for code in (t["gap4"].index if "gap4" in t else m.index):
        v = m.loc[code]
        i = ipa.loc[code]
        u = r.loc[code]
        priority = "权重缺失，暂停排序"
        if "gap4" in t:
            g = t["gap4"].loc[code]
            priority = f"第 {g.rank_U:.0f} 位，U = {g.U:.5f}，占 {g.share:.1%}"
        hand.extend(
            [
                f"## {code}　{v.indicator} / {u.question}",
                f"**{priority}**。权重 {v.weight:.3%}，绩效 {v['mean']:.3f} 分，不满意率 {v.dissatisfied:.1%}。专家二分为{i.expert_rel}，原聚类为{i.tier_rel}。关联 IPA 为{i.assoc_rel}（ρ = {v.rho:.3f}，q = {v.bh_q:.3g}）。",
                f"待辨别的问题涉及{u.复合内容}。{u.理解与经验限制}。",
                f"**现场核查**　{u.现场核查}。\n\n**条件建议**　{u.条件建议}。",
            ]
        )
    write("design_handoff", hand)
