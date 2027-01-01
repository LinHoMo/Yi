## 2027-01-01 · 第八百九十二批（小机器并发争用下的步帽放宽）

- GitHub `checks` 快档在 3.12／3.13 两格换了一类失败：`--selftest`／`--check` 报「超过 60s 未返回」，3.14 恰好过。本科撞线的是 `check_regex_lists.py`（本机 16 核 standalone 实测 8.4s）；六爻那侧另有 `check_source_readings.py`、`build_extra_dimensions.py`。全量跑总耗时本机约 52s，失败格 96.0s，说明 2 核 runner 上 12 路预跑争用把 60s 步帽顶穿，不是判据变红。按 817／987 批既有 `STEP_TIMEOUTS` 先例把该步放宽到 180s：**只放宽超时，不放宽任何门判据**。
- 同批更新 [旗标注册面](../tests/flag_registration_test.py)的动态登记行号（该调用随步帽表插入下移 1085→1092）。这是登记面该有的反馈，不是顺手改期望。
- 未改引擎、案例真值、古籍评分或现实结论；两科对齐分读数与本批无涉。

## 2027-01-01 · 第八百九十一批（CI 快档依赖与插件自检路径规范化）

- [CI 快档](../../.github/workflows/ci.yml)补装 `pytest`。两科 `check.py --fast` 仍跑全测面（只跳 `[7]` 分数下限），而 `*/tests/` 里已有 20 个原生 pytest 用例；此前快档只装 `zhconv`，fresh checkout 下这 20 个 `import pytest` 全红。GitHub `checks` 自 2026-12-12 起每批失败（最后一次绿是 2026-11-12），本次为本仓首次把快档作业修回可绿。
- 插件自检临时根规范化：[DSH](../../plugins/dsh/scripts/selftest.mjs) 与 [Codex](../../plugins/codex/selftest.mjs) 都改用 `realpathSync.native(tmpdir())` 建临时区。成因是 Windows `tmpdir()` 可能是 8.3 短名（CI runner 的 `RUNNER~1`），而引擎侧 [`bin/yi.py`](../bin/yi.py) 对工作区做了 `Path.resolve()` 会展开成长名，于是 `brief.includes(join(dir, …))` 与 `'报告：' + report` 两处逐字比对误红。本地把 `TEMP` 指到含空格的路径并取其短名（`YIGATE~1`）**复现了 CI 同一条断言失败**，修后复绿；Codex 侧的清理守卫同步改为与规范化后的根比较，否则会漏删临时区。
- 未改引擎、案例真值、古籍评分或现实结论；两科对齐分读数与本批无涉。

## 2027-01-01 · 第八百九十批（根文档链接深度解析与逃仓判据）

- [根文档活引用门](../../devkit/check_root_docs_refs.py)的 markdown 链接改为按**文档自身目录**解析（`docs/INDEX.md` 的 `../README.md` 指仓根），并新增「解析结果必须仍在仓库内」。旧实现用 `lstrip("./")` 把任意层 `../` 一并剥掉，`docs/` 里写 `../../devkit/x.py` 会被重写成仓根 `devkit/x.py` 而误判可达——上一批本仓 `docs/INTERDISCIPLINARY.md` 就是这样写出一条逃仓死链，而该门当时报 0 问题。
- 磁盘负例自证（AGENTS.md §四.8）：往 `docs/INDEX.md` 临时塞 `[逃出仓库探针](../../README.md)` 与 `[文档内死链探针](_no_such_probe_zz.md)`，门分别判红「链接逃出仓库」与「链接指向不存在的文件」，还原后复绿；内存 selftest 同步加入逃仓、文档内相对死链两个必红项与一个合法上层链接的不误伤项。
- 影响面实测：根文档 99 条相对链接按文档目录重解析后 depth-broken 为 0，本批是潜伏缺陷的提前堵口，不改任何文档内容；另修正上一批历史索引 874 批标题的转录错字（「正档」→「正格」）。未改引擎、案例真值、古籍评分或现实结论。

## 2027-01-01 · 第八百八十九批（全背景对照与背景遗漏诊断）

- [结课先导](EVENT-PILOT.md)新增全背景对照。[strong_background.py](../../devkit/research/strong_background.py) 用四臂比较计划背景、计划背景加结构、全部八列登记背景、全部登记背景加结构，同一批历史与同一拟合流程；全背景口径要求每行带齐八个字段，四臂单位集合必须重合。
- 合成反例每科 192 条历史与 192 条预测。代理世界中计划臂错 24→0、全背景臂 0→0、遗漏 24；正对照世界另有背景看不到的位，计划臂 18→0、全背景臂 6→0、遗漏 12、残余 6。计划本来就选齐八列时两臂必须完全重合、遗漏为零。三向都写进自检，另跑 48 条负例。
- 只报错判人数，不作区间、显著性、因果或现实增益声称；未改引擎、案例真值、古籍评分或现实结论。

## 2027-01-01 · 第八百八十八批（原始出生信息对照与结构代理反例）

- [结课先导](EVENT-PILOT.md)新增原始出生信息对照。[birth_control.py](../../devkit/research/birth_control.py) 的 `extract(analysis, *, sealed_at)` 只读公历出生日期、时间精度码与对应来源声明，不读强弱、格局或四柱读数，返回 `age_days`、`birth_month` 与 `birth_precision`（未知 0／仅时辰 1／分钟 2）；显式时区、真太阳时、农历、无效日期与封存早于出生均弃权。
- 合成反例 192 条历史与 192 条预测：结构列只是原始年龄与出生月份的代理时，X 错 24、X+N 错 0、X+U 错 0、X+N+U 错 0，残余增量 0；另有结构列可观测潜变量的正对照中，X 与 X+N 均错 12、X+U 与 X+N+U 均错 0，残余增量 12。两向都写进自检。
- 现行试点只收分钟精度，入选样本精度码恒为 2，不能成为代理；实际可变的是原始年龄与出生月份。自然变量须另行预注册，不并入现行背景表，不改 `bazi_features` 与推演。未改引擎、案例真值、古籍评分或现实结论。

