# 发布面与三层边界说明（第七百九十二批）

## 三层映射（冻结规格 §2）

| 层 | 路径 | 内容 | 禁止 |
|---|---|---|---|
| L1 源码 | `Yi/`（本仓） | 源码、规则、书证、案例、测试、门禁、构建脚本、`runtime_template/` | 个人输入、真实记录、报告、日志、缓存、scratch、可变运行态 |
| L2 发布面 | `dist/`（仓内子目录，由 `devkit/build_release.py` 生成） | 两科技能包 zip + 解压目录、`manifest.json`、`VERSION`、`SHA256SUMS`、`LAYER.json`、发布说明 | 案例库、真实反馈、缓存、开发门、历史台账、用户数据、第二份手改源码 |
| L3 运行区 | `workspace/`（仓内子目录，由 `runtime_template/` 复制生成） | 本机配置、输入、输出报告、日志、运行态、已安装技能 | 工程源码、案例/expected、把产物写回 L1 |

层标记：每层根放 `LAYER.json`（`schema: yi-layer/1`，`layer: source|dist|runtime`）。
L1 的 `LAYER.json` 入库；L2/L3 的标记文件只在各自目录，不回流入 L1。

## 产物定位

发布包由 `devkit/build_release.py` 从 L1 真源生成，**是产物，不是第二事实源**：

- 包内 `core/yishu_core/` 必须与 `kernel/sync_kernel.py --check` 的内核真源逐字节一致；
  门禁产物必须与 `devkit/sync_devkit.py --check` 一致。前置同步门不绿，构建直接拒绝。
- 源码、内核表、规则与断语的唯一真源始终在 L1 仓内；发布包只承载运行所需闭包。
- 包内附 `.yi-package.json`（`schema: yi-skill-package/1`）：科目、revision、来源层、排除面。

## 发布面判断：同一仓库的 Release/Tag 产物，不建第二仓库

技能包作为**同一仓库**的 Release/Tag 产物分发，不另建独立仓库：

- 另建第二仓库会形成第三份可手改的源码/规则副本，与"单一真源"口径冲突，
  两份副本一旦分叉，包内 `core` 与 L1 内核就无法逐字节对账；
- L2 目录本身也是生成物（本批落仓内子目录 `dist/`），可由构建器随时从 L1 重建，
  不承担真源职责；对外分发时以仓库 Release 附件（同 tag 的 zip + manifest + SHA256SUMS）为准。

## 如何构建

交付文本按仓库 LF 口径生成。两科技能与离线命令行的 ZIP 直接存储文件，减少不同 Python 压缩库造成的校验值漂移。底本按原始字节审定。

在 L1 仓根目录执行：

```bash
python devkit/build_release.py --subject both
# 产物默认落到仓内子目录 dist/；--out <目录> 可覆盖
python devkit/build_release.py --selftest
```

参数：

- `--subject bazi|liuyao|both`：打包学科，默认 `both`；
- `--out <目录>`：产物目录，默认 `dist/`（`ROOT / "dist"`，不硬编码绝对路径）；
  默认要求解析后落在仓库根内，越界即报错；确需输出仓外时显式加 `--allow-outside`，
  构建输出会打印最终绝对路径留痕；
- `--allow-outside`：显式允许 `--out` 落在仓库根之外（默认拒绝仓外路径）；
- `--revision <git 修订>`：来源 revision，默认 `git rev-parse HEAD`；
- `--source-date <ISO8601 UTC>`：固定构建时间；不指定时取该 revision 提交时间，
  同 revision 重复构建字节级相同（条目排序、固定时间戳、权限归一 0644）；
- `--selftest`：内存负例自证 + 一次真实可复现构建。

L2 产物：`<科>-skill.zip`、解压目录 `<科>-skill/`、`manifest.json`、`VERSION`、
`SHA256SUMS`、`LAYER.json`、`README.md`；根目录法律件 `LICENSE`（MIT）与 `NOTICE.md`
（第三方概念借鉴声明 + 书证来源性质）随两个包各带一份，落在包内 `<科>-skill/` 顶层，
并同步登记进 `manifest.json` 的 `files[]`。

