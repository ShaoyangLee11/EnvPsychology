# XJTU-米兰楼室内公共自习空间 POE

[图文研究报告](../Milan_POE/outputs/reports/analysis_report.html) [Markdown 报告](../Milan_POE/outputs/reports/analysis_report.md) · [指标主表](../Milan_POE/outputs/tables/items.csv) · [评审模板](../Milan_POE/outputs/tables/review_template.csv)


## 复现
`Python == 3.13`
 
已有相同依赖时直接在 Milan_POE 根目录运行下列命令。

~~~shell
python main.py --data-dir .. --output-dir outputs
python -m pytest -q
~~~
### Windows
新环境可先在工程内创建虚拟环境，不需要管理员权限或修改全局 Python。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --data-dir .. --output-dir outputs
.\.venv\Scripts\python.exe -m pytest -q
~~~

### WSL/Ubuntu/Linux..

~~~bash
python3.13 -m venv .venv-linux
.venv-linux/bin/python -m pip install -r requirements.txt
.venv-linux/bin/python main.py --data-dir .. --output-dir outputs
.venv-linux/bin/python -m pytest -q
~~~

Windows 建议 Microsoft YaHei，Linux 建议 Noto Sans CJK SC。Matplotlib 自动探测已安装字体，缺失时发出警告。SVG 保留文字，换机排版受本地字体影响，定稿可使用嵌字 PDF。无需图库或网络服务。

配置文件 config.yaml 固定输入名、重抽次数、随机种子、短时阈值与 PNG 分辨率。直接运行 main.py 默认使用工程父目录和工程内 outputs。相对 CLI 路径按调用时目录解析。测试使用工程父目录中的原始研究资料与默认 outputs，请先执行分析。

## 输入与代码

- `../Milan_POE/src/loader.py `在指定目录和 Stats 子目录查找文件。逐人表仅从 Sheet1 读取“序号”“所用时间”及题号列进入分析。按题号前缀定位，按选项名定位多选，核验题号集合、关键词、编码和指标对应。QueryStats.xlsx 的 sheet1 仅用于比对，比例容差为 0.005 个百分点，涵盖两位百分数的舍入。
- 研究团队已与专家多次核验 AHP 权重。本工程只从 SPSS 工作表读取已确认的 17 项全局权重，所有样本和目标情景均保持该权重及原聚类不变。聚类明细按编号连接，校验名称、权重、排名、人数、中心和距离。课件仅为人工阅读的方法依据，运行时记录其摘要哈希。
- `../Milan_POE/src/preprocessing.py` 按完整案例分析。重复编号整组排除，题项缺失或编码非法、整题多选空白亦排除。时间未知保留。最长连续相同回答和用时仅作标记。全样本和两种单独筛选方案分别计算，不叠加排除。仅导出汇总值。
- `../Milan_POE/src/performance.py` 处理样本标准差、t 区间、达标比例、个人综合分的汇总、维度和类别加权绩效及两目标正缺口。src/ipa.py 使用平均秩 Spearman、双侧近似 p、BH 校正及按人重抽区间。等于界值归高侧。专家轴以 1/17 分割，关联轴以各题 ρ 的均值分割。原聚类三分独立于专家二分。
- `../Milan_POE/src/reliability.py` 使用原始分数 α，CITC 为题项与其余题和分的 Pearson 相关。样本不足、常量项或总分退化时保守地返回 NA，二题维度删题后同样不可定义。KMO 使用全相关与偏相关平方和，Bartlett 用相关矩阵对数行列式。样本规模与有序评分限制推断，默认未做 EFA。
- `../Milan_POE/src/sensitivity.py` 计算绩效、排序、分区及其变化。src/review.py 保存逐项定性审查、待核查问题与条件建议。src/visualization.py 绘图，src/reporting.py 用本次统计表生成报告。输入缺失时记录并尽量保留独立模块，题号冲突或权重、聚类校验不符则报错。不同版本或缺件试跑请指定新输出目录，避免把旧成果当成本次结果。
- `../Milan_POE/tests/test_analysis.py` 同时覆盖公式边界、退化案例、实际来源核对和落盘验收。测试里的构造数组仅用于公式验证。

## 输出索引(../Milan_POE)

| `../Milan_POE/outputs/tables` 文件名（省略 .csv） | 内容 |
|---|---|
| audit、runs、frequency_check、sample | 质量、最长连答分布、频数与实际分母、样本描述 |
| weights、cluster_check | 团队提供的全局权重、原聚类明细 |
| review、review_template | 逐题映射和问题、空白评审表 |
| ratings、items、scores | 评分分布、主表含 MSA、三类总体评分 |
| dimensions、clusters | 分组权重与绩效，center 为按原组成员复核的中心 |
| ipa、association、criterion | 三类 IPA 和两种基准、逐题及综合分与 Q6 的相关 |
| gap3、gap4 | 目标分值、正缺口 U、贡献 share、优先名次 rank_U |
| pearson、factorability、reliability、citc | 相关矩阵、KMO 和 Bartlett、α 及区间、整体和维度内诊断 |
| sensitivity、stability | 三组样本 × 两个目标的逐项对照与排序变动汇总 |

lo、hi 表示 95% 区间端点，p1–p5 是各级比例，n1–n5 是人数。bh_q 为调整后 p。IPA 列后缀 3 表示课件中性线，rel 表示当组均值线。rank_P 从低分起排，rank_U 从高缺口起排。delta_rank 以同目标下的全样本为基准，正数代表顺位后移。零缺口并列，缺口总和为零时份额不可定义。vs_T3 仅在 4 分行给出同组跨目标秩相关。NA 包括不可定义和不适用。

`../Milan_POE/outputs/figures` 下的 svg、pdf、png 目录同名对应。01–05 为身份、专业、频率、时段和用途，06–09 为 Likert、森林图、维度和权重分布，10–14 为两版专家 IPA、六区域和两版关联 IPA，15–19 为缺口、Pearson 热图、α、CITC 和筛选哑铃图。图号与数据表的对应关系见 outputs/logs/run.json 的 figures 字段。画布为纯白色，IPA 保留原分区配色。PNG 默认 320 dpi。

`../Milan_POE/outputs/logs/run.json` 记录本次运行的输入 SHA-256、参数、校验结果、字体和产出清单。重现统计结果应比较表格数据，运行时间、图形后端与字体环境会影响其他文件的字节内容。评审缺项、共同方法偏差和现场核查边界详见报告。