## 2027-01-01 · 第八百八十七批（研究目标、资料可用性与测试隔离）

- [项目目标](../../README.md)从古籍、古史和数学模型出发，分别核实来源、机制、实现和现实增量。两项合成出生时刻的生扶与克泄耗相同，合局项与强弱不同。结课候选不能代表完整判读。
- [可用性反证](../../docs/INTERDISCIPLINARY.md)固定同一批合成验证记录，区分能否取得资料与结构值贡献。仅作方法检验。采样前增加无结局演练，不放宽缺历史停训。
- 「因成得败」负例曾在源码树写入探针，文件占用会连带影响底本覆盖计数和后续测试。改用独立临时目录调用同一检查函数，严格核对命中文件和词，正式脚本零扫描判错。未改引擎与案例。

## 2027-01-01 · 第八百八十六批（结课独立确认与入组预算）

- [采样操作单](../../docs/CONFIRMATION-SAMPLING.md)规定首门兴趣课的连续筛选、同一平台结课凭据与完整观察窗。训练、先导与确认按时间换人，固定全部背景和同批历史，核对增强侧生扶与克泄耗的实际增量。
- [确认工具](../../docs/FORECAST-PROTOCOL.md)支持首人前冻结、逐人留据、失访界、全员区间及匿名计数复算。事前可检验正反两向的充分预算，单科与两科同时区间分开。仅有合成验收，未证实结课预测优于背景，未改引擎。

## 2027-01-01 · 第八百八十五批（结课试点逐来源重训与回退核验）

- [研究协议](../../docs/FORECAST-PROTOCOL.md)新增同一批完整名单按来源留出。对结课试点先做全局资格核对，再逐来源排除历史，重训背景与结构两臂。合并参照、全部折和逐人收据一并封存，核验后分别报告共同作答、历史多数回退、失访范围和来源等权差。
- [跨学科检验](../../docs/INTERDISCIPLINARY.md)记录合成三源历史 288、候验 60 的变号反例，以及公开出生人数和单车日合计负对照。两科各跑自己的研究入口，试验不修改排盘、预测权重或案例基准，不据此声称现实增益。

## 2027-01-01 · 第八百八十四批（自检调用定位与时辰舍入界复算）

- 零值显示修正后，跨科只读的命令行登记测试中六爻动态调用行号由 1083 移到 1085。未改识别条件和豁免范围。
- [时支起点对照](../../docs/INTERDISCIPLINARY.md)补明舍入闭区间及午夜限制。去掉 23 时和 0 时的两个起点仍会用到 0 时出生份额。固定总体比例之和复核，结论仍跨零。

## 2027-01-01 · 第八百八十三批（钟面误差、错位时辰与盲辨分配）

- [钟面审计](MATH-MODEL.md)把频数、舍入、钟差和候选 UTC 偏移共同传播至三种日界算法。两法只在同一可能时刻配对。统计一定或可能跨界的数量，不用均匀分布代替记录误差。
- [跨学科检验](../../docs/INTERDISCIPLINARY.md)复算 NCHS 2013 年公开出生小时表。总体列两组起点相邻绝对差均为 0.3917 个百分点，舍入范围跨零，未判定哪种日界有效。另用合成结课数据复核整源留出重训和来源内错配。
- [盲辨检验](../../docs/BLIND-ASSIGNMENT.md)分逐人独立与区块定额，按真实随机化单位求精确尾概率，列恒定块。两个研究入口已纳入完整检查。未采集个人资料，未改八字推演、案例和评分。

## 2027-01-01 · 第八百八十二批（干支日序的时间外推与结课来源留出）

- [公开日汇总检验](../../docs/INTERDISCIPLINARY.md)固定 2000–2010 训练和 2011–2014 留出。美国 1,461 天汇总中，日历加六十干支日的日均绝对误差增加 1.021 人，不能外推个人。另登记[月令与通根](RULE-EVIDENCE.md)两种样本筛选的差别，未改古籍评分与引擎。
- [结课试点](../../docs/FORECAST-PROTOCOL.md)可在训练前拒收来源重合，固定预测的删组诊断排除空删，区分正差归零与反号。旧删组范围及计数与新口径不可直接比，旧收据按原研究版本复核。

## 2027-01-01 · 第八百八十一批（日界选择偏差与社群分组复核）

- [跨学科检验](../../docs/INTERDISCIPLINARY.md)区分日界结构、盲辨和现实结课。合成 60 夜示范，B 与 C 的次序随记录来源和精度的联合构成反转。二者均不及构造的背景对照。该反例没有真人样本，现行结课试点继续排除日界附近记录。
- [事件试点](../../docs/FORECAST-PROTOCOL.md)可在入组时封存社群与来源。跨训练验证簇拒收，报告逐人、逐簇、逐来源及删组敏感性。开启后停用独立人显著性、重抽和错配推断。研究指纹更新，旧收据按原版复核。古籍评分、推演和个人报告不变。

## 2027-01-01 · 第八百八十批（固定时区交节、时辰补分和大运证据）

