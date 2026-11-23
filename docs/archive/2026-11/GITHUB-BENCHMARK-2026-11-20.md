# GitHub / PyPI 同类项目与 Agent Skill 工程对标报告（2026-11-20）

> 调研范围：术数排盘/占卜开源库（八字、六爻）、Agent Skill 工程实践、官方 Skill 目录与元数据规范。
> 本报告**只做调研与对标**，不改仓库实现、数据或契约；不复制第三方代码、规则表与断语。
> 口径声明：本报告涉及的外部项目分数/能力描述均来自其仓库自述与可核验文件；Yi 仓库内一切分数仍是**古籍案例对齐分**，不代表现实预测命中率；医疗、法律、投资与重大决策以专业意见为准。

## 0. 回执摘要

- **报告路径**：`docs/GITHUB-BENCHMARK-2026-11-20.md`（本文件）；调研留存抓取件在 `scratch/bench/`（不入库）。
- **核验成功 / 失败计数**：
  - 任务给定的 **6 条 shturl.cc 短链全部核验失败**：域名在公共 DNS（Google DoH）返回 NXDOMAIN，本机 DNS 同样无记录，无法解析出真实仓库 URL；按任务规则不凭搜索摘要编造结论，改用任务提示中的名称在 GitHub 检索同名仓库作为**替代证据**，并在卡片中明确标注"短链未核验成功 + 替代定位"。
  - 直接给定的 **3 篇官方/索引页面核验成功**：PyPI `divicast` 页与对应 GitHub 仓、GitHub Docs 加 Skill 页、GitHub Blog 跨 Agent 指南。
  - 替代定位并实际打开核验的仓库 **9 个**：`yaomancy/liuyao-engine`、`Ariakitty/liuyao-engine`、`Johnson-Jia/liuyao-divination`、`rgvsp1993-commits/liuyao-divination`、`SihyeonJeon/legend-saju`、`AmsonntagChow/zhiji-bazi`、`openfate-ai/bazi-engine`、`openfate-ai/openfate-mcp`、`ruthless-coder-ai/four-pillars-claude-skill`。
  - 替代打开核验的工程文档 **2 份**：Anthropic 工程博客（渐进披露三级）、Microsoft `ai-agent-eval-scenario-library` 路由冲突场景文件；Anthropic 平台 Docs 页面在本环境 SSL 握手失败，相关结论仅以搜索摘要为旁证，已在卡片中标注。
- **采纳表**：共 12 条（采纳 4 / 部分采纳 6 / 拒绝 2），覆盖任务指定的 10 个重点（单内核+适配器、MCP/CLI/Skill 三层、统一输入归一化、结构化警告、lineage profile、跨实现交叉验证、版本化规则表、发布包最小化、描述触发词消歧、三级评测）。
- **许可证结论**：Apache-2.0 / MIT 项目可借鉴概念（署名义务见 §5）；README 宣称许可但仓库无 LICENSE 文件者默认不引入代码；未发现 GPL 项目进入候选集。
- **最小可采纳集**：P0 2 项、P1 4 项、P2 3 项，见 §6。

## 1. 调研方法与可信度边界

1. **短链解析**：先以 `MaximumRedirection=0` 取 `Location` 头，再以 curl 跟随重定向；`www.shturl.cc` 与 `shturl.cc` 在 `dns.google` DoH 查询均返回 `Status: 3 (NXDOMAIN)`，本地 `Resolve-DnsName` 同样无记录。短链指向的原始仓库**不可恢复**，下文凡基于名称检索到的仓库，均不保证与短链目标同一项目。
2. **仓库核验通道**：GitHub API 未认证额度在调研中途耗尽（core remaining=0），元数据改由仓库 HTML 内嵌 JSON 与 `commits/<branch>.atom` 订阅源提取；文件内容经 `raw.githubusercontent.com` 逐份打开读取。
3. **事实卡字段**：真实 URL、许可证（含许可证文件路径）、最近提交/发布、star 与 issue 活跃度、测试与 CI、目录结构、是否确定性（有无 LLM 参与断卦/断命）、流派处理、书证可追性、发布通道、数据来源。
4. **不做的事**：未安装、未运行任何候选项目；未复制其代码、表或断语；替代仓库的"自述正确性"未被 Yi 的基准集复验，卡片中的能力描述按"项目自述 + 仓库文件可核"两层标注。

## 2. 事实卡

### 2.1 divicast（候选 1：八字+六爻统一排盘库）

| 字段 | 核验结果 |
|---|---|
| 真实 URL | PyPI: https://pypi.org/project/divicast/ ；GitHub: https://github.com/wangsquirrel/divicast |
| 许可证 | MIT；仓库 `LICENSE` 文件：`https://github.com/wangsquirrel/divicast/blob/main/LICENSE`（原文头部 "MIT License"）；PyPI `license` 字段为完整 MIT 全文 |
| 最近提交 / 发布 | 仓库 push 2026-11-12（最近提交：Merge PR #2，2026-11-12 13:09 UTC）；PyPI 发布：0.1.1（2025-09-29）、0.2.3（2026-04-22）、0.2.4（2026-09-18）；GitHub Releases 4 个 tag（v0.1.1、v0.2.1、v0.2.2、v0.2.3） |
| 活跃度 | star 6；open issues 0；语言 Python；未归档；仓体量约 373 KB |
| 测试与 CI | 测试目录 `tests/`（16 个 `test_*.py` 文件，含 `test_sixline_contract.py`、`test_birth_chart_analysis.py` 等），夹具 `tests/fixtures/`（`sixline_reference.json/.md`、`bazi_mcp_goldens.json`）；CI：`.github/workflows/ci.yml`（push/PR 触发，uv 安装、`unittest`、跑两个 examples）；发布流：`.github/workflows/publish.yml`（tag `v[0-9]*` 构建，OIDC trusted publisher 发 PyPI） |
| 目录结构要点 | 单包 `src/divicast/`：`base/`（symbol）、`entities/`（ganzhi/pillars/wuxing/liushen/…）、`birth_chart/`（birth/analysis/geju/output/…）、`sixline/`（casting/divinatory_symbol/output）、`time_utils.py`、`hex.json`；`docs/`（bazi/sixline/domain_values/known_issues）、`examples/`、`terms.md` |
| 是否确定性 | 排盘路径纯规则、库内无网络/无 I/O；仅当三种摇卦记录输入全缺省时模拟三枚公平硬币（随机，权重 1:3:3:1），显式输入则确定性复现。源码抽查未发现 openai/anthropic/gpt/prompt 调用；库边界明确**不含断卦结论生成**，六爻模块自述"只出排盘事实层/卦盘结构层，不是最终断卦裁决层" |
| 流派处理 | 仅晚子时日界暴露为 `calc_rules={"zi_hour": …}`：默认 `default_next_day`，可选 `lunar_sect2_day_same`（Tyme 流派 2）；神煞变体未做流派配置；八字默认流派不变。规则校验分散是其自陈已知问题 |
| 书证可追性 | 六爻基准夹具 `sixline_reference.md` 逐项注明出处：《增删卜易》八卦各宫全图（wikisource）、《卜筮正宗》卷一、香港天文台 2026 年历；并明确"基准检查排盘与输入协议，不是预测命中率测试"。八字侧未见同等逐条书证链 |
| 发布通道 | PyPI（`pip install divicast`）；源码包经 `uv build` 构建；无 npm/单文件通道 |
| 数据来源 | 历法依赖 `tyme4py==1.3.4`；其余实体/纳甲表在包内 `hex.json` 与源码字面量；类型依赖 `pydantic>=2.11.9`，渲染 `rich==14.0.0` |
| 任务点核验：标准 JSON API | 两科均提供 `to_standard_format(...)` 标准输出模型；六爻输出模型 `StandardDivinatorySymbolOutput`，顶层含 `yaogua/line_values/casting/calendar/time/bazi/…`；随包 `sixline/schema.json` 与模型同步维护，旧 JSON 缺字段保持未知、不补造 |
| 任务点核验：调用方先归一化时间 | 库**不做**时区、地点、真太阳时换算；只接受 naive datetime，传入 aware datetime 直接拒绝；README 与六爻模块文档均要求调用方先完成时区/经度/真太阳时归一化再传入；历法节气时刻以 UTC+08:00 为基准，口径由调用方负责 |
| 任务点核验：monorepo/包结构 | 是**单包双模块**（一个 PyPI 包内含 sixline 与 birth_chart 两个子域），不是两个独立包；两科共享 `FourPillars`/`SixtyJiazi` 实体；包内未设跨科"合参"分析层 |

