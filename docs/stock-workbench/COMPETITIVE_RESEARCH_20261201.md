# Stock Workbench 竞品与 A 股量化综合调研报告

2026 年 12 月 1 日 · 沪深主板盘后研究 · 开源竞品、监管规则、学术证据与工作台实测

## 摘要

**先把全市场盘后发布跑通，同时启动自选与同口径对比。** 工作台已有 B/C 池、规则版本、历史回放、证据来源、个股深链接和按账号保存的笔记。对日常研究影响最大的缺口是完整交易日数据，以及找到股票以后在同一页面比较、追踪和回查的流程。

- **最接近的国内竞品是 Tick Stock Panel 和 Daily Stock Analysis。** 前者的自选组织、监控与回测证据报告值得参考。后者把自选导入、盘后报告、历史记录和数据异常呈现在同一条使用路径上。Sequoia-X 的每策略摘要适合借鉴给已有的盘后事件视图。[Tick Stock Panel](https://github.com/shy3130/tick-stock-panel) · [Daily Stock Analysis](https://github.com/ZhuLinsen/daily_stock_analysis) · [Sequoia-X](https://github.com/sngyai/Sequoia-X)
- **规则评估优先做成可对照的实验。** 参考 Qlib 固定数据、时段与基准，参考 Tick Stock Panel 的未来数据扰动检查。让旧规则和新规则在相同快照上对照，先验证可重现和时点正确，再考虑模拟成交。[Qlib 实验配置](https://github.com/microsoft/qlib/blob/main/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml) · [Tick Stock Panel 回测证据](https://github.com/shy3130/tick-stock-panel/blob/4b2d1541b32a614d50bfffcbf2025708780255ac/docs/backtest-evidence.md)
- **AI 核查先让每条结论直接打开原始证据。** TradingAgents 的编号引用与风险反证、Daily Stock Analysis 的降级详情最适合当前阶段。可复用工作台已有的冻结快照和支持证据、反面证据、待补资料三类产物，逐步验证本地模型和调用成本。[TradingAgents 引用说明](https://github.com/TauricResearch/TradingAgents/blob/121265d18d467ac717f7af99cb0d669c15d2e73c/docs/usage.md#sources)
- **量化研究先验证数据时点、规则和可成交性。** 对 209 只汽车股的冻结快照做四组参数回放，资格待核一直有 188 只，B/C 池始终为零。换三档成交额门槛未增加有效样本，放宽 C 池财务门槛只改变一条诊断。现阶段最有价值的增量是补覆盖、积累按当时可见版本的快照，再开展跨期验证。

## 1. 范围与核对方法

按行情与终端、A 股数据与筛选、回放与回测、AI 研究四类抽样。项目优先满足 GitHub 星标较高、与现有工作流重叠或能解决特定缺口。AKQuant 与 KLineChart 分别因 A 股交易约束和现有依赖入选。星标为 12 月 1 日北京时间调研时的 GitHub 仓库 REST API 或项目页快照，随时会变化。功能优先以固定修订的源代码和官方文档核对。报告明确标注仓库展示、代码核查和本地实测的边界。选择顺序取决于对现有工作流的作用、数据要求、复用成本和许可条件。

本次基线来自本地应用代码、已归档的 11 月 26 日样本与 11 月 27 日的实现状态。12 月 1 日匿名访问线上首页确认返回 Casdoor 登录跳转。账号功能依据已有验收记录和本地代码判断。[线上工作台](https://stock-workbench.panghuer.top/)

| 工作环节 | 当前能力与证据 | 对比时关注的问题 |
| --- | --- | --- |
| 查股与读证据 | 运行内按名称、代码和行业筛候选，个股支持 `stock`、`run_id` 直达。已有日 K、快照状态、来源与个人笔记。 | 如何快速打开任意已知股票、保存分组、在个股、同业和历史快照间切换。 |
| 盘后筛选 | B 池做趋势，C 池做质量与估值。已有缺失诊断、覆盖率、分批归档、重试以及候选事件。OpenSpec 本地记录 39/40，4.7 完整交易日验收待完成。 | 目标股票是否齐全，报告与资格在当时是否可见，缺失如何解释，结果如何发布。 |
| 效果验证 | 以次日开盘到预定期限收盘做信号评价，提供冻结同行基准、回撤、样本状态与历史回放。 | 同一批样本上新旧规则改变了什么，有多少可用观察，是否引入未来数据。 |
| AI 核查 | 支持冻结输入、引用来源 ID、独立产物校验、预算预留与支出记录。实现状态记载已有一次合成输入的真实本地模型合同验收，生产调用路由与正式数据组合仍待验证。 | 每条结论能否核查，输入缺口和模型失败能否识别，成本和工作量是否受控。 |


## 2. 项目对照

| 项目 | GitHub 星标 · 源码许可 | 具体借鉴点 | 适用范围与来源 |
| --- | ---: | --- | --- |
| Daily Stock Analysis | 75,489 · MIT | 自选批量导入、代码补全、报告历史、盘后定时推送。报告区明确显示数据降级及失败详情。 | A 股研究的直接竞品。优先借鉴报告结构和失败状态，核对市场数据源另行授权。 [配置指南](https://github.com/ZhuLinsen/daily_stock_analysis/blob/ff704a7e28b85d27172b851527d3f75f681d1ef8/docs/full-guide.md) · [诊断组件](https://github.com/ZhuLinsen/daily_stock_analysis/blob/ff704a7e28b85d27172b851527d3f75f681d1ef8/apps/dsa-web/src/components/report/ReportDiagnostics.tsx) |
| Tick Stock Panel | 8,490 · MIT | 个股从各入口加入命名分组，支持一股多组与持久化排序。回测导出配置、数据摘要和检查结果，支持截点扰动。 | 国内最接近的工作台。上游回测证据通过抽样查泄漏，数据商历史版本和股票池完整性仍须单独确认。 [自选入口](https://github.com/shy3130/tick-stock-panel/blob/4b2d1541b32a614d50bfffcbf2025708780255ac/frontend/src/components/WatchlistAddMenu.tsx#L269-L272) · [回测证据](https://github.com/shy3130/tick-stock-panel/blob/4b2d1541b32a614d50bfffcbf2025708780255ac/docs/backtest-evidence.md) |
| go-stock | 8,312 · GPL-3.0 | 按名称、代码和分组筛选自选，同一轮个股变化合并为一条通知。 | 本地桌面应用可作为关注自选的交互参考，部分后台监控功能有赞助门槛。 [自选](https://github.com/ArvinLovegood/go-stock/blob/bafd0f6f7dcffbcd5b5f677c165b9b01e41cd4b8/frontend/src/components/stock.vue#L543-L570) · [通知](https://github.com/ArvinLovegood/go-stock/blob/bafd0f6f7dcffbcd5b5f677c165b9b01e41cd4b8/frontend/src/components/SignalMonitorPanel.vue#L932-L949) |
| Sequoia-X | 8,940 · README 标示 MIT | 盘后同步、独立策略扫描、每策略简短结果和分组通知。当前主入口包含 6 个技术策略和 1 个定增监控。 | 初次回填以当前上市集合为起点，分区覆盖更新。代码在同步后进入策略执行，未见发布前的覆盖率闸门。固定修订未找到独立许可文本，参考交互前先核实复用条款。 [策略入口](https://github.com/sngyai/Sequoia-X/blob/444c0db69ff36b46ef2b22ab265051d60c16029d/main.py#L52-L93) · [采集代码](https://github.com/sngyai/Sequoia-X/blob/444c0db69ff36b46ef2b22ab265051d60c16029d/sequoia_x/data/engine.py) |
| OpenBB 与 Workspace | 75,925 · OpenBB 仓库当前 Apache-2.0 | Workspace 的参数联动值得参考。股票和日期统一以后，行情、表格、文档和研究产物联动。 | 星标和许可对应开源 OpenBB 仓库。Workspace 借鉴依据为官方产品文档。开源平台提供数据 SDK、API 与 MCP，沪深字段仍需实证。 [仓库许可](https://github.com/openbq-org/OpenBB/blob/97d575ea360144bafb71e986040f27f9df5d6cef/LICENSE) · [Workspace 仪表盘](https://docs.openbb.co/workspace/analysts/dashboards) |
| OpenStock | 22,366 · AGPL-3.0 | `Ctrl` / `⌘` + `K` 打开全局搜索，搜索结果可直接加入按用户保存的自选分组。 | 源代码借鉴需评估许可。行情依赖 Finnhub 与 TradingView 嵌入，公开覆盖表未列沪深。 [搜索](https://github.com/Open-Dev-Society/OpenStock/blob/62da391edb427a4326f060b89e2361bfe6575655/components/SearchCommand.tsx#L23-L69) · [覆盖表](https://github.com/Open-Dev-Society/OpenStock/blob/62da391edb427a4326f060b89e2361bfe6575655/MARKET_SUPPORT.md) |
| FinceptTerminal | 34,387 · AGPL-3.0-or-later | 榜单、自选与筛选器切换标的时图表联动，个股研究支持同行、分红与事件时间线。 | 个股研究脚本采用 Yahoo 行情和财务，包含估计财报日期。参考交互，A 股历史时点使用确切披露证据。 [联动模板](https://github.com/Fincept-Corporation/FinceptTerminal/blob/914134de5fd227fe66969c4591ac9ca7e461cdf4/fincept-qt/src/screens/dashboard/canvas/DashboardTemplates.cpp#L125-L145) · [个股数据实现](https://github.com/Fincept-Corporation/FinceptTerminal/blob/914134de5fd227fe66969c4591ac9ca7e461cdf4/fincept-qt/scripts/equity_research_data.py) |
| KLineChart | 4,353 · Apache-2.0 | 工作台现用 `^9.8.12`，9.x 支持图上标记与指标，可展示成交量、趋势均线和有证据的事件。 | 直接扩展现有组件。图表需显示日线口径，事件从运行与原始资料取得。 [9.x 标记](https://v9.klinecharts.com/en-US/guide/overlay) · [9.x 指标](https://v9.klinecharts.com/en-US/guide/indicator) |
| Qlib | 50,718 · MIT | YAML 固定训练、验证、测试窗口和基准，Recorder 统一保存参数、指标、产物。按当时可见的财务数据（PIT）区分披露时间和修订。 | 参考实验记录和字段模型。仓库称官方数据分发暂时停用，PIT 数据需要自行准备。 [实验](https://github.com/microsoft/qlib/blob/main/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml) · [Recorder](https://qlib.readthedocs.io/en/latest/component/recorder.html) · [PIT](https://qlib.readthedocs.io/en/latest/advanced/PIT.html) · [数据准备](https://github.com/microsoft/qlib#data-preparation) |
| backtrader / backtesting.py | 23,835 / 9,323 · GPL-3.0 / AGPL-3.0 | 检查订单、费用、交易记录和现金曲线。backtesting.py 可作为独立小样本核对工具。 | 进入成交模拟时再评估。A 股可成交性、T+1、费用与分红仍需参数化。 [backtrader](https://github.com/mementum/backtrader) · [backtesting.py](https://github.com/kernc/backtesting.py) |
| vectorbt | 9,990 · Apache-2.0 加 Commons Clause | 多参数情景批处理和热图，便于展示规则对阈值的敏感性。 | 可用现有回放产物绘制热图。若将此代码作为服务依赖，须先核查附加许可对具体场景的约束。 [组合接口](https://vectorbt.dev/api/portfolio/base/) · [许可](https://github.com/polakowo/vectorbt/blob/master/LICENSE.md) |
| AKQuant | 2,657 · MIT | T+1、涨跌停、手数、费用等 A 股成交假设，以及净值、回撤、月度收益展示。 | 有组合模拟需求时做少量标的离线对账。现有工作台的信号评价已有独立口径。 [项目](https://github.com/akfamily/akquant) · [图表](https://akquant.akfamily.xyz/guide/visualization/) |
| TradingAgents | 124,201 · Apache-2.0 | 主 Agent 调用基本面、量化与风险等专家，正文编号引用与 `--json` 来源清单，支持导出和继续会话。 | 当前主分支是研究 CLI。其文档列出 Tauric 数据账号依赖及自托管模型选项。优先借鉴来源呈现和反证契约。 [固定修订 README](https://github.com/TauricResearch/TradingAgents/blob/121265d18d467ac717f7af99cb0d669c15d2e73c/README.md) · [引用与上限](https://github.com/TauricResearch/TradingAgents/blob/121265d18d467ac717f7af99cb0d669c15d2e73c/docs/usage.md) |
| AI Hedge Fund | 64,917 · MIT | v2 用统一 `advance` 驱动历史和模拟运行，并记录数据范围、每日决策和风险规则的修正理由。 | 上游将 v2 标为开发中。可参考记录格式与可审计限制，移植其美股数据和投资组合引擎的投入较高。 [v2 源码说明](https://github.com/virattt/ai-hedge-fund/blob/5c553b5222044f6a5527bd377b4104c50ee0ad28/hedge_fund/README.md) |
| HKUDS AI-Trader | 23,438 · README 显示 MIT 徽标 | 研究目录把平台结果整理成可复跑的数据集、诊断和图表。 | 公开仓库固定修订未找到对应许可文本，功能通过文档与代码核查，适合研究结果留存的参考。 [研究复现目录](https://github.com/HKUDS/AI-Trader/blob/d03ff6c056b32ced735adf7c19ed8175adb1c8df/research/README.md) |

## 3. A 股数据与完整交易日

工作台已有来源留存、冻结与延迟机制。当前首先需要把每天的**目标股票、应到字段、实际到达和未到原因**对齐。2026 年 11 月 26 日申万汽车样本有 209 只沪深主板股票，21 只资料完整，占 10.0%，188 只资格待核。B 池无候选，C 池有效正市盈率同行 17 只，低于 20 只的比较门槛。当天独立的真实时钟第三次尝试仅归档 43 只当日日线，触发原有延迟机制，正式发布为零。

| 来源 | 优先核对的用法 | 关键约束与原始资料 |
| --- | --- | --- |
| Tushare Pro · SDK 15,510 星，BSD-3-Clause | `daily` 按交易日拉全市场未复权日线。用 `daily_basic` 补市值，用 `stock_basic`、`suspend_d`、`stock_st`、`index_member_all` 分别补资格、停牌、ST 和申万成员。 | `daily` 当日通常 15:00–16:00 更新，日线没有停牌条目。`daily_basic` 文档更新窗口 15:00–17:00。历史每日 `stock_st` 最低 3,000 积分，三张财务表按报告期全市场批量访问需 5,000 积分。公开档 2,000 积分 200 元/年，5,000 积分 500 元/年，两个档每个接口仍须核验实际账号权利。个人使用条款涵盖范围和二次分发须分别确认。 [SDK](https://github.com/waditu/tushare) · [日线](https://tushare.pro/document/2?doc_id=27) · [每日指标](https://tushare.pro/document/2?doc_id=32) · [ST](https://tushare.pro/document/2?doc_id=397) · [行业](https://tushare.pro/document/2?doc_id=335) · [积分](https://tushare.pro/document/1?doc_id=290) · [条款](https://tushare.pro/document/1?doc_id=405) |
| BaoStock · 公共 SDK，未核实官方 GitHub 星标 | `query_daily_history_k_AStock` 按日期取横截面校对行情及 ST、交易状态。用历史 `query_all_stock(day)` 辅助校验当天股票列表。 | 官方禁止并发连接，每日请求上限 50,000。停牌有前收盘平价、零量、状态 0 记录，须与缺行口径区分。日 K 文档 17:30 更新，复权因子 18:00，其他财报数据次日 01:30。官方文档的周级行业分类和财报公布日期可作补充，保留原始发布时间和版本仍需独立证据。 [横截面](https://www.baostock.com/mainContent?file=DailyUpdates.md#query_daily_history_k_AStock) · [日 K](https://www.baostock.com/mainContent?file=stockKData.md) · [更新频次](https://www.baostock.com/mainContent?file=home.md) · [访问规则](https://www.baostock.com/blacklist) |
| AKShare · 23,532 星，MIT | 维持已有的受控采集，用公开接口做字段发现、少量样本交叉验证和低频补证。 | 不同接口上游、限流与字段语义各异，已有工作台采集记录遇到日线限流。项目文档限定学术用途并提示商业使用风险，代码许可与数据访问条款分开核对。 [仓库](https://github.com/akfamily/akshare) · [数据声明](https://akshare.akfamily.xyz/introduction.html) |
| 交易所及巨潮资讯 | 核对上市、退市、停复牌、公告更正、分红实施和财报原件。以可见日期将标准化字段连回原件。 | 分红预案、实施公告、除权日和实派日语义不同。Tushare 分红端点文档 20:00–21:00 更新，20:30 的首次调度需要允许源延迟。 [巨潮资讯](https://www.cninfo.com.cn/) · [上交所公告](https://www.sse.com.cn/disclosure/listedinfo/announcement/) · [分红端点](https://tushare.pro/document/2?doc_id=103) |

**BaoStock 小范围实测。** 使用公开 SDK 0.9.4 串行请求 2026 年 11 月 26 日截面。首次进程超时，重试确认匿名登录成功，约 2.35 秒，并在查询后约 270 毫秒收到首段响应。18 秒进程时限内未收到完整结果，返回字段、行数和宇通客车样本待核。现阶段可以确认连接和登录可用，完整横截面仍需独立验证。[SDK 版本](https://pypi.org/project/baostock/0.9.4/) · [截面接口](https://www.baostock.com/mainContent?file=DailyUpdates.md#query_daily_history_k_AStock)

**验收顺序。** 先把下一次真实交易日的沪深主板官方目标集合同日落档，按交易所核对交易、停牌、资格待核与缺行。测试样本覆盖正常交易、停复牌、ST 状态变化、退市和除息。对照接口时，把 BaoStock 的股和元与 Tushare 的手和千元转为统一单位，并分别保留停牌和缺行。接着按字段检查市值、有效财报版本、申万一级行业、公司行动和最近窗口的收益口径。每个字段可回查原始证据、源发布时间、首次抓取时间、内容哈希与单位。对重述财报保留旧版本，回放只用当时可见版本。用同一口径核对个股与同行总回报，随后运行既有的发布、重试恢复、权限和事件可见性验收。接续累积每天的有效版本与采集缺口。

**账号选型。** 有 Tushare 权限时，先验证一个真实交易日的横截面和一季批量财务，并抽检更正、停牌、ST、退市与分红。BaoStock 可串行做行情和状态交叉验证，财报延迟及行业差异须单独标示。公开 500 元年付档即使月均约 42 元，当月账本仍按实付额记 500 元，超过当前每月 300 元的新增数据和模型预算。将试用结果、所需字段缺口、账号许可及付款安排一并核对后，才能判断是否适合采购。 [Tushare 积分表](https://tushare.pro/document/1?doc_id=290)

## 4. A 股量化研究框架

### 4.1 先冻结 B/C 池的研究假设

当前 `stock-rules.v1` 以沪深主板非金融普通股为研究范围，要求上市满一年、当前资格可核、60 个交易日成交额中位数至少 5,000 万元，每项行业比较至少 20 个有效样本。四大行可用于个股研究与页面验收。B/C 池的基础集合排除金融股，银行各项指标用单独的同行口径。

| 假设 | 当前定义 | 独立验证时要回答的问题 |
| --- | --- | --- |
| B 池趋势与风险过滤 | TTM 净利润与经营现金流为正，收盘价 > MA60 > MA120，20 日收益高于筛选前行业等权样本。排名权重为行业相对收益 50%、较小回撤 30%、较低均线乖离 20%。观察 20/60 个交易日。 | 与同期同业等权、单一趋势指标和 B 池完整规则对照。分成交额、市值与行情状态看覆盖、平均超额收益、下行风险和换手。测试 20 日相对强势能否跨越次日成交时钟，以及回撤过滤是否增加净收益。 |
| C 池质量及估值 | 最近三个已披露年度，利润与经营现金流逐年大于零，ROE 中位数的行业分位至少 0.60，三年累计经营现金流 / 净利润至少 0.8，正 PE 与负债率均受同业中位数约束。排名为 ROE 40%、现金转换 30%、低 PE 30%。观察 120/250 个交易日。 | 在相同样本比较估值单项、质量单项和完整规则。核对负利润、一次性收益、股本与优先股口径，以及筛选前行业分位数的稳定性。对正 PE 子群排序可设对照，当前实现按完整行业特征组计算 PE 分位，而比较用的 PE 中位数来自正 PE 子群。 |
| 回测基础集合 | 使用信号日资格与行业，入池一次生成一个信号，保留之后退市、停牌和资料缺失。 | 逐日保存当时的资格版本，检查有无只保留当前上市股票。报告分行业有效样本、失效原因和退市处理。对证券代码沿革与行业变更单独对账。 |

### 4.2 单日实测与数据补齐优先级

用现有 `screen_snapshot` 在隔离进程读入 2026 年 11 月 26 日冻结快照 `research-shenwan-automotive-20261126`。快照含 209 只股票和 259 条来源记录，每轮生成 418 条股票 × 策略诊断。四组参数用于检验当日截面的覆盖与排序前置条件，远期收益待独立验证。

| 60 日成交额中位数门槛 | C 池 ROE 分位 / 现金转换门槛 | 基础合格 / 资格待核 | B 指标齐全 / 候选 | C 指标齐全 / 候选 | C 排除 / 资料不足 |
| ---: | --- | ---: | ---: | ---: | ---: |
| 3,000 万元 | 0.60 / 0.80 | 21 / 188 | 21 / 0 | 18 / 0 | 5 / 204 |
| 5,000 万元，默认 | 0.60 / 0.80 | 21 / 188 | 21 / 0 | 18 / 0 | 5 / 204 |
| 1 亿元 | 0.60 / 0.80 | 21 / 188 | 21 / 0 | 18 / 0 | 5 / 204 |
| 5,000 万元 | 0.50 / 0.60 | 21 / 188 | 21 / 0 | 18 / 0 | 4 / 205 |

三档流动性结果相同，只能说明已知的 21 只在这个截面跨过了三条边界。C 池财务阈值变动使一条记录由已知硬失败转为资料不足，正 PE 同行仍为 17。宇通客车在四次运行中均为 B 池趋势未过、C 池同行不足。需要重新核对其余 188 只资格，并补至少 3 个合格正 PE 同行才可能达到该比较维度的最小样本。

### 4.3 按时间划分验证与度量

1. **冻结样本合同。** 用原始未复权价格处理申报、限价和成交，用版本化公司行动推导参考总回报。对同一证券同时保存披露时间、首次可见时间、数据入库时间和改写版本。存在实派现金、送转、配股或退市时，用独立的样本对账统一估值日和权益事件口径。
2. **按时间滚动。** 先用过去完整期间选型，在其后的期间验证，最终保留最近完整期间作为只评估一次的样本。对每个期限排除跨训练与验证边界的标签窗口，C 池最长 250 个交易日。市场状态、大小盘和流动性分层使用当时可见字段定义，样本少的分层同时公开事件数和区间。
3. **预设基线和消融。** 同日筛选前同行等权是主参考，沪深 300 同口径作辅助。配对比较使用同一批数据，并报告覆盖、资格与规则变动造成的样本差异。对 B 池比较纯趋势、加基本面、加回撤与乖离。对 C 池比较正 PE、加 ROE、再加现金转换与杠杆。参数网格和每次试验都留存，独立验证后再讨论采用。
4. **报告样本和不确定性。** 先列事件数、独立证券、未成熟、不可评估及原因，再列等权超额收益、收益中位数、最大回撤和分位数组合表现。因子层可用行业内 Rank IC、入池后各期限收益或分组单调性。重叠窗口与同日多股信号用合适的区组自助法或非重叠样本复验，避免把同一市场冲击重复作为独立观察。
5. **分开评价参考收益和组合。** 参考收益按次日开盘至固定期限收盘计算。组合另记录初始资金、持仓上限、调仓、换手、委托数量、订单状态、成交价、费率、滑点与税费。公告迟到、停牌、无法成交和退市均保留状态。无逐笔或盘口证据时，给出不同成交假设下的结果区间。

中证指数公开编制方案可用于核对沪深 300 指数的名称、样本范围和规则。比较总回报时需核对指数版本、现金分红及收益起止。只在有可信数据时计算对应口径，缺值保留状态。[沪深 300 指数编制方案](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/000300_Index_Methodology_cn.pdf) · [Qlib 时点数据](https://qlib.readthedocs.io/en/latest/advanced/PIT.html)

### 4.4 沪深成交约束与规则版本

沪深交易所 2026 年 4 月 24 日公布修订版，自 **2026 年 7 月 6 日**施行。沪深主板风险警示股票的日涨跌幅限制从 5% 改为 10%，两市盘后固定价格交易范围扩至 A 股与 ETF。历史复盘应以当时生效的规则重建，遇到个股特殊安排还要查询当时的交易所公告。[上交所通知](https://www.sse.com.cn/lawandrules/sselawsrules2025/trade/universal/c/c_20260424_10816492.shtml) · [上交所修订说明](https://www.sse.com.cn/aboutus/mediacenter/hotandd/c/c_20260424_10816474.shtml) · [深交所规则正文](https://docs.static.szse.cn/www/lawrules/rule/trade/W020260424690713155663.pdf) · [深交所修订说明](https://docs.static.szse.cn/www/lawrules/rule/trade/W020260424690713346617.pdf)

| 检查项 | 仿真建议 |
| --- | --- |
| 可卖数量 | A 股当日买入的新增数量当日不可卖。盘后生成信号 t，最早可模拟 t+1 开盘成交，这批新增数量最早可在 t+2 卖出。分别维护可卖余额、成交与结算时间。 |
| 涨跌幅与申报价格 | 沪深主板通常 10%，科创板和创业板通常 20%，沪深 IPO 后前五个交易日无日涨跌幅限制。日限价和连续竞价申报价格范围是独立校验。按板块、证券状态、日期与最小报价单位选择规则，使用交易所公布的除权除息参考价。 |
| 交易时段与数量 | 开盘集合竞价 9:15–9:25，连续竞价 9:30–11:30 和 13:00–14:57，收盘集合竞价 14:57–15:00。9:20–9:25 与 14:57–15:00 不接受撤单。沪深主板买入通常以 100 股或其整数倍申报，零股卖出按规定一次申报，科创板数量规则单列。 |
| 可成交性和容量 | 停牌时无成交。买入遇封涨停或卖出遇封跌停时，日线缺少队列位置和对手量信息。在保守场景保留订单未成交，另给有足够成交量或盘口证据的情景。复权后的日线用于计算收益，委托和限价模拟使用原始成交价格。 |
| 挂单成本 | 费用按成交侧和生效期拆分，包括券商佣金及最低收费、卖方印花税、规费和过户费。校对券商账单的包含关系，避免把已含在佣金内的项目再次相加。滑点和成交参与比例和费用表同批留档。 |

采用三个可对账的场景。参考场景保留工作台已有的理论价格。保守场景模拟无法成交、报价步长、最小申报和实际成本，只有达到预先设定的条件时才延至下一可成交日。容量压力场景进一步控制单股成交参与比例，并按成交额、涨跌停和停牌状态统计放弃或延迟执行。保留每笔拒单、未成交和部分成交，分别汇总净收益变化与覆盖损失。[上交所交易规则正文](https://www.sse.com.cn/lawandrules/sselawsrules2025/trade/universal/c/10816492/files/58bd5ce4dfc94b57a5391f60eb2719ab.docx)

中国结算 12 月 1 日沪深费用表列出 A 股双侧过户费 0.01‰、交易经手费 0.0341‰ 和证管费 0.02‰。自 2023 年 8 月 28 日减半征收的证券交易印花税，沪深 A 股卖方实际按 0.5‰。例如买卖各成交 10 万元，按表列费率计算规费、过户与印花税合计 62.82 元。这只是成本拆分示例，账户实付还取决于佣金及其包含项目和最低收费。历史撮合按生效日期切换费率。[中国结算收费表](https://www.chinaclear.cn/zdjs/fbzyls/service_tlist/code_0.shtml) · [财政部税务总局公告](https://szs.mof.gov.cn/zhengcefabu/202308/t20230827_3904226.htm) · [上交所收费目录](https://www.sse.com.cn/services/tradingservice/charge/ssecharge/)

### 4.5 A 股因子文献与工作台检验

| 研究方向 | 公开研究结果 | 对工作台的检验 |
| --- | --- | --- |
| 规模与估值 | Liu、Stambaugh、Yuan（2019）用 2000–2016 年样本研究中国股票，基于当时上市壳价值排除最小 30% 股票后构建因子。在论文样本中，盈利收益率 E/P 对账面市值比的预测表现有解释力。 | 把正 PE 或 E/P 设为 C 池独立基线。按流动性、市值、上市规则阶段分层，保留已退市样本。论文的小盘过滤是历史研究设计，工作台先验证自己的基础集合。 [JFE 论文](https://doi.org/10.1016/j.jfineco.2019.03.008) · [公开稿](https://www.nber.org/papers/w24458) |
| 动量、反转与质量 | Jansen、Swinkels、Zhou（2021）在 2000–2019 年测试 32 个 A 股信号，价值、风险和交易类结果较有可迁移性，规模、质量与既往收益证据较弱，残差动量与反转为例外。Shi、Zhou 的更早样本也发现反转随市场、成交与波动条件变化。 | B 池 20 日同业相对收益与论文残差动量定义不同。按趋势、反转和资金容量分层检验；C 池 ROE 和现金流约束先做消融，报告增量与误排。 [32 信号研究](https://pure.eur.nl/en/publications/anomalies-in-the-china-a-share-market/) · [A 股反转研究](https://arxiv.org/abs/1707.05552) |
| 波动与回撤 | Blitz、Hanauer、van Vliet 用 2000–2018 年 MSCI 中国 A 股样本，按过去 36 个月收益标准差检验低波动，样本和风险指标与工作台 120 日回撤不同。 | 固定样本分别测波动、回撤、流动性代理，并比较完整 B 池对下行风险和容量的增减。 [低波动研究](https://link.springer.com/article/10.1057/s41260-021-00218-0) |
| 复现与多重检验 | Li、Liu、Liu、Wei（2024）复现 469 个 A 股异象，按原始多空收益差检验有 83.37% 未显著，CAPM 与三因子调整口径的未显著比例更高。其子样本的 94 个盈利能力变量有 6 个通过单项 5% 显著性检验，只有两个变化量指标通过 5% 多重假设校正。 | 事先登记候选和参数范围，保存失败试验和研究自由度，对多重比较做校正。C 池的三年 ROE 中位数与累计现金转换率需要单独验收。 [A 股异象复现全文](https://ira.lib.polyu.edu.hk/bitstream/10397/115240/1/Li_Replicating_Digesting_Anomalies.pdf) · [多重检验](https://www.nber.org/papers/w20592) |

论文的多空组合、样本期间和交易成本假设各有差异。工作台的主要验收使用同一冻结数据上的长仓候选、同口径基准以及 A 股成交约束。财报更新密度、涨跌幅规则和样本覆盖应随日期落档，行业和规模暴露分别披露。

Hanauer、Jansen、Swinkels、Zhou 对 2000–2019 年 A 股因子模型的比较显示，计入研究设定的交易成本后，模型的相对排名发生变化。B/C 组合的成本应由实际券商条件和执行假设生成。保留不同换手、资金规模和流动性上限下的净超额收益，同期列出未成交订单比例和影响最大的约束。[因子组合与成本](https://doi.org/10.1016/j.irfa.2023.102975)

### 4.6 回测基础设施的取舍

| 工具 | 已核对的能力 | 在工作台中的用法 |
| --- | --- | --- |
| Qlib | 财报索引区分实际公布日期与报告期，数据按期间串起历次更新。官方 BaoStock 示例在披露日期缺失时近似补 45 或 90 个日历日。 | 借鉴数据结构和实验记录。工作台的 `known_from` 使用可核实的时间，示例填补日期单列质量状态。 [PIT 实现文档](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/docs/advanced/PIT.rst#L21-L52) · [采集器说明](https://github.com/microsoft/qlib/blob/54355232463878d2eebb91fe0ee5fa7fa1f5976c/scripts/data_collector/pit/README.md#L21-L30) |
| AKQuant | 预置 A 股经纪商条件、部分撮合模式和可视化。当前股票印花税预设为固定 0.05%。 | 优先作为离线成交对账候选。输入按日期和板块提供规则及费率，独立验证涨跌停可成交性。 [股票费率源码](https://github.com/akfamily/akquant/blob/e8a25b43cf4bddd6c8b4a55da2699cfdce276439/src/market/stock.rs#L16-L34) |
| RQAlpha | 6,907 星。撮合器设有成交量参与上限、部分成交与拒单原因，证券成本按日期切换印花税。许可区分组织使用和个人非商业用途。 | 借鉴撮合语义、账本与有效日期结构。采用代码前核实实际使用方式和许可。 [撮合实现](https://github.com/ricequant/rqalpha/blob/0bf04946e8250b457e30c3c81d338a6b925da0bb/rqalpha/mod/rqalpha_mod_sys_simulation/matcher/bar_matcher.py#L85-L121) · [历史费率](https://github.com/ricequant/rqalpha/blob/0bf04946e8250b457e30c3c81d338a6b925da0bb/rqalpha/mod/rqalpha_mod_sys_transaction_cost/deciders.py#L72-L90) · [许可](https://github.com/ricequant/rqalpha/blob/0bf04946e8250b457e30c3c81d338a6b925da0bb/LICENSE#L1-L13) |
| vn.py | 约 46,600 星，MIT。以网关、策略和交易事件为核心，另有组合策略和回测模块。 | 当实际出现账户、委托或多策略需求时再评估。当前盘后研究先补来源和时点。 [项目](https://github.com/vnpy/vnpy) · [组合策略](https://github.com/vnpy/vnpy_portfoliostrategy) |

## 5. 最值得落地的工作流

### 查股票、保存自选、对比、回查

把全局搜索接在已有个股入口上，股票全称和证券代码可查。加入账号自选分组以后，从自选、候选与个股页都能进入 2–4 只股票的同口径对比。第一版复用已导入的研究快照和证据。比较页固定交易日和每列的输入快照，显示 TTM 市盈率、市净率、近 12 个月实际税前股息率、同财年股息率和数据缺口。银行再显示净息差、不良率和核心一级资本充足率等同行指标。每个有值的单元格可回到个股、来源日期和指定运行。同一页面可切换有效的统一日期，历史深链接可复查同一组数值。[OpenStock 搜索与自选](https://github.com/Open-Dev-Society/OpenStock/blob/62da391edb427a4326f060b89e2361bfe6575655/components/SearchCommand.tsx) · [Workspace 参数联动](https://docs.openbb.co/workspace/analysts/dashboards)

用已有的四大行研究做首轮体验验收。11 月 27 日样本中，工行近 12 个月实派税前股息率 5.07%，同一股价下按 2025 财年派息计算为 3.41%。比较页并列两个字段并提供派息明细，保留同一日期、市场和税前口径。也用汽车样本的 17/20 条件验收缺失展示，用户应能区分候选为零与比较证据不足。若线上笔记只含自由文本，第一轮可从已核对资料手工生成小范围结构化样本，不从未解析的笔记自动纳入财务字段。[工作台四大行个股入口](https://stock-workbench.panghuer.top/?stock=601398.SH)

### 每日变化、盘后摘要与图上事件

现有今日页已经提供重要变化和候选，优先增加可保存的自选视角。摘要可呈现最近正式发布日、数据覆盖、入池/退出变化和研究笔记更新，复用既有事件路由直接打开个股运行。延迟当天显示最后成功日期与明确原因。K 线上使用已有 KLineChart 图标记支持已纳入的财报、除息和入退池，点开事件显示数据来源和对应日期。通知先在工作台内验收，站外订阅根据数据权限与使用需求决定。[Sequoia-X 策略通知](https://github.com/sngyai/Sequoia-X/blob/444c0db69ff36b46ef2b22ab265051d60c16029d/main.py#L52-L93) · [KLineChart 事件标记](https://v9.klinecharts.com/en-US/guide/overlay)

### 规则变化、样本与证据

在现有规则和评价页面增加两次同口径实验的并排对照。输入记录规则版本、冻结快照哈希、基准成员、选型期、验证期和评价窗口。结果列出共同样本、候选差异、已成熟和不可评估数量、超额收益与最大回撤。标示重叠样本。保持运行中断后可复查原结果。对一组报告修订、公司行动和价格截点做未来数据截断与扰动，验证截点前候选、评分和事件一致。等真实样本稳定以后，再用独立的 A 股小模拟核算成交限制、订单费用和实际可成交收益。[Qlib 工作流](https://github.com/microsoft/qlib/blob/main/examples/benchmarks/LightGBM/workflow_config_lightgbm_Alpha158.yaml) · [Tick Stock Panel 证据检查](https://github.com/shy3130/tick-stock-panel/blob/4b2d1541b32a614d50bfffcbf2025708780255ac/docs/backtest-evidence.md)

本次用 Backtrader 1.9.78.123 和 backtesting.py 0.6.6 分别在隔离环境跑过六条合成日线。初始现金 1,000，买卖各 5 股，佣金每侧 0.1%，无滑点。两笔单分别在 1 月 3 日与 1 月 5 日的策略回调中提交。两套引擎得到相同的成交价和费用。改用同根柱收盘成交以后，费用后盈亏从 **+3.975** 变为 **−56.045**。工作台现有的信号统计应继续清楚标注次日开盘至期限收盘。引入成交模拟时，另列成交时钟、无法成交和成本。[Backtrader 经纪商文档](https://www.backtrader.com/docu/broker/) · [backtesting.py 参数](https://kernc.github.io/backtesting.py/doc/backtesting/backtesting.html#backtesting.backtesting.Backtest)

| 2023 年合成日线日期 | 开盘 | 最高 | 最低 | 收盘 | 成交量 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 01-02 | 100 | 102 | 99 | 101 | 1,000 |
| 01-03 | 105 | 111 | 104 | 110 | 1,000 |
| 01-04 | 102 | 103 | 100 | 101 | 1,000 |
| 01-05 | 98 | 100 | 97 | 99 | 1,000 |
| 01-06 | 103 | 105 | 102 | 104 | 1,000 |
| 01-09 | 105 | 107 | 104 | 106 | 1,000 |

| 成交时钟 | 买价 / 卖价 | 总佣金 | 净盈亏 | 期内最大净值回撤 |
| --- | ---: | ---: | ---: | ---: |
| 次日开盘，`set_coc(False)` / `trade_on_close=False` | 102 / 103 | 1.025 | +3.975 | 1.551% |
| 同根柱收盘，`set_coc(True)` / `trade_on_close=True` | 110 / 99 | 1.045 | −56.045 | 5.605% |

工作台现有的信号评价、总回报、财务与规则测试在本次核对中通过 160 项和 18 个子测试，覆盖退市样本、未来报价修订、基准成员完整性和分红再投资口径。另在 Windows 隔离环境用 AKQuant 0.4.7 跑过两组上游用例，共 20 项通过，覆盖 A 股经纪商模板对同日卖出的拒绝、测试配置下卖出侧增加 0.05% 印花税及两种成交时钟。生产 ARM64 仅核对到公开安装包，集成和真实交易数据待验证。[AKQuant A 股经纪商测试](https://github.com/akfamily/akquant/blob/e8a25b43cf4bddd6c8b4a55da2699cfdce276439/tests/test_broker_profile_cn_stock.py) · [成交时钟测试](https://github.com/akfamily/akquant/blob/e8a25b43cf4bddd6c8b4a55da2699cfdce276439/tests/test_boundary_bar_fill.py) · [安装包](https://pypi.org/project/akquant/0.4.7/#files)

### AI 研究报告与复核

以当前共享 Agent 合同生成一页报告，输出支持证据、反面证据、待补资料和后续观察点。引用链接应打开快照来源的公告、时间和相关页码或报表字段。没有可靠来源的项目保留为待补资料。冻结输入、发布日和规则版本应能复核。先用宇通客车与中国中铁或中国铁建的已有资料盲核，检查模型能否分辨同财年派息与近 12 个月实派，并能用公告核实现金流和回款时点。按已设的每日复核与调用上限执行，记录证据准确率、待补信息误判、耗时和实际费用。模型不可用时继续显示已有规则结果和明确的核查状态。[TradingAgents 风险说明](https://github.com/TauricResearch/TradingAgents/blob/121265d18d467ac717f7af99cb0d669c15d2e73c/specs/agents/risk.md)

## 6. 实施优先级与验收建议

| 顺序 | 工作项 | 验收结果 | 主要依赖 |
| --- | --- | --- | --- |
| P0 | 用真实数据完成完整交易日 | 对齐目标集与关键字段，到点不足显示延迟，齐全后正式发布一次。重复运行可回查同一输入与结果，权限、预算和全量事件路径通过现有 4.7 验收。 | 市场数据权限、原始公告版本、真实交易日。 |
| P1，可与 P0 并行 | 全局搜索、自选分组与同口径对比 | 能检索并分组保存四大行，按统一交易日打开对比。股息率两种口径并列，任一指标回到来源。快照缺失和账号隔离可验证。 | 已导入数据、证券标识与现有账号授权。 |
| P1 | 今日摘要、事件标记与数据覆盖 | 已发布、延迟、无候选和证据不足分别可见。最近成功日期与缺失字段有入口，图上标记可回到对应运行。 | 现有事件、图表和来源链接。 |
| P2 | 冻结规则对照与证据核查 | 新旧规则使用同一批资料，复跑和截点扰动能对账。小样本 AI 复核每条事实都能追溯，费用在现有账本可查。 | 可用历史版本、基准范围和可验收的模型绑定。 |
| P3 | 独立的 A 股组合模拟 | 小样本能按停牌、涨跌停、T+1、买卖手数、费用、复权和公司行动逐笔对账。 | 已验证交易日与规则评估，清楚的成交假设。 |

## 7. 实测记录与复现

以下本地路径从 `armbianbegin` 仓库根目录起算。工作台代码和原始行情快照来自此次核对时的本机工作区。报告写入可审阅的统计、方法及摘要，原始快照以内容哈希识别。

| 证据 | 工作区定位 | 复现要点 |
| --- | --- | --- |
| 产品基线 | `panghu_agent/stock_workbench/IMPLEMENTATION_STATUS.json`、`docs/stock-workbench/PLAN.md`、`docs/stock-workbench/TASKS.md` | 实现状态更新于 11 月 27 日。任务 4.7 待验收，已有真实样本和公开入口。 |
| 汽车行业研究快照 | `.runtime/stock-cohort-20261126/research-shenwan-automotive-20261126.snapshot.json` | SHA-256 `13730e7b40afaa7ae3372fe3f0fbdf7c37627fb58dd98f95909b3393f1602b5e`。取 209 只个股、259 条来源记录。 |
| 行业回放归档 | `.runtime/stock-cohort-20261126/shenwan-mainboard-21-issuer-business-replay.json` | SHA-256 `efbbbf2bb0882de351de869fb2872da880b5ffbbea96850f9ae485796dcbb895`。B/C 候选均为 0，共 418 条诊断。 |
| 真实时钟记录 | `.runtime/stock-cohort-20261126/wall-clock-third-attempt-acceptance.json` | SHA-256 `23e24cfc7be769c63762c1912017087651490846efc20872e9ca023c2d19e009`。第三次尝试记录 43 只当日日线，完整 1 只、资格待核 42 只，正式发布为 0。 |
| 规则与信号基线 | `panghu_agent/stock_workbench/rules.py`、`screening.py`、`evaluation.py` | 用 `get_default_config()` 取默认规则，逐行修改第 4.2 节的流动性、ROE、现金转换阈值。对同一快照调用 `screen_snapshot`，比较 `coverage`、`pools` 与 `diagnostics`。保持固定同行门槛，分析过程不写入运行库。 |
| 应用针对性测试 | `panghu_agent/tests/stock_workbench/` | 在 `panghu_agent` 运行 pytest，选择 `test_evaluation.py`、`test_total_return.py`、`test_financials.py`、`test_rules.py`。本次运行共 160 项和 18 个子测试通过。 |

### 核对边界

公开数据文档给出接口能力、更新窗口和账号门槛。全市场连续覆盖、公告修订的首见版本、实际账号配额和数据再分发范围仍要用授权账号及真实交易日核实。多数竞品核查依据公开源码、官方产品文档或样例。OpenStock 公开演示连接中断，该项目的交互结论以固定修订源码为依据。此次未用付费数据或模型账号验证竞品端到端运行。