- 固定偏移同具名时区按物理瞬间核交节。东京立春前后 90 个合成整分，旧版年月柱相差 60 处，复验差异归零。真太阳时仅给时辰时核对整段，跨日或跨支先列候选并请补充时分。固定偏移不推测夏令时。见[时钟口径](../references/bazi_time_input.md)。
- [大运复核](RULE-EVIDENCE.md)按十神组识别原始细名。784 对合成分析补回 5 盘 6 运，无原命中退出。真从财候选只按正格说明普通扶抑和大运筛选，列出印局反证。未定、已筛无命中和旧档无筛选记录分别处理。源文件变动重验开发证据，未增正式审定。
- [结课试点](EVENT-PILOT.md)收紧未申报时钟输入。[前瞻协议](../../docs/FORECAST-PROTOCOL.md)按人登记，跨封存时点不凭总摘要验收。修正镜像训练同分错向、错配超额同分误判。研究代码指纹更新，旧试验按原提交复算，筛选和研究读数不可直接比较。古籍对齐分口径未改，尚无现实增益证据。

## 2026-12-31 · 第八百七十九批（强弱与神煞证据复核、背景分层反证）

- [开发复核](RULE-EVIDENCE.md)记录 9 条规则、112 处书证，辨明将星同章异文及真从财与普通扶抑冲突。默认报告将普通扶抑的喜忌限定在印比能扶、不从时，从财成立时另看所从财势。模板新增 2 项，旧值不变。黄金样本 40 份逐项对拍，5 份真从财只替换取用句，机械层及完整结论相同。新旧措辞指纹不可比。模板是唯一变化的规则源，研究适配器同步版本。
- 可解析的出生日期在时辰等结构筛查前先核入组年龄。两科都核对原盘版本、事前材料和嵌套核验字段。背景支持不足与方向反号分报。新增证据表仅用于开发检验，独立审定缺口保留。神煞另列程序约定与可复算书证，天医与童子煞暂无充分依据。两科检查器只在系统临时目录运行变异负例。
- 八字结课学习组在原主项外，按相同背景与相同背景加结构分别查历史频数。合成奇偶反例中，线性对照少错 8/16，精确分层后净少错为零。支持不足或无核验者时不报增益。分层诊断只比较共同可答子集，与全员主项不可直接比较。收据格式更新为 `yi-event-pilot/2`，旧收据沿用原提交复算。古籍分集与计分不变，现实增益尚未证实。

## 2026-12-31 · 第八百七十八批（结课试点与逐人封存复核）

- [结课先导设计](EVENT-PILOT.md)从原生分析取生扶、克泄耗两项，在同一训练集、相同预处理和惩罚下与仅背景比较。按 2,160 小时窗核定，历史不完整时停止，验证缺结构仍保留人和弃权。候选不进入交付路径。
- 以 29b3780d 为起点复核 108 个合成时刻，得到 72 对不同取值。另以正式程序产生 192 份合成结构，平衡标签时两臂各错 48/96。人为绑定与反转验证标签时结果相反，说明该设计允许失败，不构成现实增益证据。
- 研究入口按人绑定训练资料、版本、背景、结构与双臂方向，核验按收据拒收换人或改窗。原基线字段白名单不变。书源覆盖表新增受扫描文件为本科试点文档。原古籍计分与真值不变，限期事件的错判差不能与书证对齐分比较。

## 2026-11-25 · 账台登记回挂：金标双指纹与 api 合同键面（登记闭环，非行为变更）

- **账台回挂**（共享账台 `liuyao/dev_tools/readout_ledger.py`，跨科只读）：规则链修复批金标
  重捕后账台三项期望值仍停在旧登记，本批按正式路径回挂——八字金标期望指纹
  `9527ee48d6581176`／`814390d12a70534c` → `7f00f74111c91424`／`36c6207f753d6128`
  （归因 A 桶：B3 dayun 四键＋B1 MP116／MP118／MP212 立春前流年年前移；C=0）；
  `CAPABILITY.md` 八字一对指纹同步回流；api 合同键探针面 49/49 → 64/57。
- **api 键面 +4**：B3 dayun 记录新增 `start_age_years_decimal`／`start_age_months`／
  `start_age_days`／`start_datetime`（缺出生时刻为 `null` 且 `approximate=true`，语义见
  `references/api_spec.md`）。实测 64 token／57 可达；7 条 miss 均为条件可见合同键：6 条
  `time_base` 内层键（默认探针不带 `--tz`，`time_base` 为 `null`、内层键面不可见，契约登记见
  CONTRACT §四 与 api_spec.md）＋告警码 **lunar_date_base_mismatch**（仅农历＋时区跨日样例
  发出），非代码缺键、非契约漏登记；判据未改，49/49 与 64/57 新旧不可比。
- 回挂后账台 bad=0（47/47）；`check.py --full` rc=0；`golden.py verify` 连跑两次 rc=0；
  未改 expected／评分／split，未放宽门判据，未刷新封存证据，未 commit。

## 2026-11-25 · 共享编码门扫描面扩至仓根交付入口（C-4 关闭）

- **C-4（编码门长期漏扫仓根入口）**：`check_cli_encoding.py` 原按科根扫四目录，仓根
  `runtime_template/bin/yi.py` 永不进扫描面。`devkit/shared/` 真源新增
  `EXTRA_ROOTS=("runtime_template/bin",)`，按目录现扫（不钉文件名），记名 `../<rel>/<name>`；
  两科副本由 `sync_devkit.py --write` 重生成（手改仍判红）。
- **负例自证（真注入，非空跑）**：临时放一个 GBK 输出的中文 argparse 入口于该目录，
  门同时报「入口缺 UTF-8 守卫（静态红线）」与「CLI 编码退化…stdout 出现非 UTF-8 字节」并点名，
  rc=1；撤销后两科门 rc=0、`sync_devkit --check` 零差异（入口数由命令现数，不抄快照）。
- 本项不新增门、不放宽任何判据，仅补漏扫面。



> 本批修审计报告 `scratch/audit-bazi-rules-2026-11-25/` 的 B1／B2／B3 三条必修项；
> B4 登记待裁不改。未改 expected／案例书载真值／评分／split／分母，未放宽门判据或
> 门限，未新增门／视图／profile／发布层，未刷新封存证据，未 commit。对齐分仍是古籍
> 案例对齐分，不代表现实预测命中率。