### 2.2 liuyao-engine（候选 2：确定性六爻引擎，跨实现交叉验证，无 AI 解读）

> **短链状态**：`http://www.shturl.cc/d9ccd6f7d7813f3a9591061887d3ce01` NXDOMAIN，未核验成功。
> **替代定位（主匹配）**：`yaomancy/liuyao-engine` —— 名称、"确定性 / 交叉验证 / 无 AI 解读"描述与任务提示高度吻合，已打开核验。
> **替代定位（次匹配）**：`Ariakitty/liuyao-engine` —— 规则同源但解读环节含 AI 框架，仅作对照。

#### 2.2.1 yaomancy/liuyao-engine（主匹配）

> **复核日期 2026-11-21**：经 GitHub API（repo 元数据、contents、commits、actions/runs、releases、tags）与
> 24 个 `.py` 源码逐文件扫描实时核到；核不到的单项在表内注明，不补造。复核环境网络已恢复，无 DNS／SSL／超时失败。

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/yaomancy/liuyao-engine |
| 许可证 | **核到** Apache-2.0：`LICENSE` 为 Apache 2.0 原文（API `/license` SPDX `Apache-2.0`；`pyproject.toml` `license = "Apache-2.0"`，`license-files = ["LICENSE", "NOTICE", "licenses/*"]`）；署名文件 `NOTICE`（Copyright 2026 Jincheng Xie，by Yaomancy）；第三方 MIT 署名两件全文在 `licenses/`（`najia-LICENSE.txt`、`yigram-najia-rules-LICENSE.txt`） |
| 最近提交 / 发布 | **核到**：创建 2026-06-29T20:27:13Z；最近提交 `a8659bdf` 2026-11-20T15:36:07Z（Merge PR #3 `fix/huitou-jin-tui`），`pushed_at` 2026-11-20T15:36:08Z；`/releases` 为空（**无 GitHub Release 条目**），存在 tag `v0.1.0`。（旧记 2026-11-05 04:08 UTC 已过时，本次以 API commits 为准） |
| 活跃度 | **核到**：star 10；open issues **0**（API 可取到，旧记"受限未取到"过时）；语言 Python；未归档 |
| 测试与 CI | **核到**：`tests/` 下 **12 个** `test_*.py` 加 `__init__.py`（calendar／calendar_tz／cast／chizhi／differential／feifu／gua_page／gua_relations／guaxiang／hexagram／reading／relations）；CI `.github/workflows/ci.yml` 两 job——`lint`（Ubuntu，Python 3.12，`ruff check .` + `mypy liuyao`）与 `test`（matrix 3.11/3.12/3.13，`pytest`，含 najia 差分交叉校验）；最近 **5 次** workflow run 全部 `completed / success`（最近 push `a8659bdf` success）。**未复核到**：旧卡"README 称覆盖率门槛 90%"一句，本次抓到的 README/pyproject 片段未见该门槛原文（dev 依赖含 `pytest-cov`），存疑不记为事实 |
| 目录结构要点 | **核到**：`liuyao/`（引擎包 11 模块：`__init__/analysis/calendar/cast/chizhi/gua_page/gua_slug/guaxiang/hexagram/reading/relations`）、`tests/`、`cases/`（`hexagram-json-contract.md`、`regression-cases-draft.md`）、`data/`（`liuyao-glossary.json`、`yigram-najia-tables.json`、两份 ctext 公有领域古籍全文）、`licenses/`、`NOTICE`、`docs/DESIGN.md` |
| 是否确定性 | **核到**：24 个 `.py` 源码扫描 `openai/anthropic/cohere/llm/gpt/claude/gemini/deepseek/moonshot/qwen/api-key/prompt` 等痕迹 **0 命中**；README 自述"纯规则、零网络、可逐项回归验证""No AI, no network, no I/O""引擎只负责一切硬事实，不含任何 AI 解读"；`toss()` 用 CSPRNG 摇卦，显式输入则复现 |
| 流派处理 | 明确"装卦遵《卜筮正宗》、断法遵《增删卜易》；神煞不进核心逻辑；**不混派**"；流派边界写进 NOTICE 方法论条 |
| 书证可追性 | 交叉验证参考：`najia`(MIT)、`yigram-najia-rules`(MIT)，`data/yigram-najia-tables.json` 派生自后者并在 NOTICE 登记；古籍《卜筮正宗》《增删卜易》为 ctext 提取的公有领域全文，现代校评/整理本不含于库 |
| 发布通道 | **核到**：`pyproject.toml` name `liuyao-engine`，version `0.1.0`，hatchling 构建；wheel `packages = ["liuyao"]`，sdist `exclude = ["/data/*.txt"]`（ctext 古籍全文不打进包）；安装 `pip install git+https://github.com/yaomancy/liuyao-engine`；PyPI 检索 `liuyao-engine`／`liuyao_engine`／`yaomancy-liuyao` 均 **404**，未上 PyPI |
| 数据来源 | **核到**：运行时依赖仅 `sxtwl>=2.0.6`(MIT)；dev 依赖 `pytest`／`pytest-cov`／`ruff`／`mypy`／`lunar-python>=1.3.0`(MIT)／`najia>=0.0.9`(MIT，差分 oracle)；其余查表在 `liuyao/` 与 `data/` 表内 |
| 契约文件 | `cases/hexagram-json-contract.md` 定义卦盘 JSON 契约。**未逐一复核**：旧记公共 API `toss / compute_four_pillars / cast_chart / build_reading` 四个入口名，本次未取包导出清单逐一比对，保留旧述待后续复核 |