解压/安装走**应用层路径校验**：逐条检查 zip 条目名——拒绝绝对路径（前导 `/`、`\`）、
Windows 盘符（`C:/`、`d:\`）、任何 `..` 路径段；规范化后的落点必须 `is_relative_to`
解压根目录；发现越界条目即拒绝解压并列出条目名，不依赖 stdlib 的隐式归一化行为。

## 如何校验

1. 构建时先运行 `python kernel/sync_kernel.py --check`、`python devkit/sync_devkit.py --check`
   和 `python kernel/sync_solar_terms.py --check`，结果依次记在 manifest 的 `kernel_sync_check`、
   `devkit_sync_check` 和 `solar_terms_sync_check`。只有显式指定 `--revision` 的旧提交同时
   缺少节气同步脚本、源表目录和两科副本目录时，才跳过节气表检查。
2. 清单核对：`manifest.json` 的 `files[]` 逐条给出 `{path, arc, sha256, bytes}`，
   可与 zip 内实际文件逐项对拍；`SHA256SUMS` 给两 zip 与 manifest 的校验和。
3. 最小自检：构建器把 zip 解压到系统临时目录，跑
   `scripts/chart.py → scripts/analyze.py → scripts/render.py` 三段链，
   rc=0 且关键 JSON 键齐全才算通过；结果记在 manifest 的 `minimal_selfcheck`。
4. 负例自证：`--selftest` 验证篡改 revision、排除面穿透（含 `data/cases/` 与 `expected*`）、
   时间戳/顺序漂移、个人信息命中、zip 路径穿越（`../`、深层 `..`、盘符）、相对 `..`
   越界 `--out`、仓外绝对 `--out`、受保护书源文件名／原文哈希／正文片段、工程目录段
   与本机路径、交付入口偷依赖被排除的 `dev_tools/` 十二类负例都能判红，并证明两次构建 sha256 相同、
   包内 `LICENSE` / `NOTICE.md` 与根目录逐字节相符。
5. 书证许可登记：`docs/SOURCE-LICENSES.md` 的机读 JSON 块由
   `devkit/check_source_licenses.py` 与两科 `data/sources/*.provenance.json` 对拍，
   一源一行；`declared` 必填许可证与条款 URL，`unknown` 必填判定缺什么材料。
6. 受保护书源/卫生扫描：`python devkit/check_release_sources.py` 扫发布面；在册转录本
   份数与 declared/unknown 分类以 `docs/SOURCE-LICENSES.md` 机读 JSON 与
   `devkit/check_source_licenses.py` 对拍结果为准（不在本文抄快照）。在册转录本原文不得以
   文件名／哈希／片段任一信号混入；包内不得有工程型目录段，文本不得含本机家目录、AppData、
   盘符绝对路径；`--selftest` 四条内存负例判红并点名。

## 升级关系

仓库运行区用 `python bin/yi-init.py --rebuild` 构建并校验新安装代，再切换当前代指针。运行 `python bin/yi-init.py --status` 查看当前代和可回退代，运行 `python bin/yi-init.py --rollback` 回到上一代。本机配置、历史报告、日志与运行状态在代目录之外独立保存。

## 排除面（默认不进包，理由见 manifest.excluded）

- `data/cases/`：古籍案例库，评测/验盘专用，与预测过程物理隔离；
- 规则目录中的格名见证、案例豁免与封卷登记仅供开发验收，按 `EXCLUDED_FILES` 逐件排除。
- `data/cache/`：可重生的评测/构建生成物；
- `data/feedback/`：真实应期反馈，永不参与调参；
- `data/sources/`：古籍底本原始件，体积大、供书证回验，运行链不直接读取；
- `scratch/`、`logs/`、`tests/`、`dev_tools/`、`eval/`、`docs/`：
  工作目录、日志、测试夹具、质量门、评测层、治理台账；
- `expected*`：expected 基准/生存线夹具；`.git*`、`__pycache__/`、`*.pyc`：版本元数据与缓存；
- `references/case_library.md`：案例库索引（六爻）。

## 永不公开清单

L3 运行区的 `config/local.json`、`inbox/`、`out/`、`logs/`、`state/` 含本机偏好与个人输入/产物，
永不公开；包内不得出现手机号、身份证号、邮箱（构建时已正则扫描）。

## 能力边界

- **已随包实现（八字；六爻不复制历法模块）**：农历离线年表（1901-01-01 … 2099-12-31，
  闰月显式 `--leap`）；真太阳时 NOAA 截断式 EoT（显式 `--true-sun`，经度配标准偏移或
  `--tz`）；`--tz <IANA>` 经随包 tzdata 解析历史规则、扣除 DST 后归一标准时。口径细则见
  `bazi/references/bazi_time_input.md`。
- **真实遗留边界**：未登记进随包 tzdata 的 IANA 时区名不做沿革反推；农历 2100 年及以后
  不收、不外延；六爻只按公历起卦，不做农历换算与真太阳时校正（`--longitude` 仅记录）。
- 包内所有读数仍是机械结构因子；古籍案例对齐分不等于现实预测命中率，
  医疗、法律、投资与重大决策以专业意见为准。

## 开发包与发行前置检查

整条执行规则的评审记录还须列全 `implementation_files` 和 `evidence`。前者使用仓根相对路径，包含登记实现、影响判断的上下游模块和规则数据。后者逐项保存原书文件名 book、物理行号 line、逐字片段 quote、支持与反例说明 warrant。独立核对后调用 release_candidate 的 implementation_digest 和 source_digest，分别传入本科代号和相应数组，保存为 `implementation_sha256` 与 `source_evidence_sha256`。主张、底本、实现、适用范围变化须重新核验。调候单元格核验进度见 candidate.json 的 unreviewed_lookup_cells，已通过的整条规则见 rules_fully_reviewed。

整条规则复核完成后，用 decision_digest 计算归档记录的 decision_sha256。只修订依赖的情形可保留原始 base_implementation_sha256，并把复核者的增量意见按顺序写入 incremental_reviews，每项记录目标、前后实现摘要、复核者、决定和理由。变更须逐次衔接，整条规则的范围仍以原始意见为准。校验器检查证据与版本对应，语义判定与独立性由实际评审者负责。

开发包的 `candidate.json` 按学科记录 `research`，含结构研究范围、文件摘要、主对照与现实增益声明。资料缺失会中止组装。该声明限定本版用途，不能从构建、书证进度或本机反馈自动晋级。新结论须按[现实验证协议](../docs/FORECAST-PROTOCOL.md)独立复验。

执行 `python devkit/release_candidate.py --check` 查看正式发行的阻断项。按逐条凭证重建审定索引，评估第二口径、规则登记、六爻执行表和随包材料。无缓存回归和支持环境验收另行执行。

使用开发包 candidate.json 按科目的 review_targets 领取任务。文档按链接裁剪后的入包字节核对，插件技能按生成后的正文核对。规则目标以 rule/ 开头，摘要覆盖同编号各登记项和所指实现文件。复核者需检查原文上下文、适用范围、反例及执行条件，给出独立意见。逐件记录存放在 library/reading 下，文件名为 delivery-学科代号.json，代号取 bazi、liuyao、dsh 或 codex。缺件按零条处理。

文件为数组，每条记录包含 target、sha256、author_id、reviewer_id、review_status、decision、scope、warrant、claims。前两项取任务名与摘要。作者和复核者须为不同身份，审核方式为 independent_model 或 external。scope 说明核对范围，warrant 说明具体理由，只有 accepted 进入计数。独立取证后记录 independent_retrieval 为 true，claims 将每一项所据 claim_id 映射至当前已审卡的 review_sha256。执行规则须包含其反向绑定的主张，且每条主张的直接引文都要由同一底本的对应行号覆盖。复核参照可含上下文或反例，仅供定位。单条释义通过不代表整条执行规则已通过。纯操作说明经逐件审阅确认后允许使用 usage_only 和空 claims。内容、实现或所据复核摘要改变时须重新审查。独立性和语义判断由实际复核者负责。

执行 `python devkit/release_candidate.py --development` 从干净提交构建本机开发包。产物位于 `dist` 下以 dev 和提交短号命名的目录。Codex 与 DSH 发行包、离线命令和两科技能取自同一轮构建。先核对 DSH 的 npm 实际归档与两科技能，再从这份归档组装 Codex 插件。两端共用的工具与技能在 DSH 侧复核，Codex 接入文件单独登记。`manifest.json` 登记技能文件，`candidate.json` 登记插件文件、提交、审定覆盖和缺口。正式版本标识采用 `skill-vYYYY.MM.DD-提交短号`。

候选口径的证据在 devkit/school_research.json 的 verified 字段分 sources、coverage、differences、validation 四组。每组按主干名指向本科 tests 目录下的凭据 JSON。相同主干用同一份文件，登记 subject、profile、module、rule_id、claim_id、review_sha256、impl、impl_sha256、test、test_sha256、holdout_ids。test 用从仓根起算的测试文件路径和双冒号后的函数名定位，同盘测试须断言命中规则及应相同和应不同的结果。候选的 scores 指向分集记录，含 subject、profile、evaluator_sha256、tune、holdout。两集各取严格口径的 label、model、n、avg 和 rows 中的 id、pct。索引工具静态核对，分科回归负责执行测试，样本独立性须另行核实。

## 离线安装和回滚

开发版供本地验证。先用 SHA256SUMS 核对各文件，打开 CAPABILITY.md 了解适用范围。独立口径仍有未覆盖的条件。用户的实际判断应结合可查证的信息，医疗、法律、投资和其他重大决策以专业意见为准。

使用 Python 3.12 至 3.14 将 yi-offline.zip 解压到新目录，进入解压后的目录，运行以下命令。无需登录或连接 AI。

```powershell
python bin/yi.py bazi --datetime "1990-02-09 04:30" --gender 男 --question "身强还是身弱，调候和扶抑有什么分歧？" --save-run
python bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --datetime "2026-12-10 15:00" --question "货款月底前能否到账" --save-run
```

命令返回记录号和报告路径。将记录号传给同一科的 `--from-run`，追加 `--fmt html` 导出可独立打开的网页。默认使用当前目录内的配置模板，报告位于 out，日志位于 logs。新旧版本可并存。升级前将各版本的 config/local.example.json 复制为 config/local.json，分别将 out_dir 和 logs_dir 指向同一组自选绝对路径。回滚时使用旧目录入口读取共享记录。

含新增书证、分级时段、千里岁运关系或新版收付与动变说明的记录，保存时会按同一分析结果一并生成 Markdown 与 HTML。回滚时用原编号直接读取。对于仅存一种格式的旧记录，回滚前请用原生成版本导出另一种格式，避免旧渲染器省略新书证和时段。

使用 AI 技能时分别解压 bazi-skill.zip 或 liuyao-skill.zip，按宿主方式加载包含 SKILL.md 的学科目录。使用 DSH 时将 tgz 解压至独立目录，在 Node.js 22 或更高版本、DSH 的插件管理器中安装解压出的 package 目录。切换版本时选取相应的安装目录，默认运行资料位于用户目录的 .yi/dsh 下。

**Codex** 使用 `yi-codex.zip`。需要 Node.js 22 或更新版本及上述 Python 环境。将压缩包完整解压到独立目录，保留隐藏的 `.agents` 子目录。进入解压目录后，用支持插件的 Codex CLI 加载本地市场和插件。

```powershell
codex plugin marketplace add (Get-Location).Path
codex plugin add yi@yi-local
```

重新打开 Codex 会话，先用 `yi_kb` 检索“用神”确认工具可用。包内的 MCP 入口通过标准输入输出连接。已由 Magpie 提供这四个工具时，保留原接入方式即可，避免同时加载两份。Codex 插件和 Magpie 默认沿用 `~/.yi/magpie`，可用 `YI_MCP_WORKSPACE` 指定其他位置。显式设置的 `YI_DSH_WORKSPACE` 优先于两端默认路径。按原编号调取历史报告时使用生成它的记录目录，升级不会自动合并不同目录。

本地市场目录采用 [OpenAI 插件打包指南](https://developers.openai.com/plugins/build/plugins) 的结构。解压后的入口、引擎和技能一起保留，切换版本时在新目录加载整包。


### 核对两次古籍评测之间的差异

分别用同一学科的 `eval/evaluate.py --split holdout --save` 生成两份报告，运行后先将输出另存至独立位置，避免下次覆盖。用 `python devkit/paired_scores.py OLD.json NEW.json --json` 比较同一具名集合，调参集与保留集分别运行。报告只用严格计分。运行 `python devkit/paired_scores.py --selftest` 可核对拒算条件。

工具按 ID 等权。只核对报告带出的输入和版本标记，不做同案聚类。极小概率低于浮点范围时，JSON 中的 p 留空，p_exact 提供精确表达。先看有多少例升、降或持平，再看去掉任何一例后的均差范围。若范围触及零，整体改善可能由单例支撑。逐项权重相同也不能证明题意、书载期望和评测器版本没变，仍须核对两次来源。双侧[符号检验](https://www.statsmodels.org/stable/generated/statsmodels.stats.descriptivestats.sign_test.html)在非零配对差独立、正负等可能的假设下，使用[精确二项分布](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html)计算。全部平分时无可检验的差异。该检验不度量改善幅度，不能用于宣称实际预测能力。