- **B1 流年双锚点错位（修）**：`bazi_factors/dayun.py` `liunian_table` 旧取出生瞬间
  民用公历年作 `year`、干支从年柱步进；立春前出生者两锚点落在不同干支年。最小反例
  `1976-01-15 05:10 男` 旧首条 `1976 乙卯`（乙卯属 1975 干支年）。改后锚点统一到同一
  干支年区间（以立春交节 instant 为界，口径同内核 `year_ganzhi_index`）：出生在当年
  立春后归当年、立春前归上一年；`year` 字段语义＝归属公历年（按立春切），与条目干支
  同锚，api_spec 已写明。300 随机样本（种子 20261125）对拍 lunar-python：立春前 25／
  立春后 275，错位均 0。
- **B2 化格专一性误计年干（修）**：`bazi_factors/congrge.py` `hua_judge` 旧把年干
  五合也计入 `cands` 争一数（partner 选择本已排除年干），致误判「合神不专一·假化」。
  书证《滴天髓·從化論》源 L341 逐字：「如甲日主，生於四季，單遇一位己土，在月時上作合，
  （在年幹不是）」，引文已抄入代码注释。改后 `cands` 只取月／时干；年干五合不参与专一性
  计数。22 例化格见证集前后逐例对比：判定全保持（22/22 命中未变），无靠旧错误规则才对上
  的降分例；主案例集 21 例带 cong_ge／from_kind／hua_type 期望者判读变化 0。
  探针反例 壬寅/壬子/丁丑/戊申 去掉误加的「合神不专一」标记；整盘真／假化仍由化神有力、
  日主生扶等既有条件裁断，本批不代为裁断。
- **B3 起运岁精度与交运时刻（修）**：`dayun_table` 旧只到 0.1 年（≈36.5 天），
  `start_age_months` 算了未输出，无时辰折十天，无交运绝对时刻。改后起运岁给三种表示：
  `start_age_years_decimal`（年·十进制全精度）／`start_age_months`（整年之后整月余数）／
  `start_age_days`（整月之后日余数）；新增 `start_datetime`（交运绝对时刻，instant 轴·
  北京墙钟 `YYYY-MM-DD HH:MM`，时区语义随 `time_base`；缺出生时刻为 `null` 且
  `approximate=true`，不冒充实历）。时辰折十天：四部底本无直接折算表述，**未实现**，
  输出不伪造时／日余数（引擎口径，已在 api_spec 登记）。60 样本对拍 lunar-python：
  中位差 0.0274 年（≈10.0 天）→0.0103 年（≈3.8 天），p95 0.056→0.0249，最大
  0.0619→0.0329；残余差为 oracle 侧整日／整时取整与折算口径差，非余数丢失。
- **B4 待裁（不改）**：丁壬化木通令月支引擎仅寅卯（另四组金申酉戌／水亥子丑／火巳午未／
  土辰戌丑未各 3–4 支）。《滴天髓》源 L341 仅写「丁壬生於春月」未逐字列支；是否补「辰」
  需回检《滴天髓阐微》从化章辰月命例，本批不发明规则。
- **契约／登记同步**：`references/api_spec.md` 写明 B1 年号语义与 B3 新字段；
  `tests/kaodian_impl_map_test.py` 与 `references/bazi_kaodian_impl_map.md` 的
  dayun 记录键面白名单同步为现行 10 键（契约门 [28] 不钻 dayun 条目内层键，未改
  `layer_contract.json`）。
- **金标重捕（本批授权完成）**：capture 前置逐字段 diff 旧快照 `bazi/scratch/golden_ming_before.json`
  vs 新产物，三桶归因 **A 合法语义变化 203 条／B 展示或归一化 0 条／C 未解释或疑似回归 0 条**
  （归因落盘 `scratch/golden_attribution.json`；探针 `scratch/audit-bazi-rules-2026-11-25/golden_attribution.py`）：
  - A-1（B3）：40 例 `dayun_head` 各加 `start_age_years_decimal`／`start_age_months`／
    `start_age_days`／`start_datetime` 四键（160 条），旧键值逐项未变；驱动 40 条 `conclusion_sha`。
  - A-2（B1）：MP116／MP118／MP212 三例立春前出生，流年归属公历年前移一干支年，
    `narrate_sha` 漂移 3 条。
  - A-3（B2）：金标 40 例化格判定零变化（仅 4 例带化格输出：mid_jianlu 不化／MP066 不化／
    MP222 真化／MP118 真化；回退旧写法对拍 type/reason 逐字相同）。唯一 B2 正文指纹漂移是
    yin_cai 见证盘 reason 串（见下测试锁）。
  - 判读字段（strength／strength_score／pattern／pattern_cheng_bai／useful_gods／
    taboo_gods／tiaohou_fuyi_conflict／dayun_len／direction／pillars）40 例全同。
  - 指纹对照（官方 `golden.py capture` 落盘，未手改数字）：

  | 层 | 旧（2026-11-24 instant 基线） | 新（本批） |
  |---|---|---|
  | 机械 digest | `9527ee48d6581176` | `7f00f74111c91424` |
  | 措辞 narrate_digest | `814390d12a70534c` | `36c6207f753d6128` |

  capture 后同一份 golden 连跑两次 `golden.py verify` 均 rc=0（防「capture 即漂移」）；
  `digest.json` 机械／措辞双 drift_log 同批登记理由。