#### 2.2.2 Ariakitty/liuyao-engine（次匹配，对照用）

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/Ariakitty/liuyao-engine |
| 许可证 | 仓库存在 `LICENSE`（HTML 侧栏链接 `/Ariakitty/liuyao-engine/blob/main/LICENSE`）；未逐份解析许可证类型 |
| 最近提交 / 活跃度 | 创建 2026-08-10；最近提交 2026-08-10；star 0；未归档 |
| 测试与结构 | 自带 `test.js` 固定卦例验收；`framework.md` 附纳甲/八宫/世应/六神/旬空五表复核清单；Node 18+ 纯 JS，CLI `cli.js`，浏览器 ESM `liuyao.browser.mjs` |
| 确定性与流派 | 装卦零发挥、同投复现；历法按节换月；规则依《增删卜易》《卜筮正宗》，纳甲另对照《易冒》，分歧并列各家。**与主匹配的关键差异**：解读环节设有"AI 戴着镣铐解卦"十三条输出规范，并提供在线 AI 解卦 API——LLM 处于解读链路内，不符合"无 AI 解读"口径 |
| 书证 | `framework.md` 每节标注经典出处；自校清单随附 |

### 2.3 liuyao-divination（候选 3：Agent Skill + 确定性引擎 + HTML 报告，《增删卜易》体系）

> **短链状态**：`http://www.shturl.cc/d26eaf8948f61a4d81492b99577e37ac` NXDOMAIN，未核验成功。
> **替代定位（主匹配）**：`Johnson-Jia/liuyao-divination` —— Skill + Python 排盘引擎 + HTML 报告生成器，与任务提示吻合。
> **替代定位（次匹配）**：`rgvsp1993-commits/liuyao-divination` —— 纯 Claude Code Skill，无可独立运行的确定性引擎与 HTML 报告。

#### 2.3.1 Johnson-Jia/liuyao-divination（主匹配）

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/Johnson-Jia/liuyao-divination |
| 许可证 | MIT；`LICENSE`：`https://github.com/Johnson-Jia/liuyao-divination/blob/main/LICENSE`（Copyright © 2026 Johnson） |
| 最近提交 / 发布 | 创建 2026-07-17；最近提交 2026-11-06 03:03 UTC；未见独立 Release |
| 活跃度 | star 12；未归档 |
| 测试与 CI | `tests/` 黄金用例测试（`python -m pytest tests/`，断言引擎复现手工精析卦例的每条结论，含暗动 vs 日破、入墓化退、空亡等关键判别）；**未在 `.github/workflows/` 检索到 CI 工作流**（ci/test/publish 均 404） |
| 目录结构要点 | `skill/liuyao-divination/SKILL.md`；`references/`（13 册技法参考）；`src/liuyao/` 排盘引擎包 + `src/paipan.py` CLI；`tools/generate_report.py`（HTML 卷宗风格报告）、`tools/extract_panji.py`；`examples/` 已验卦例 JSON；`data/zhouyi.json`（64 卦辞 + 385 爻辞公有领域原文）；`docs/` |
| 是否确定性 | 排盘/纳甲/六亲/空亡/暗动/化退/墓库/三合六合等机械判定由程序计算；**推理与断语由 LLM 按 SKILL.md 流程填充**（overview/sections/verdict/summary）。即"机械层诚实、解读层交模型"的双层结构；引擎本身确定性，断语层不在引擎内 |
| 流派处理 | 自述"主流综合派（沿《增删卜易》一脉）"；reference 分册覆盖用神、旺衰、动静暗破、进退神、三合六合、墓库、应期等；方法论分歧要求先开 issue 讨论 |
| 书证可追性 | `data/zhouyi.json` 收公有领域卦爻辞；卦例库为人工精析样本；技法文档未逐条挂古籍出处链接 |
| 发布通道 | 仓库克隆 + 软链/复制到 `~/.claude/skills/`；无 PyPI/npm 包；报告产物落 `outputs/` |
| 边界声明 | README 自陈"六爻是传统文化与占卜术，不是科学；卦象描述的是势、象、时机，不是事实预测"，要求理性参考、不替代现实决策 |

#### 2.3.2 rgvsp1993-commits/liuyao-divination（次匹配，对照用）

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/rgvsp1993-commits/liuyao-divination |
| 许可证 | README 声明 MIT，但**仓库内未检索到 LICENSE 文件**（HTML 无 LICENSE 链接，raw 404）；许可状态按"宣称 MIT、无许可证文本"处理 |
| 最近提交 / 活跃度 | 创建 2026-02-25；最近提交 2026-02-25；star 21；未归档 |
| 测试与结构 | 无测试目录、无 CI；结构为 `.claude/skills/算卦/`：`SKILL.md` 导演脚本 + `references/`（纳甲表/世应表/六亲/六神/卦辞/爻辞/断卦核心与进阶） |
| 是否确定性 | **排盘由 LLM 读表完成**，无可独立运行的计算引擎；起卦、装卦、断卦全流程在 Skill 指令内由模型执行；不满足"确定性引擎"要求 |
| 流派与书证 | 卦辞出《周易本义》，断法出《增删卜易》，纳甲溯京房易学；`gua-ci.md/yao-ci.md` 收原文 |

### 2.4 八字类候选（候选 4：source-traceable / lineage-aware / typed core / MCP 适配 / 边界警告）

> **短链状态**：`http://www.shturl.cc/7040fed699f3f6fd59853ff0d4b3e414` 与 `http://www.shturl.cc/b393a9e2a6e3ac3b3119e549505c30ca` 均 NXDOMAIN，未核验成功。
> 下列 5 个仓库按名称与描述替代定位并逐份打开核验。

#### 2.4.1 SihyeonJeon/legend-saju

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/SihyeonJeon/legend-saju |
| 许可证 | 代码 Apache-2.0（README 徽章 `code-Apache--2.0`，`LICENSE` 根文件）；数据许可单列 `DATA_LICENSES.md`，另有 `THIRD_PARTY_NOTICES.md`；HTML 侧栏许可链接指向 `/blob/main/DATA_LICENSES.md` |
| 最近提交 / 活跃度 | 创建 2026-08-23；最近提交 2026-08-24 15:21 UTC；star 0；未归档 |
| 测试与 CI | README：`npm test`、`npm run build`、`npm run demo`、`npm run benchmark`；CI 徽章指向 `.github/workflows/ci.yml`；`docs/PARITY.md` 记录优化前后 144 组合字节级一致 |
| 目录结构要点 | TypeScript 5.7、ESM only；引擎入口 `resolve()`/`analyze()`/`query()`；MCP 包 `bin/legend-saju-mcp.js`；`plugins/legend-saju/`（Codex 插件，含 MCP 配置 + 自然语言指引）；`data/`（777 条依据、术语表、宫通保鉴表、大六壬 720 局表、姓名学观测等）；`docs/`（METHODOLOGY/CAPABILITIES/PARITY/HOW_IT_WAS_BUILT） |
| 是否确定性 | 自述"计算路径模型调用 0 次"：同一输入无 LLM 参与即得同一计算结果；卡片解读文案与分数由宿主模型写入 `narrative/text` 字段，并在卡片上标注解读主体；MCP 自身不依赖 OpenAI/Anthropic key |
| 流派处理 | 不同流派（如命理观法、紫微四化表）**各自结果并列保留**，不压成单一综合分；`evidence`/`claims`/`conflicts` 分层返回；拒绝用一个总分抹平多体系依据 |
| 书证可追性 | 每条功能记录成熟度、依据角色、流派、出处 ID、缺失维度；`legend_saju_manifest` 工具可查当前引擎在册算法/出处/数据范围；`outputMode: evidence` 返回 claim、计算结果、知识资产、原文、出处 |
| 发布通道 | 远程 HTTP MCP（托管端点）+ 本地 STDIO；`claude mcp add` / `codex mcp add`；源码 `npm ci && npm run build`；README 未列 npm 包名 |
| 数据来源 | 包内知识资产本地运行，无远程数据库/隐藏检索；姓名学观测 9,495 件、81 数等均注明原典范围 |
| 与 Yi 边界的冲突点 | **跨命·卜·相多体系合一引擎**（命理/紫微/奇门/大六壬/铁板神数/姓名学/解梦），广度上与 Yi 两科零耦合、无合参层的铁律相冲突；其 lineage/证据分层思路可借鉴，体系广度不可复制 |

#### 2.4.2 AmsonntagChow/zhiji-bazi

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/AmsonntagChow/zhiji-bazi |
| 许可证 | Apache-2.0；`LICENSE`（Apache 2.0 原文）+ `NOTICE` |
| 最近提交 / 活跃度 | 创建 2026-08-13；最近提交 2026-08-14 06:51 UTC；star 0；未归档 |
| 测试与 CI | `bun test`（历法、立春换年、晚子时、时差方程、端到端）；`bun run typecheck`；type declarations 随源码 |
| 目录结构要点 | TypeScript 核心 `src/index.ts` 及分层函数：`computeChart / buildBaZiFromDate / buildBaZiFromPillars / correctToTrueSolarTime / equationOfTime / determineStrength / analyzePattern / analyzeYongShen / lunarComponents`；MCP `mcp/server.ts` |
| 是否确定性 | "只做计算，不生成解读文案，也不做任何预测"；运行时唯一依赖 `lunar-javascript`；无模型调用 |
| 流派处理 | 明确四层可信度：①历法四柱（唯一解，可对天文数据）②真太阳时（唯一解）③身强弱（开始有立场）④格局用神（各派口径差别大，本仓只实现一种算法口径）；自陈从格判定有已知假阳性、阈值是调出来的不是推导的、无跨实现一致性保证 |
| 书证可追性 | 未挂古籍条文链；局限与选择理由写在代码注释与 README"已知局限"节 |
| 发布通道 | npm 包 `zhiji-bazi`；MCP 包 `zhiji-bazi-mcp`（stdio 与 HTTP 双入口，HTTP 默认 8787、限流 60 次/分）；另提供托管端点 |
| 输入归一化 | `computeChart({birthDate, timeZone, isMale})`；真太阳时校正要求经度 + 标准偏移（须先剥离夏令时）；晚子时日柱归属给三种规则 |

#### 2.4.3 openfate-ai/bazi-engine 与 openfate-ai/openfate-mcp

| 字段 | bazi-engine | openfate-mcp |
|---|---|---|
| 真实 URL | https://github.com/openfate-ai/bazi-engine | https://github.com/openfate-ai/openfate-mcp |
| 许可证 | MIT（`LICENSE`，Copyright © 2026 OpenFate Engineering） | MIT（`LICENSE`，同署名） |
| 最近提交 / 活跃度 | 创建 2026-03-23；最近提交 2026-09-20 20:43 UTC；star 12 | 创建 2026-06-17；最近提交 2026-09-20 21:39 UTC；star 162 |
| 测试与 CI | `npm test`；自述 100+ 历法回归案例（24 节气分钟级、早晚子时、极端经度/半时区、历史 DST、世纪边界、大运、交互拓扑等） | 包内封装 bazi-engine 与 true-solar-time；MCP 服务本身测试未单列 |
| 目录结构要点 | 纯计算包 `@openfate/bazi-engine`：`calculateBaziChart / detectInteractions / generatePillarsFromSolar`；输出 `pillars/dayMaster/daYun/interactions/solarTimeInfo/calendar/metadata` | MCP 服务 `@openfate/bazi-mcp`：npx 启动；可打包 `.mcpb` 自包含 bundle，可发 Smithery |
| 是否确定性 | 数据层确定性；原始关系层**不返回权重/分数/能量/旺衰/格局裁决**；合冲只标 `transformationStatus: NOT_EVALUATED`， Presence 不能成化；解读由上层模型另做 | 同左：让模型调用可靠计算引擎，而不是心算历法 |
| 流派处理 | `dayBoundaryMode`：`MIDNIGHT_00`（默认）/ `ZI_HOUR_23`；交互类型八类（冲/合/半合/三合/方局/刑/破/害），半合只用八大爷局对；刑的三合条件保留原策略，不加分派变体 | — |
| 书证可追性 | 工程可审计性元数据：大运起运 `timing` 回执（出生/交节 UTC 时刻、区间、口径、取整）；`metadata.dstOffset` 回写解析结果；非书证链 | 同引擎 |
| 发布通道 | npm `@openfate/bazi-engine` | npx `@openfate/bazi-mcp`；`.mcpb`；Smithery 发布通道 |
| 数据来源 | `lunar-javascript`（节气/干支）、`@openfate/true-solar-time`（经度 + Meeus 时差方程） | 依赖上述两包 |
| 版本化回执 | 大运起运口径版本：`LEGACY_SHICHEN_V1`（默认，升级不静默移动既有交节日期）opt-in `DAYUN_SECOND_V2`（秒级物理区间 + 三日折一年）；V2 拒绝模糊/不存在的 IANA 墙钟时间；缺输入时旧标量字段保留、`timing.status: UNAVAILABLE` 并给原因与 fallbackVersion | — |

#### 2.4.4 ruthless-coder-ai/four-pillars-claude-skill

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.com/ruthless-coder-ai/four-pillars-claude-skill |
| 许可证 | MIT（`LICENSE`，Copyright © 2026 ruthless-coder-ai） |
| 最近提交 / 活跃度 | 创建 2026-07-02；最近提交 2026-07-23 19:50 UTC；star 0；未归档 |
| 测试与 CI | README 未列测试套件；`scripts/chart.py` 可独立于 Claude 运行，输出结构化 JSON（四柱/藏干/十神/神煞/大运/流年/`notes` 边界警告数组） |
| 目录结构要点 | `SKILL.md`（触发词 + 流程 + 边界）、`scripts/chart.py`、`references/`（fundamentals/analysis/topics/voice） |
| 是否确定性 | 历法计算全部进脚本（`lunar-python`），模型只做解读；脚本不依赖 Claude；节气分钟级、真太阳时（经度 + 时差方程 + 出生时实际 UTC 偏移，含 DST）；自述与独立实现 sxtwl 交叉核验 |
| 流派处理 | Ziping 法步骤编码为可执行参考；十神译为面向零背景读者的原型名；不做合盘裁决、择日、姓名评分、风水 |
| 边界警告（重点） | 临近节气换柱、校正时间临近两小时柱界、23:00–01:00、午夜 crossing 全部标记； genuinely 模糊时给两版盘；时辰未知 → 三柱并明示哪些结论失去分辨率；性别未知不默认大运方向，两方向并列；"绝不猜测" |
| 可信度分层 | 输出分两区：The Chart（脚本事实，可在任意排盘器复核）/ The Reading（解读，每条判断暴露链路：卦盘事实 → 经典读法 → 推断）；置信三档：computed fact / standard reading / interpretive judgment；另设反 Barnum 规则与硬话克制流程（禁死期/厄运断言） |
| 发布通道 | 仓库克隆到 `~/.claude/skills/`；`pip install lunar-python`；无包管理器通道 |