- **测试锁同批更新**（归因同上；四柱／格局／强弱／喜用未变）：
  - `regression_test.py` 三条 conclusion 指纹：`9ef6fb6155211364`（1984-02-10 10:00 男）／
    `2f78f8b9178f4f8a`（1996-11-11 22:00 男）／`e9bcaed19fbd7bd5`（1984-12-08 08:00 女）；
    旧 `a07368ef00db73cc`／`17ea796e268fe13c`／`f60305556c1d21b5`。
  - `profile_selection_test.py` digest 断言改新双指纹（`7f00f74111c91424`／`36c6207f753d6128`）。
  - `yin_cai_tuiwei_test.py` 实证盘（壬子/壬辰/丁酉/甲辰 男）FP
    `('6174','e96b7cf584e943b2','6629','dd7a8c88437eccad')` →
    `('6162','a5ef19d4cff78102','6617','de1b4ae13be71f7f')`；reason 去掉误加的
    「合神不专一（两合相并）」，假化标签／伤官格／偏弱 -4.7 不变；甲日、庚日两盘指纹未动。
- **P4 旧 day 口径归档**：`check.py` 补 `FULL_CASES_DAY_LEGACY`／`DIM_HITS_DAY_LEGACY`
  两个字面量（`metric_semantics=day/legacy`，值逐项抄自 `679fe07:bazi/dev_tools/check.py`），
  **仅供历史对照、不参与现行判分**；现行 instant 门槛数值与门数未动，未新增门。新旧口径边界
  不同（整日切换 vs 交节瞬间分柱），**两套命中数不可比**；下列下调是 instant 口径下交节窗附近
  案例落入「不可判定／冲突子集」所致，**不是性能提升或保持**：

  | 项 | 旧 day（679fe07） | 现行 instant | 差 | 归因 |
  |---|---|---|---|---|
  | FULL_CASES tune | 61 | 58 | −3 | MT455／MT464／MT474（ambiguous，调候） |
  | FULL_CASES holdout | 297 | 289 | −8 | MP100／MP118／MP176／MP178／MP374／MT034／MT035／MT045；另有 ZC014 系书内冲突在册 NOTE，day 口径下即未满分，不计本批回落 |
  | DIM_HITS tune tiaohou | 60 | 57 | −3 | MT455／MT464／MT474 |
  | DIM_HITS holdout pillars | 232 | 227 | −5 | MP100／MP118／MP176／MP178／MP374 |
  | DIM_HITS holdout ten_gods | 213 | 208 | −5 | 同上 5 例（月柱翻转带动十神） |
  | DIM_HITS holdout hidden_stems | 213 | 208 | −5 | 同上 5 例 |
  | DIM_HITS holdout tiaohou | 51 | 48 | −3 | MT034／MT035／MT045 |
  | pattern／cong_ge／shensha 及其余 tune 维 | — | — | 0 | 未变 |
- **day/instant 翻柱清单**（数据源 `scratch/audit-jieqi-impact-2026-11-24/adjudication.json`，
  只读审计件）：19 个交节锚点中 **14 个翻柱**——4 例 decided_ok（MP058／MP060／MP126／MP338）
  未翻；4 例 decided_conflict（MP100／MP118／MP178／MP374）全翻且锚点在交节前；11 例
  ambiguous 中 10 例翻柱，仅 MT030 两口径相同。
- **4 例 decided_conflict 处置**：MP100／MP118／MP178／MP374 定性为**锚点重建口径缺陷
  （数据侧）**——四柱与底本逐字相符，书载四柱在 instant 口径下另有可实现日期（重建时刻落在
  交节窗另一侧）；本轮**不重算 expected**，重建器切 instant 另立批次授权；day／instant
  新旧读数不可比。
- **门状态（本批终验收，2026-11-25 本机实跑）**：`check.py --full` rc=0；tune 加权均分
  95.1%（n=61）、holdout 98.9%（n=298），与 `BASELINE` 95.1／98.9 持平、分母不变；
  本批 B1／B2／B3 未动判分维度与 expected，avg 无点位变化，`BASELINE` 仍成立（未自行改基线）。
  `check_time_input`／`check_layer_contract`／`check_warnings_lineage`／`sync_kernel --check`／
  `sync_devkit --check` rc=0；根 `pytest -q` rc=0。



> 本批只修八字侧时区时间轴口径；六爻不传 tz，接口与读数不动。未改 expected／案例书载
> 真值／评分／split，未放宽任何门判据或门限；对齐分仍是古籍案例对齐分，不代表现实预测
> 命中率。默认路径（无 `--tz`、无真太阳时）读数零漂移：金标机械 `9527ee48d6581176`／
> 措辞 `814390d12a70534c` 复跑一致；六爻金标 `bd64dffe1092bfff`／`1da56f36c9dff8f5`
> 零漂移。

- **真缺陷（修复前实测）**：`--tz` 非中国时区时，实现把本地民用钟面折成北京标准时后
  **四柱全部按北京墙钟排**——年／月柱口径本就在物理瞬间上（六时区立春 ±1 分钟实测一致，
  保留未推翻），但**日柱／时柱被错折到北京日期／钟面**。最小反例：
  `2024-02-04 21:00 America/New_York` 旧出 己亥日／己巳时、`birth.datetime` 回显
  折后 `2024-02-05 10:00`；本地标准时应为 戊戌日／癸亥时。
  `2024-02-04 23:30 Europe/London` 旧出 己亥日／戊辰时；本地应为 戊戌日／壬子时。
- **双轴口径（冻结）**：同一出生时刻拆 instant／local 两条轴——
  instant 轴（UTC 物理瞬间，`time_base.instant_utc`；折北京墙钟
  `instant_beijing_datetime`）出年柱／月柱／交节判定／大运起运岁／流年窗锚；
  local 轴（出生地标准时＝民用扣 DST，`local_standard_datetime`）出日柱／时柱；
  真太阳时只在 local 轴校正（标准经线＝标准偏移×15°，EoT 不变）。
  `birth.datetime` 回显用户钟面＋tz，不再回显折算北京时间。
  改动：`scripts/time_tz.py` 新增 `resolve_wall_pair`（保留 `normalize_to_beijing`
  供既有测试）；`scripts/chart.py` `_finalize_context`／`_build_context` 拆轴分流；
  `bazi_factors/dayun.py` 大运／流年改读 `time_base.instant_beijing_datetime`
  （instant 轴），缺省回落 `birth.datetime`。