### 2.5 Agent Skill 工程经验（候选 5）

> **短链状态**：`http://www.shturl.cc/63ef8a5a0abad7ecd72cba66402793f2` 与 `http://www.shturl.cc/83a03a15b8696816fe5ff126f5a554d5` 均 NXDOMAIN，未核验成功。
> 下列为按概念检索到的替代证据，分"已打开核验"与"仅搜索摘要旁证"标注。

| 概念 | 替代证据与结论 | 核验状态 |
|---|---|---|
| 描述即路由契约 | GitHub Docs：`description` 必填，写"做什么 + 何时使用"；Copilot 根据用户请求与技能描述决定是否调用。Anthropic 工程博客：启动时把每个技能的 `name/description` 预载进系统提示，description 是匹配请求、决定是否触发的字段 | 已打开（GitHub Docs §2.6；Anthropic 工程博客 §2.5） |
| SKILL 精简 / 渐进披露三级 | Anthropic 工程博客：**L1 元数据**（name/description，常驻上下文）→ **L2 指令**（触发后读入 SKILL.md 正文）→ **L3 捆绑文件**（reference/脚本/示例，按需导航）。平台 Docs 旁证：SKILL.md 正文建议 <500 行，接近上限即拆文件；示例要具体、引用文件一层深、术语一致 | L1–L3 已打开核验；500 行上限等细则仅搜索摘要旁证（platform.claude.com SSL 握手失败） |
| 三级评测 | 旁证一（路由/工具/合规分层评测实践）：评测至少分三档——否决项（越权/泄露/不可逆动作未确认）不进平均、直接设门槛；任务成功项（路由正确/检索命中/工具参数正确/目标达成）分场景统计；体验效率项（相关性/轮次/延迟/成本/满意度）前两档过线后才谈。旁证二：CAR-bench 类评测区分 Base / Hallucination（能力边界感知）/ Disambiguation（歧义消解）三类任务，并以 Pass^k / Pass@k 报告一致性 | 三档分层为产品评测文章旁证；CAR-bench 为 arXiv 旁证；未在候选仓库中见到与 Yi 古籍对齐分同构的三级评测实现 |
| 路由冲突测试 | Microsoft `ai-agent-eval-scenario-library` 的 `trigger-routing` 场景：面向主题域重叠、触发词相近的多个技能，验证路由到正确主题，或在真正歧义时主动请用户澄清；测试方法分 Capability Use（上下文可定时选中正确主题）、Compare Meaning（消歧提示是否清晰、选项是否得当）、General Quality；要求为"上下文可定"与" genuinely 歧义"两类各备用例 | 场景文件已打开核验：`https://github.com/microsoft/ai-agent-eval-scenario-library/blob/main/capability-scenarios/trigger-routing.md` |
| 技能库规模化路由风险 | arXiv 旁证（The Scaling Laws of Skills in LLM Agent Systems）：单步路由准确率随技能库规模对数衰减；错误从局部技能竞争演变为跨族漂移，以及被过度泛化的"黑洞技能"捕获；命名、粒度、暴露面与执行状态决定规模是扩展能力还是放大故障 | 论文摘要旁证，未读全文 |

### 2.6 官方 Skill 目录 / 元数据规范（候选 6）

#### 2.6.1 GitHub Docs：Add skills to GitHub Copilot（云 Agent）

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://docs.github.com/es/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills |
| 核验状态 | 页面打开成功（703 KB HTML），正文为西班牙语版规范，要点已逐条提取 |
| 目录位置 | 项目级：`.github/skills/<skill-name>/`；个人级：`~/.copilot/skills/<skill-name>/`；子目录名小写、连字符替代空格 |
| 必填文件 | 必须命名 `SKILL.md`；Markdown + YAML frontmatter |
| 元数据字段 | `name`（必填：唯一标识，小写连字符，通常与目录名一致）；`description`（必填：做什么 + Copilot 何时应使用）；`license`（可选：技能适用许可说明）；`allowed-tools`（可选：预批准免逐次确认的工具；shell/bash 须谨慎，未列工具每次请求确认） |
| 捆绑资源 | 脚本/示例/其他资源放技能目录内，由 SKILL.md 引用；示例结构 `.github/skills/image-convert/├── SKILL.md └── convert-svg-to-png.sh` |
| 安装与溯源 | `gh skill search / preview / install / update`；安装时溯源元数据写入 SKILL.md frontmatter（源仓库、ref、树 SHA），`gh skill update` 据此检查上游变更 |
| 路由行为 | Copilot 按请求与技能描述选择技能；选中后 SKILL.md 注入 Agent 上下文，技能再使用目录内脚本/示例 |

#### 2.6.2 GitHub Blog：Build once, run on any agent — a practical guide to agent skills

| 字段 | 核验结果 |
|---|---|
| 真实 URL | https://github.blog/ai-and-ml/github-copilot/build-once-run-on-any-agent-a-practical-guide-to-agent-skills/ |
| 作者 / 日期 | Andrea Griffiths，2026-11-12（GitHub Universe 2026 议题整理稿） |
| 核心定义 | Agent skill 是以 `SKILL.md` 为中心的版本化目录，描述何时、如何做一项可重复的任务；指令可跨 Agent 共享，但工具、凭证、权限仍由运行宿主提供 |
| 单技能边界 | 一个技能对应清晰的 job/input/output；示例 Proof Agent 用独立校验器复核 AI 生成结果，原则"自我校验不是校验" |
| 多技能协作 | 各技能职责单一，共享一份解析后的 manifest（项目名/库/平台/框架），各自不重复发现上下文；改一步只动一个技能 |
| 配置与技能分离 | 项目名、库、约定不硬编码进技能；仓库发现的细节要可审阅、由人确认；可移植性自测：另一团队能否带自己的 manifest 复用这些技能而不改写 |
| 共享执行路径 | 相关技能共用同一适配器/入口访问平台，不各自写连接与查询逻辑；manifest 选引擎，宿主提供接入与权限 |
| 审批与校验 | 流程各阶段设人工检查点；校验结果与合并门槛放在仓库 CI 规则里；示例校验器返回 PASS/FAIL/PARTIAL 并须引用变更文件中的证据 |
| 跨客户端打包 | 以 `skills/*/SKILL.md` 为单一真源，打包脚本生成各客户端文件：`.claude-plugin/plugin.json`（Claude Code）、`.cursor-plugin/plugin.json`（Cursor）、`.github/agents/*.agent.md`（GitHub Copilot）；脚本带 `--check` 模式进 CI；装后验证：客户端识别技能、加载引用、可用所需工具、返回技能要求的证据 |

## 3. 经验 → Yi 现状 → 采纳决策对照表

> 图例：采纳＝可直接落地；部分采纳＝取其一层、限定边界；拒绝＝不引入，附风险判断。
> Yi 现状依据：`AGENTS.md`、`CONTRACT.md`、两科 `data/rules/` 与 `eval/`、`kernel/`、`devkit/`、`dist/`、`workspace/skills/` 现行结构（已核对路径存在）。

| # | 外部经验（来源卡） | Yi 现状 | 决策 | 理由与风险判断 | 落地位置（文件 / 批次建议） |
|---|---|---|---|---|---|
| 1 | **单内核 + 适配器**：引擎计算核心与展示/接入层分离；openfate 引擎包只出数据，MCP/CLI 是外层适配；divicast 两科共享 `FourPillars` 实体（§2.1/§2.4.3） | Yi 已有 `kernel/`（common + variants）单一真源，两科 `core/yishu_core/` 为生成物，`devkit/shared/` 12 件共享件由同步脚本把关；四段契约 `chart→analyze→narrate→render` 层间键白名单在 `layer_contract.json` | **部分采纳** | 方向一致，无需再建"内核+适配"二层；**拒绝**以外部项目为蓝本在两科之外另抽共享实体包——那会形成第二套真源，与 `kernel/sync_kernel.py --check` 的字节比对口径冲突。可借鉴其表述纪律：适配层不得回灌结构层断语 | 现状保持；如补文档，在 `CONTRACT.md` 适配器/边界条注明"接入层只读内核产物"；不改 `kernel/` |
| 2 | **MCP / CLI / Skill 三层接入**：legend-saju 远程 MCP + stdio + 插件指引；openfate npx / `.mcpb` / Smithery；zhiji stdio + HTTP（§2.4） | Yi 现三层边界：L1 源码 `Yi/`、L2 发布面 `Yi/dist`（zip + manifest + SHA256SUMS + VERSION）、L3 运行区 `Yi/workspace`（config/inbox/out/logs/state/skills/bin）；技能件在 `workspace/skills/{bazi,liuyao}/SKILL.md` 与 `dist/{bazi,liuyao}-skill/SKILL.md` | **部分采纳** | 现状 CLI + Skill 两层已闭环；**不新建常驻 MCP 服务端**：会引入网络/凭证/进程生命周期负担，且超出两科交付面。可在发布面预留"MCP 适配描述位"：若未来接 Agent 宿主，只做只读 JSON 出口，不扩运行时权限 | P2：`dist/` 打包清单与 `workspace/README.md` 记录可选适配出口；不新增服务进程 |
| 3 | **统一输入归一化**：divicast 只收 naive datetime、aware 拒绝、真太阳时/时区交调用方；zhiji/legend 把时间口径写进审计元数据；four-pillars 未知时辰不猜、出候选/三柱（§2.1/§2.4.2/§2.4.4） | Yi 已有 `--datetime/--date/--hour-branch/--period/--calendar`，农历 rc=2 拒绝；`chart` 顶层 `input_status` 标记未知时刻（未知不产时柱、不强强弱、不造喜用） | **采纳（强化）** | 与现行口径一致；可补强一点：把"时间基准/日界/节气口径"作为输入元数据随盘输出（对应 divicast `calendar.{time_basis,year_boundary,month_boundary,day_boundary,zi_hour,pillar_source}`、openfate `metadata.dstOffset`），避免下游把缺省口径当成已核口径。风险低，纯元数据增补 | P1：两科 `chart` 输出 schema 与 `layer_contract.json` 白名单增补时间口径字段；`eval/` 补对应夹具 |
| 4 | **结构化警告**：four-pillars `notes` 数组收边界警告；openfate 回执 `status: UNAVAILABLE` + reason + fallbackVersion；legend `blockedSystems`/`blocked` 路径；zhiji 错误输入结构化返回（§2.4.4/§2.4.3/§2.4.1） | Yi 有 `input_status` 与流派未实现 rc=2；警告目前散在脚本消息与文档，未形成机读枚举 | **采纳** | 把边界警告做成结构化枚举（如 `borderline_solar_term / hour_boundary / zi_hour_ambiguous / unknown_time / missing_gender`），随盘带出，渲染层与 Skill 引用同一字典；避免文案层各自发挥。风险：枚举要进契约白名单，否则层间越界 | P1：两科 `data/rules/` 增 `warnings.json`（枚举 + 文案指针）；`layer_contract.json` 输出白名单同步；`dev_tools/` 加机读校验 |
| 5 | **lineage profile（出处与流派可追溯）**：legend-saju 每条 claim 带成熟度/角色/流派/出处 ID/缺失维度；openfate 大运回执带口径版本与取整；zhiji 四层可信度标注（§2.4.1/§2.4.3/§2.4.2） | Yi 已有 `divergences.json`（八字 26 / 六爻 35，kind 五分）、`schools.json`（各 5 profile，默认唯一 implemented），`analyze --profile` 显式可追溯、registered 未实现 rc=2 | **部分采纳** | 谱系追溯骨架已在；可补的是**输出侧 lineage 字段**：每条规则结论回指规则 ID + profile + 书证位置（对应 legend 的 evidence ID）。**拒绝**跨体系谱系合参（legend 把命/卜/相冲突并列成综合 dossier 的做法）——那是 Yi 铁律禁止的合参层。风险：lineage 只能挂已登记规则，不得由引擎反推基准（§3.4 纪律） | P1：`rule_registry.json`/输出模型补 lineage 三元组（rule_id, profile, source_ref）；`eval/` 核验 lineage 不空 |
| 6 | **跨实现交叉验证**：yaomancy 对 najia + yigram 差分预言机、sxtwl + lunar-python 双库历法校验；four-pillars 对 sxtwl 复验；divicast 4096 种动静组合回归（§2.2.1/§2.4.4/§2.1） | Yi 回归以古籍案例对齐分为主（tune 61 / holdout 298 八字；六爻 288 案）；dev_tools 自检夹具走临时目录 | **部分采纳** | 可引入"对独立实现差分"的夹具范式：历法/干支锚点可对公开独立库跑差分，作为古籍基准之外的第二道结构校验。**门槛**：外部库先过许可证审计（MIT/Apache 登记 NOTICE），差分结果只作结构旁证，不回填 expected；不得为差分过关写私有别名。风险：外部库口径偏差可能污染判断，差分失败先判责任方（数据 vs 引擎，见 AGENTS §二） | P2：`dev_tools/` 增 `crosscheck/` 范式夹具（临时目录、只读外部库）；先历法/旬空锚点，不扩到断语 |
| 7 | **版本化规则表 / 向后兼容回执**：openfate 大运口径 `LEGACY_SHICHEN_V1` 默认、opt-in `DAYUN_SECOND_V2`，升级不静默移动既有日期；divicast `calc_rules` 按次选日界；zhiji 晚子时三规则（§2.4.3/§2.1/§2.4.2） | Yi 规则口径在 `rule_registry.json` 与 `divergences.json`；规则变更走 CHANGELOG 登记，新旧读数不可比时必须声明（AGENTS §四.4） | **采纳** | 把"规则口径版本号"带进输出元数据：同一规则表演进时，旧盘默认旧口径、新口径显式 opt-in，回执带 fallback 与版本。与现行"基线只准前进、变值逐条解释"一致；风险低，属元数据纪律补强 | P1：两科规则输出加 `rule_set_version` 字段；`sync_*` 脚本与 CHANGELOG 模板同步登记 |
| 8 | **发布包最小化**：divicast 古籍全文不打进 sdist/wheel；openfate/yaomancy 数据资产与运行包分离；Yi 现状两科 zip 排除案例库/缓存/开发门/台账/sources；入包文件数与排除面条目不钉死——跑 `python devkit/build_release.py --subject both` 后读 `dist/manifest.json` 的 `files`（入包清单）与 `excluded`（排除面登记，含 `path`/`reason`），解压自检四段（§2.1/§2.2.1） | 已对齐最小可跑面；发布面 `dist/` 与运行区 `workspace/` 根锚定 gitignore | **采纳（复核）** | 借 yaomancy/divicast 的明确做法复核 Yi 排除面：评测夹具/基准真值、开发门、台账、sources 不进发布包；发布包内只留引擎、规则表、Skill 与运行时所需。风险：排除面漏一项就会把案例库或开发夹具带到用户侧，须由 manifest 机器断言 | P0：跑一遍 `dist/` 打包自检，逐条核对 `manifest.excluded` 排除面与 `manifest.files` 清单；补"数据全文不入包"断言 |
| 9 | **描述触发词消歧**：GitHub Docs/Anthropic：description 必须写清做什么 + 何时用；路由冲突场景要求重叠主题各备"可定/歧义"用例；技能库扩大后防"黑洞技能"过度泛化（§2.5/§2.6.1） | Yi 两科 `SKILL.md` frontmatter `description` 已列触发词（六爻科含六爻/纳甲/铜钱摇卦/起卦/排盘/断卦/…）；八字科同名文件并存；触发词表未做跨科互斥与"不适用"声明 | **部分采纳** | 补强两点：①description 补"何时**不**使用"（如六爻 Skill 不接八字命盘、不接合参）；②加路由冲突夹具：相似问法应落到正确科目，真歧义时回问而不是硬推。风险：触发词过宽会被泛化捕获，过窄会漏召；夹具须覆盖两科重叠词（如"占卜/算命/周易"） | P1：两科 `SKILL.md` description 增互斥/排除条；`tests/` 或 `eval/` 增路由消歧用例集（可定 + 歧义两类） |
| 10 | **三级评测**：否决项 → 任务成功 → 体验效率的分层；边界感知与歧义消解单列任务类型；报告带样本量与置信区间（§2.5） | Yi 评测为古籍案例对齐分，tune/holdout 分开出分；口径上不得表述为现实命中率；尚无"否决项"独立于平均分的门槛位 | **部分采纳** | 评测分层建议：L0 否决项（案例库隔离违规、口径造假、越权断语、确定性被绕过）零容忍、不进平均；L1 结构对齐分（现行 tune/holdout）；L2 可用性/体验（CLI 出口、Skill 指引可执行性）。**红线不变**：L1 分数仍是对齐分，报告必须带集合名/n/holdout 属性；不引入 LLM 打分冒充结构校验。风险：分层不得被解读为放宽 L1 基线 | P2：`eval/` 文档补评测分层定义；L0 否决项挂进 `dev_tools/` 门禁；L2 暂只记清单不设门槛 |
| 11 | **拒绝：跨科/跨体系合参层** | legend-saju 把命理/紫微/奇门/大六壬/姓名/解梦合在一个引擎出综合 dossier（§2.4.1） | **拒绝** | 直接违反 AGENTS §二"两科零耦合、无合参层"；合参会模糊流派责任、放大口径污染，且与案例隔离纪律冲突。Yi 不设第三科入口，不做跨科比较盘 | 不落地；报告与文档中明确列为非目标 |
| 12 | **拒绝：抄外部规则表/断语进内核；引入 GPL/不明许可代码** | rgvsp 宣称 MIT 但无 LICENSE 文件；其余候选为 MIT/Apache；未发现 GPL（§2.3.2/§5） | **拒绝** | 风险：①抄表/抄断语形成第二真源，`[35]/[37]` 字节比对判红，且破坏书证逐字可回指；②无许可证文本等于授权状态不明，复制即有许可证污染；③断语字面量进代码层违反 AGENTS §一.1。概念可借鉴，文本/表值不搬 | 不落地；未来如引入外部实现，先走许可证 + NOTICE 登记流程 |