- **农历海外归属**：农历日按中国民用日（北京日历）锚定瞬间；出生地本地日与中国民用日
  跨日时发 `lunar_date_base_mismatch` 警告，并在 `lunar.birth_local_date` 给本地日；
  日／时柱按本地日、年／月柱按物理瞬间，不静默按北京套海外本地生日。
- **四态分轴**：仅时辰／仅日期／未知 + `--tz` 时，年月柱歧义窗口按 instant 轴交节瞬间
  算，日时柱近似按 local 轴；不再出现歧义窗口与所用时刻不同轴。
- **入口透传**：`workspace/bin/yi.py` 补齐 `--tz`／`--boundary` 旗标（与
  `runtime_template/bin/yi.py` 逐行一致）；`--tz`＋`--utc-offset` 仍 rc=2，
  `--boundary day` 仍发 `boundary_day_no_source`。
- **门覆盖**：`dev_tools/check_time_input.py` 正例补两条双轴判例（纽约 21:00、
  伦敦 23:30，核对四柱、回显与三轴时间戳）；未新增门、未扩评分视图。
- **未决／不冒充**：海外真太阳时与经度匹配属既有提示口径；流派性差异（命身宫、神煞等）
  本批不动。本批未做 10,000 随机时刻与独立 oracle 的大运对拍（属规则链审计批范围）。



> 本批只做八字侧时间边界改造；六爻侧接口本批不动（另一批处理）。未改 expected／案例书载
> 真值／评分／split，未放宽任何门判据或门限；对齐分仍是古籍案例对齐分，不代表现实预测
> 命中率。**口径新旧不可比**：day（交节日整日切换）与 instant（交节瞬间分柱）是两套边界
> 口径，两组读数不得直接比较。

- **节气时刻接表（A）**：时刻表真源落 `kernel/data/solar_terms/solar_terms_table.json`
  （4,824 条、1900–2100、北京 naive 整秒；主源 sxtwl，附 lunar-python 对拍，ΔT 口径差
  ≤1 分钟）；`kernel/sync_solar_terms.py` 逐字节分发到 `bazi/data/solar_terms/` 与
  `liuyao/data/solar_terms/` 副本（字节比对，手改副本判红）。内核新增
  `yishu_core.solar_terms.qualified_instant(year, index)`：表内标 `table`，表外回退 Meeus
  标 `approx_meeus`（±15 分钟）并发 `solar_term_precision_approx`。Meeus 代码保留不删。
  落位理由：发布包不含 `kernel/`（`devkit/build_release.py` 禁入 kernel），两科运行时不得
  跨科读对方目录，故走「kernel 真源＋两科逐字节副本」，`data/solar_terms` 与
  `data/runtime_tz` 已入 `INCLUDED_DIRS`，两个发布 zip 各自自包含。
- **默认精确交节分柱（B）**：`chart` 默认 `boundary="instant"`，年柱边界＝立春瞬间、
  月柱边界＝十二月「节」瞬间，`t < instant` 取前一年／月；`--boundary day` 保留但发
  `boundary_day_no_source`（无古籍明文、软件惯例）。`dayun.py` 起运岁改走同一瞬间接口；
  `approximate` 仅在 `precision=="approx_meeus"` 时为真，表内 table 实例为 false。
- **四态歧义（C）**：新增 `calendar_policy.boundary_certainty` 与 `boundary_ambiguities`
  （kind／fields／term／instant／precision／window／reason／candidates before/after）。
  minute ±1 分钟、branch 时辰两小时窗、unknown 当日全天、approx ±15 分钟覆盖交节瞬间即判
  ambiguous；确定柱不置空。analyze 层歧义时把依赖年／月柱的强弱、格局、喜用、忌神、大运、
  流年、胎元、调候置不可用，写 `conclusion.undetermined_reason`，`conclusion.candidates`
  透传两候选；不在两候选间静默取一边。
- **时区／DST／真太阳时（D）**：新增 `--tz <IANA>`，zoneinfo 求历史 utcoffset／dst 后先
  回拨标准时再入干支；`time_input.time_base` 记 tz／utcoffset_min／dst_min／
  standard_offset_min，DST 生效发 `dst_normalized`。`--utc-offset` 语义明确为标准时偏移
  （不含 DST）；中国 1986-05-04…1991-09-15 夏令时窗口内给偏移 8 只发 `dst_review_cn`、
  不改柱。真太阳时标准经线＝标准偏移×15°（不用 DST 偏移），透出 `standard_offset_min`。
  随包 `tzdata` 2026.6（Apache-2.0；IANA 库 public domain），归属见
  `data/runtime_tz/ATTRIBUTION.md`。
- **裁决案例登记**（依据 `scratch/audit-jieqi-impact-2026-11-24/adjudication.json`，只读
  审计件，不随包）：八字 18 例——可判定相符 4（MP058／MP060／MP126／MP338）；
  decided_conflict 4（MP100／MP118／MP178／MP374，instant 与书载四柱不符，书侧口径存疑）；
  ambiguous 10（MP176＋MT024／MT030／MT034／MT035／MT045／MT455／MT464／MT474／MT526，
  交节瞬时落在不确定窗内，两候选未决，不得证明任一侧）。前 5 例带书载四柱，已在
  `dev_tools/check_case_pillars.py` 登记为 `CALIBER_PENDING`：不计一致、不判红，未登记
  案例漂移仍判红。