## 4. 重点覆盖核对（任务指定 10 点）

| 指定重点 | 对应表条 |
|---|---|
| 单内核 + 适配器 | #1 |
| MCP / CLI / Skill 三层 | #2 |
| 统一输入归一化 | #3 |
| 结构化警告 | #4 |
| lineage profile | #5 |
| 跨实现交叉验证 | #6 |
| 版本化规则表 | #7 |
| 发布包最小化 | #8 |
| 描述触发词消歧 | #9 |
| 三级评测 | #10 |

## 5. 许可证可执行结论

### 5.1 可借鉴概念（如复制代码/表值，须履行署名义务）

| 项目 | 许可 | 概念借鉴范围 | 义务 / 限制 |
|---|---|---|---|
| yaomancy/liuyao-engine | Apache-2.0（`LICENSE` + `NOTICE` + `licenses/`） | 差分预言机结构、契约文件组织、神煞不进核心的边界划分 | Apache 2.0 含专利授权条款；若复制其代码，须保留 NOTICE、署名与许可证文本；派生表值须按其 `licenses/` 对应 MIT 上游署名；**不复制**其卦例与解读文本 |
| SihyeonJeon/legend-saju | 代码 Apache-2.0；数据见 `DATA_LICENSES.md` | 证据/claim 分层、缺失维度标注、blocked 路径结构 | 代码借鉴走 Apache 义务；**数据资产（777 条依据/姓名学观测等）按其数据许可单独审**，未审前不引用 |
| AmsonntagChow/zhiji-bazi | Apache-2.0（`LICENSE` + `NOTICE`） | 四层可信度划分、局限自陈写法、时差方程处理说明 | 同 Apache 义务；不复制其格局/用神阈值 |
| wangsquirrel/divicast | MIT（`LICENSE`） | 标准 JSON 输出模型组织、输入口径元数据、schema 与模型同步维护 | MIT 保留署名与免责声明；不复制其 `hex.json` 与八字分析结论 |
| openfate-ai/bazi-engine / openfate-mcp | MIT（`LICENSE`） | 版本化回执结构、原始关系层不带裁决的纪律、交互拓扑 ID 设计 | MIT 署名义务；不复制其十神/神煞表 |
| ruthless-coder-ai/four-pillars-claude-skill | MIT（`LICENSE`） | 双区输出（事实/解读）、置信三档、边界警告数组写法 | MIT 署名义务；不复制其 voice.md 话术 |
| Johnson-Jia/liuyao-divination | MIT（`LICENSE`） | 引擎/Skill/报告三分目录组织 | MIT 署名义务；断语与卦例不搬 |

### 5.2 只读参考、不可抄代码

- **rgvsp1993-commits/liuyao-divination**：README 宣称 MIT，但仓库无 LICENSE 文件，授权状态不明。仅可作 Skill 组织方式的只读参考；任何代码/表/文案不得复制。
- **Ariakitty/liuyao-engine**：许可证类型未逐份解析，且解读链路含 AI 框架；只读参考其典籍对照清单写法，不复制代码。

### 5.3 默认不引入

- GPL / AGPL / SSPL 类：本次候选集未发现；若未来出现，默认不引入运行时依赖。
- 许可证不明或仅有口号式声明、无许可证文本的项目：默认不进依赖、不复制资产。
- 任何现代校评/整理本解读、外部 AI 评注：不作为书证入库；书证只收可逐字回指的公有领域古籍原文（AGENTS §二 引文条）。

## 6. 最小可采纳集（按投入产出排序）

> 仅列建议动作；不含代码实现。改动面以"文件数/层"粗估，供实施代理排期。

### P0（低成本、防污染，先做）