- **契约／文档／测试**：`CONTRACT.md` 增 §四-ter「时间边界与不确定度」；`layer_contract.json`
  补 `time_input.time_base`、`conclusion.candidates`／`undetermined_reason` 白名单；
  `api_spec.md`／`bazi_time_input.md` 同步新参数、口径与警告码。新增
  `tests/time_boundary_test.py`（瞬间翻转 ±1min/1h/1day、四态歧义、DST 归一、标准经线、
  表外回退）。
- **基线与指纹**：金标准 40 例机械／措辞指纹按实测重落（drift_log 记理由：口径切换＋
  起运瞬间口径＋approximate 标记定义；四柱／pattern／strength／useful_gods 判读层未变）；
  回归哨兵 3 例 conclusion 指纹按实测更新，四柱期望未动。
- **下限与金标重落**：`BASELINE`／`DIM_HITS`／`FULL_CASES` 按 instant 实测重登记
  （tune 95.1／holdout 98.9；tune 满分 58、holdout 满分 289；维度命中见 `check.py`），
  旧 day 读数归档于 `BASELINE_DAY_LEGACY` 与本条目，两套不可比；`check_floors.snapshot.json`
  同步重置。金标双指纹按新口径 capture：机械 `9527ee48d6581176`、措辞 `814390d12a70534c`
  （旧 day `e675a905c585dc0e`／`9f66938f8d610790`）。
- **月柱歧义补漏**：歧义清单初版只比对已入节的上一节，漏掉「下一节就在当日」的翻转
  （如立春当日 12:00 对上一节小寒相距近月）；改为前后相邻两节（`prev_jie_before`／
  `next_jie_after`）任一窗口覆盖即出月柱两候选。
- **账台与契约白名单回挂**：六爻 `readout_ledger.py` 按实测回挂——bazi 脚本数 65→66
  （新增 `time_tz.py`；`gen_solar_terms.py` 入工具档，blocking 不变）、holdout 口径读数
  100.0→98.9（instant 口径，旧 day 值归档不可比）、api 合同键面 37→49（并入
  `layer_contract.json` 白名单键面作可达面；枚举值／警告码按约定写粗体）；tracked 完整性
  探针豁免随包 tzif 编译件目录 `data/runtime_tz/tzdata/zoneinfo/`（二进制无扩展名，
  文本表仍照常解码校验）。`layer_contract.json` chart 段补 `calendar_policy` 嵌套白名单
  （含歧义条目内层键）。
- **账台分维／基线元组回挂＋封存池漂移取证（终验收闭环）**：
  - 账台 `readout_ledger.py` 两条八字期望按 instant 实测重挂：分维 pillars 227/232、
    ten_gods／hidden_stems 208/213、tiaohou 48/51、pattern 53/53、cong_ge 19/20；
    基线 tiaohou 94.1／pattern 100.0／先验定答从 100.0／配对 b=39 c=0。旧 day 值
    （232/232、213/213×2、51/51；tiaohou 100.0、b=42）归档不判分，新旧不可比；
    未改 expected／评分／split、未调低门限、未剔案例。
  - `book_coverage` 台账按该器 `--write` 重算：24 份底本行 0 变空／0 改值；仅自动小结
    扫描文件数 502→532（本批新增 tz／节气表／测试件入扫描面）；未归属书名指针 188、
    未路由案例书 7、零引／低引名单不变。
  - 封存池只读诊断（未 `--write`、未重生成封存证据）：dts 池 15/15 成员与四柱／时刻
    零差异；神峰池按源行逐行比对四柱／重建时刻 0 差异，6 条封存案
    （SFC001／007／011／032／052／067）现与在册 SF001／SF002／SF003／SF004／
    ZC021／SF005 同四柱——属封存早于在册去重，**非** instant 口径年月柱翻转；
    `open_candidate_pools` 神峰池 3 行 engine_strength 漂移可归因 instant 口径
    （交节瞬间 day→instant 翻年／月柱，判卷结果仍「不适用·书载无强弱判准」，仅强度
    字段与 result_sha 变）：SFC073（2029-02-03 01:30）day 己酉/丙寅→inst 戊申/乙丑，
    中和→偏弱；SFC105（2068-01-05 17:30）day 丁亥/癸丑→inst 丁亥/壬子，中和→偏弱；
    SFC108（1926-04-05 00:30）day 丙寅/壬辰→inst 丙寅/辛卯，中和→偏旺。六爻应期池
    12/16 行候选漂移（候选 5→6、top1 重排）属六爻引擎侧改动，与八字 instant 口径无关；
    本批未改六爻文件。
  - 兜底字面量清理：`chart.py` `solar_term_precision` 兜底由已删枚举 `meeus_day`
    改为合法值 `table`；`bazi/` 全文无 `meeus_day` 残留，输出枚举仅 `table`／
    `approx_meeus`。
  - **B-1 L3 入口透传收口**：`runtime_template/bin/yi.py` 八字段补挂 `--tz`（IANA 名）
    与 `--boundary {instant,day}` 透传旗标；互斥／校验仍留在 chart 侧（`--tz` 与
    `--utc-offset` 同给 rc=2、`--utc-offset` 脱离 `--true-sun` rc=2），包装层不另写
    第二套口径。新增 `bazi/tests/entry_passthrough_test.py`：临时运行区现打技能包，
    经 yi.py 真实子进程验 `--tz Asia/Shanghai` 透出 `dst_normalized`、`--boundary day`
    透出 `boundary_day_no_source`，互斥负例 rc=2。
- **未决项**：六爻月建／日辰交节口径本批未动；歧义候选的逐份完整因子派生（每候选重跑
  strength／pattern 全链）留待后续批；MT 类仅日期案例不得用于证明任一侧。

## 2026-11-24 · checkpoint（终验收登记滞后收口：六爻行数 parity 对账＋书源覆盖台账小结重写）