| 序 | 动作 | 对应表条 | 预计改动面 | 产出判据 |
|---|---|---|---|---|
| P0-1 | **复核并加固发布包最小化**：跑 `dist/` 打包自检，逐条核对 `manifest.files` 清单与 `manifest.excluded` 排除面（条目数随打包面变化，以 manifest 实读为准，不钉死）；补"案例库/缓存/开发门/台账/sources/数据全文不入包"的机器断言 | #8 | `dist/` 打包脚本/manifest 断言；不改引擎 | 发布包清单可复算；排除面全绿；解压后四段自检通过 |
| P0-2 | **许可证与血缘登记盘点**：梳理现有 third-party 依赖（历法库等）许可与 NOTICE 状态；明确未来引入外部实现的审批位 | #12/#5.2 | `devkit/` 或 docs 一份登记清单；不改代码 | 每个在链依赖有许可记录；不明许可入列默认不引入 |

### P1（中成本，契约与输出侧补强）

| 序 | 动作 | 对应表条 | 预计改动面 | 产出判据 |
|---|---|---|---|---|
| P1-1 | **结构化警告枚举**：两科 `data/rules/warnings.json` 定义警告枚举与文案指针；接入 `layer_contract.json` 输出白名单；`dev_tools/` 机读校验 | #4 | 两科 rules 各 1 新文件 + 契约白名单 + 门 | 边界情形输出机读警告；渲染/Skill 共用字典 |
| P1-2 | **输入与规则口径元数据随盘输出**：时间基准/日界/节气口径 + `rule_set_version` 进 chart 输出；缺省口径不显式冒充已核口径 | #3/#7 | 两科输出 schema + 契约白名单；`eval/` 补夹具 | 旧盘默认旧口径；回执可查规则版本与时间口径 |
| P1-3 | **lineage 三元组输出**：规则结论回指 `rule_id + profile + source_ref`；registered 未实现仍 rc=2；不回填基准 | #5 | 规则输出模型 + `rule_registry.json` 配套；eval 核验 | 每条已实现规则结论可追溯到登记项与书证位 |
| P1-4 | **Skill 描述消歧**：两科 `SKILL.md` description 补"何时不使用"与跨科互斥；增路由消歧夹具（可定 + 歧义两类问法） | #9 | 两个 SKILL.md + `tests/eval/` 用例集 | 重叠问法落对科目；真歧义回问；无误召黑洞化 |

### P2（高成本或前瞻，暂缓实施）

| 序 | 动作 | 对应表条 | 预计改动面 | 产出判据 |
|---|---|---|---|---|
| P2-1 | **跨实现差分夹具范式**：dev_tools 下建只读 `crosscheck/`，先历法/旬空锚点对独立库差分；外部库过许可审计；差分只作结构旁证 | #6 | dev_tools 新夹具目录 + 临时目录隔离 | 差分失败先判责任方；不回填 expected；不写私有别名 |
| P2-2 | **评测分层文档与 L0 否决项门禁**：定义 L0 隔离/口径/越权否决项（不进平均）、L1 现行对齐分、L2 可用性清单；L1 口径红线不变 | #10 | `eval/` 文档 + dev_tools 门位 | 否决项零容忍；报告带集合名/n/holdout 属性 |
| P2-3 | **MCP 只读出口预留位**：仅在发布文档/打包清单记录可选只读 JSON 适配出口；不建常驻服务、不开网络权限 | #2 | docs/清单位；无运行时代码 | 未来接宿主时只扩出口、不动内核与权限模型 |

## 7. 附录：核验留存与未决项

### 7.1 抓取留存（`scratch/bench/`，不入库）

- `divicast-pypi.json` / `divicast-repo.json` / `divicast-tree.txt` / `divicast__*`（README、docs、CI、源码抽查件）
- `html__*.html`、`readme__*.md`、`atom__*.xml`：9 个替代仓库的页面、README 与提交订阅源
- `lyeng__*`：liuyao-engine LICENSE/NOTICE/CI/契约/设计稿
- `official__ghdocs-add-skills.html` / `official__docs-text.txt`、`official__githubblog-skill-guide.html` / `official__blog-text.txt`
- `anthropic__engineering.html` / `anthropic__engineering-text.txt`、`msft__trigger-routing.md`

### 7.2 未核验 / 存疑清单

1. 6 条 shturl 短链原始目标不可恢复（NXDOMAIN）；替代仓库为名称检索结果，**未证实与短链目标同一项目**。
2. GitHub API 未认证额度耗尽：open issues 数、部分 watcher/fork 数未取到；star 数来自 HTML 内嵌 JSON 或 atom/搜索页。
3. Anthropic 平台 Docs（`platform.claude.com`）SSL 握手失败；"500 行上限、一层深引用"等细则仅搜索摘要旁证，未在页面内逐字核验。
4. `rgvsp1993-commits/liuyao-divination` 无 LICENSE 文本；`Ariakitty/liuyao-engine` 许可证类型未解析，均按 §5.2 只读处理。
5. 各候选仓库自述的测试覆盖度、回归案例数（如 100+ 历法案例、4096 组合、90% 覆盖率）来自其 README/文档，未经 Yi 基准集复验。

### 7.3 本报告边界

- 本报告不构成对任何外部项目正确性的背书；其"排盘是否准确"须以 Yi 自有古籍基准与未来差分夹具复验为准。
- 报告未改动 `kernel/`、`devkit/`、两科 `engine/scripts/core/data/eval` 任何实现与数据；唯一新增文件为本报告与 `scratch/bench/` 留存件。

### 7.4 2026-11-21 复核补记

- `yaomancy/liuyao-engine` 经 GitHub API（repo/contents/commits/actions-runs/releases/tags）与 24 个 `.py` 源码逐文件扫描复核，详见 §2.2.1 表首注：许可证 SPDX、最近提交、CI 最近通过状态、测试文件数、LLM 痕迹扫描、发布通道均已核到；仅"90% 覆盖率门槛"原文与四个公共 API 入口名未逐一复核，表内已注明。
- 其余候选仓库结论维持 2026-11-20 初核口径，本轮未重核。

### 7.5 2026-11-21 A3 终验二轮实时复核（yaomancy）

- 复核对象：`https://github.com/yaomancy/liuyao-engine`；取证端点 `https://api.github.com/repos/yaomancy/liuyao-engine`（`/license`、`/commits`、`/contents/NOTICE`、`/contents/.github/workflows/ci.yml`、`/actions/runs`、`/tags`、`/releases`）。
- 抓取时间：**2026-11-21T05:55:41Z（UTC）／2026-11-21 13:55:41 +0800（Asia/Shanghai）**；探针机读件留存于 `scratch/`（gitignored，不入库）。
- 二轮实测：license SPDX **Apache-2.0**（`LICENSE` 在盘）；`NOTICE` 200，署名行 `Copyright 2026 Jincheng Xie`；最新提交 `a8659bdf` 2026-11-20T15:36:07Z，`pushed_at` 2026-11-20T15:36:08Z；star 10、open issues 0、默认分支 `main`、未归档；CI `lint` Python 3.12、`test` matrix **3.11/3.12/3.13**，最近 5 次 run 均 `completed / success`；tag `v0.1.0`，`/releases` 为空。
- 与首轮复核结论**无冲突**；首轮两项未核到项（"90% 覆盖率门槛"原文、四个公共 API 入口名）本轮未补核，仍按存疑口径保留。