> 配合本地 checkpoint；本轮无编排批次号。终验收发现两条 D 类登记滞后，均由前轮新增门／新脚本
> 带来；只更新登记值与官方台账小结，未改 expected／案例／评分／门基线／判据，未跨科写
> 六爻源码。六爻侧同日条目见 `liuyao/docs/CHANGELOG.md`。

- **改了什么**：
  - **D5 六爻门行数 parity**：`tests/liuyao_guard_parity_test.py` 登记常量
    `LIUYAO_LINES` 1171→1205（容许 ±20 不变）。1205 行逐块可指（现行
    `liuyao/dev_tools/check.py` 行号），门脚本串在门表内各出现一次、无重复成对登记：
    - A. 817 步级超时兜底：L29 `import subprocess`；L149–152 `STEP_TIMEOUTS` 表＋三行注释；
      L155–170 `run()` 签名／文档串／查表／`TimeoutExpired` 兜底改写；
    - B. [52] `check_expected_transcription.py` 挂载 L1077–1082；
    - C. [53] `check_warnings_lineage.py` 挂载 L1083–1087；
    - D. [54] `check_certainty_language.py` 挂载 L1088–1092；
    - E. 5cc4aa8 铜钱起卦门负例自证改写 L328–343：`try/except` 包造盘＋dict 级人造坏盘自证。
    `sync_najia_reference.py` 为 ondemand 同步器，经 `liuyao/tests/najia_reference_test.py`
    进门，不在 check.py 门表内，不贡献行数。另修本测试注释里一处跨科指针省略前缀
    （`tests/…` → `liuyao/tests/najia_reference_test.py`），使 doc_refs 门可解析。
  - **D6 书源覆盖台账**：走官方 `dev_tools/book_coverage.py --write` 重写
    `references/book_coverage.md` 标记区间；未手改数字、未触 `data/sources` 书源真值。
    逐格对拍：新增底本行 0、变空格 0、改值格 0；24 份底本逐格不变，唯一变化是自动小结
    扫描基数 496→502（前轮新入仓的时间输入参考文档／农历年表等被扫入）；零引 1 份、
    低引 9 份名单、未归属指针 188 处、未路由案例书 7 例均未变。
- **判据／可比性**：未改任何门判据、阈值、基线、expected、案例书载真值与引文逐字串；
  parity 登记值随现状实值更新并在注释内逐块归因（非抬阈值凑绿）；台账小结由工具按现场
  实算重写。
- **实测**：回执 `scratch/batch-registration-lag-2026-11-24.md`（D5 逐行归因、D6 三数、
  门 rc 表）。


## 2026-11-23 · checkpoint（时间输入功能集成：门挂载对账＋发布纳新＋能力边界落档）

> 配合本地 checkpoint；本轮无编排批次号。本批只做 816 批时间输入功能的集成收口，不改
> expected／案例／评分／既有门基线；六爻侧条目见 `liuyao/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **门挂载定档**：`dev_tools/check_time_input.py` 实测 2.07s（冷启动 3.77s），归**快档**，
    随 `check.py --fast`／默认完整跑同批执行，不进完整档专属区；本科 `check.py` [49] 已注册，
    `ci_fast.py`／`ci_full.py` 沿用调 `check.py` 既有接线（门内接线先例），未在 CI 直呼副本。
  - **账台对账（逐行归因，不抬期望凑分）**：`liuyao/dev_tools/governance_map.py` CURATED 补登
    `check_time_input`＝blocking——该门 816 批已被本科 `check.py` 引用，此前漏登记落入被引用
    非 blocking 软清单；重生成 `GOVERNANCE-MAP.json` 后本科脚本／blocking 计数据实回挂。
  - **api 合同键对账**：三层比对（chart／analyze 实出键 ↔ 根 `CONTRACT.md` §四表 ↔
    `data/rules/layer_contract.json`）确认 chart 11 键／analyze 33 键全部在册，代码无越界键、
    契约无漏登记；多出的记号命中为 `time`（视图名）与三个真太阳时警告码
    （`true_sun_day_crossed`／`true_sun_no_time`／`true_sun_meridian_mismatch`，已在
    `data/rules/warnings.json` 注册）。按记号约定这两类应写粗体而非反引号，属**文档记号越界**：
    仅改 `references/api_spec.md` 记号，未改契约白名单、未改 expected。
  - **发布纳新**：`devkit/build_release.py` INCLUDED_DIRS 增 `data/lunar`；bazi
    REFERENCES_ALLOWLIST 增 `bazi_time_input.md`；`NOTICE.md` §1 逐条声明内嵌 cnlunar MIT
    农历表（包内位置／取用范围）。两次构建逐字节对拍一致。
  - **能力边界文档**：根 `README.md`／`CAPABILITY.md` 写清公历／农历、真太阳时适用条件
    （显式经度＋时区偏移）、支持年份（农历 1901–2099，超范围 rc=2）、拒绝情形（闰月歧义／
    缺参／非法经度）、精度（NOAA 截断式 EoT，锚点最大偏差 0.81 分钟）、不解析历史 DST、
    节气边界保留原行为；上一轮「下一阶段独立立项」表述改为「已实现部分＋仍不做部分」逐条对齐。
- **判据／可比性**：契约层门 `check_layer_contract.py --selftest` rc=0；未改 expected／案例／
  评分／门基线；两个新门 `--selftest` 负例自证全过。
- **实测**：L3 重装后七场景实跑（普通公历／农历闰月显式成功／农历缺闰月标志 rc=2 不落盘／
  真太阳时缺偏移／缺经度 rc=2／真太阳时跨时辰／近子时 warning 在位／农历→民用→真太阳时组合），
  读数见回执 `scratch/batch-integration-2026-11-23.md`。
