# Yi 现实事件预测验证协议

**未注册的研究方案，尚无现实验证结果。** 八字、六爻分别登记、招募、训练对照和分析。相同事件上，本科方法能否比仅用事前背景少犯错？历史基率是次要对照。两科不合并分母，任何一科的结果不能替另一科作证。

## 先问新增输入能带来什么信息

设背景为 X，额外的卦或出生信息为 U，二元结果为 Y。假设给定 X 后，U 与 Y 条件独立。在固定背景 x 下，令 p 为事件发生概率，q 为使用 X、U 的规则预测发生的概率。其条件错判率为

$$p(1-q)+(1-p)q \geq \min(p,1-p).$$

左边是两种固定选择的损失的加权平均，不能低于其中较小者。右边是已知真实条件概率时的最低错判率，推导参见[贝叶斯分类器与噪声](https://perso.ens-lyon.fr/aurelien.garivier/teaching/lectureNotes.pdf#page=17)。这是待检验的假设下的上限分析。实际拟合的背景模型可能较弱，赢过它还须检查差异来自何处。

- 六爻要分开检验问题的上下文、时间和原始爻值。若爻值是与结局独立的随机量，仅增加爻值不能带来额外信息。时间戳和问题选择本身可能有信息，须设置保留两者的对照。一事只占一次，检验使用封存结果。
- 八字由出生记录与历法确定。给定完整原始输入后，确定性变换不会凭空增加信息。它可能使有限样本上的拟合更容易。除背景对照外，预设一个使用原始年龄、季节、出生时间精度等自然变量的对照，检查改善是否只是原始变量的代理。
- 主试验给出两种实际流程的相对表现。若要主张某项术数特征有独立贡献，须额外比较相同学习器的 X 与 X 加该特征，保持训练量与选模预算相同，并通过负对照。不得把相关性改写为因果。

## 两项独立的低风险研究

| 项目 | 六爻 · 日常回复可行性试点 | 八字 · 自愿学习候选研究 |
|---|---|---|
| 唯一问题 | 这位朋友会在七天内回复我的消息吗？ | 我能在九十天内完成这门兴趣课吗？ |
| 入组 | 成年人自然发出的首条合格私信，双方确为朋友，封存时尚未获答。不得为研究诱发联系 | 成年人已自愿报名、尚未完成的首门非学历兴趣课。固定平台与结课标准，排除涉及升学、就业考核的课程 |
| 事件为 1 | 封存后 168 小时内，原会话收到指定朋友的首条人工文字答复。自动消息、表情反应和跨渠道联系不计 | 封存后 90×24 小时内，平台首次记录该课达到预定结课标准。报名、浏览或自报完成不计 |
| 背景字段 | 渠道、发送时段、已等待时长、消息类型、既往联系频次及回复时延 | 年龄段、报名时长、课程负荷、当前进度、既往完课记录、近期学习频次、可用学习时间和日历月份 |
| 启动前提 | 一事一卦，保留原始爻值、时刻与固定问法。先核对取用、明确方向覆盖和七天期限。通用成败方向缺少指定事件及精确时限的绑定，直接专题弃权。学习专题仅把合格的通用方向当作输入 | 先核实出生时间及误差，锁定历法、推演口径与观察期。将生扶、克泄耗作为新增输入，由更早的完整观察窗训练模型。缺合格历史时不拟合，禁止从泛泛的学业评语追认成败 |

两项观察窗均为 `(封存时刻, 截止时刻]`，记录时区。证据完整覆盖且未发生才记 0，失联、记录中断或撤回导致无法判明均记未知。预先规定凭据和异常裁定，原文及个人标识不入分析表。六爻试点若只能判断一般趋势，不得擅自改成七天预测。

## 冻结与执行

1. **预注册。** 每科独立封存版本、输入清单、方向映射、去重键、最小有意义的错判率降幅 δ、最低覆盖与核验门槛、分组、样本量、停收日和分析脚本。用独立先导估算分歧及失访，按配对设计规划人数。先导不入确认集，不按中途胜负延长。未满足前提只报告可行性。
2. **同题对照。** 用更早、同来源、同终点的独立样本冻结历史基率及分母。固定历史多数类 R，发生比例至少一半取 1，否则取 0。用同一开发集训练仅含表列事前背景的正则化逻辑回归 X，冻结缺失处理、阈值和弃权规则。Yi 和 X 任一方弃权或失败，该方独立回退 R，双弃权双方均取 R。主比较是两方回退后的结果，次比较是回退后的 Yi 对 R。缺合格历史样本或未建立 X，均暂停主检验。
3. **隔离和盲核。** 取得同意并约定退出、保管和删除方式。连续登记，每人首件。训练、调参、确认按时间切分，参与者、家庭、同一收件人或共享事件不得跨集。结局发生前按匿名事件号同时封存输入、各方预测与时间戳。预测者看不到后续信息，受试者不接收报告或建议。两人不看预测，按最少必要凭据独立裁定，分歧交第三人。先锁定结局和缺失原因再解码，保存所有弃权、错误和偏离。
4. **消融和负对照。** 若另训练背景加术数特征的联合模型，用同一训练流程去除术数特征复验，单列增量。在同科内固定事前背景、时间与弃权状态，计算错配已封存方向的完整条件分布。分层和分析脚本须在揭晓前锁定。六爻不重新起卦。若错配仍有相近增益，先排查样本选择和时间线索，不能归因于本人盘卦。

## 报告与失败判据

- 主分析 `background_with_fallback` 包括全部已到期且经人工核验的事件。每件计算回退后的 `X 错判指示 − Yi 错判指示`，取均值为降幅，正值有利于 Yi。普通试点报告四格配对数、分歧数和按人整对重采样的 95% 区间。独立确认试验另按下文全员区间判断。若存在相关簇，须启用下文的社群描述模式。确认性检验需要独立预注册整簇分析。
- 单列入组、到期、已核验、弃权、失败、回退和失访人数。以全部到期事件为分母，报告回退前双方各自及共同明确给方向的覆盖率。`background` 只比较双方共同可答且已到期核验的事件，单独报告样本量和效应，不能替代主比较。
- 对每件到期未知事件用同一结局分别代入 0 和 1，求两次配对差的最小值与最大值。将各最小值之和加到已知差值总和，再除以全部到期数，得到最坏界。改用最大值得最好界。未到期另列。六爻按联系频次和渠道、八字按课程负荷和入组进度分列人数、覆盖、缺失与效应，检查是否只覆盖容易的组。小组只作描述。
- **超过背景的条件**为独立确认集达到预设质量门槛，主效应区间下限高于 δ，且无泄漏或未解释的负对照异常。缺失界限容许反向时不能外推到全体入组者。若无分歧、样本不足、区间跨门槛或仅胜过 R，结论为尚未证实超过背景。揭晓后修改规则须换新样本复验。

**心理学评价另设队列。** 本人报告、错配报告与通用文案的盲评只衡量辨认或贴合感。历法一致性、古籍案例对齐分及读者偏好均不能代替独立事件核验。子时分日规则的比较另见[八字边界预注册模板](../docs/BOUNDARY-PREREGISTRATION.md)。

## 从分析结果封存候选

以下入口只使用显式传入的外部资料。先用自检验证程序。真实招募、研究注册、独立保管和盲核均未启动。

| 分组 | 程序实际检验的问题 |
|---|---|
| [八字](../bazi/docs/EVENT-PILOT.md) `course_90d` | 用相同历史人在 2,160 小时窗内的核定结局训练 X 与 X 加生扶、克泄耗。增量方向允许为正、负或零 |
| [六爻](../liuyao/docs/EVENT-PILOT.md) `reply_7d` | 原始判断能否直接绑定 168 小时内的指定回复。现有判断达不到这项要求，直接弃权。回退成绩不能归为六爻成绩 |
| 六爻 `reply_7d_learned` | 更早的同题完整七天记录中，加入通用方向这一列能否降低后续错判。拟合可以学到相反方向。禁止直接拿特征当标签 |

学习专题沿用背景的标准化、正则化、阈值和训练人群。直接专题只训练背景。必须事先选定专题，不得看完结果再换专题或删除弃权者。历史有不合格结构时学习专题整批停止，先报告缺失率与原因。完整历史的选择可能造成偏差，不能将结论外推到未覆盖人群。

**输入**　每个计划只含一科一题一版。匿名单位编号不交叉，所有时间带时区。统一以 `sealed_at` 为背景快照时刻，程序以实际经过的小时数自动算窗末，拒绝手填方向与逐人自选期限。历史的 `observed_at` 是完整观察窗结束后的核定时间。

| 位置 | 仅允许的字段 |
|---|---|
| 计划顶层 | `subject, topic, version, train_end, registered_at, validation_start, validation_end, analysis_at, features, history, predict` |
| `history` 各行 | `unit_id, sealed_at, observed_at, x, outcome`，两个学习专题还须给 `analysis` |
| `predict` 各行 | `unit_id, sealed_at, x, analysis`，显式缺结构填 `null`，保留该单位并记录弃权 |
| 登记表顶层 | `subject, topic, version, entries` |
| `entries` 各行 | `unit_id, sealed_at, receipt`，仅保留匿名编号、封存时刻和该人的原始收据 |
| 盲核表顶层 | `subject, topic, version, results` |
| `results` 各行 | `unit_id, receipt, state, resolved_at`，状态与核定规则同下文 |

**社群描述模式。** 若多人来自共同家庭、收件人、课堂或协作网络，在计划顶层增加 `"social_context": true`。相同招募来源与可能相互影响的群组是两个维度。每条 `history` 和 `predict` 都额外提供 `cluster` 与 `source`，如 `"cluster":"g09","source":"s02"`。两个标签均限 1 至 64 个 ASCII 字母、数字、下划线或连字符，以字母或数字开头。仅用随机代号。独立保管人事先按可能的关联把互联的人归到同一簇，一人仍只取首件。研究单位跨组重叠且无法妥善归簇时暂停。未启用时省略这三项。

这些标签只用于分组。历史标签进入训练材料摘要，个人标签随本人收据封存，不能在 `results` 里补填。社群标签核对依赖逐人收据或符合条件的顶层 `sealed_sha256`。内层 `audit.inputs_sha256` 只复核建模与配对输入。任何簇同时进入训练和验证均拒收。默认允许同一招募来源。

**新来源外验。** 若要检验换来源后能否复现，另立计划，同时启用 `"social_context": true` 和 `"source_holdout": true`。不启用时省略后者。在拟合前核对历史与完整候验名单，来源有交集就拒收，未到期或可能弃权者也不能排除。核验报告的 `social_context.source_counts` 给出训练、候验、重合来源数。核对限于给定代号，须由独立保管人核实来源、整簇关系和此前未参与选模。不能给同一来源改名。

结局核验后，`social_context` 给出逐人、按簇等权、按来源等权的差值、缺失界及每次整组剔除后的范围。固定预测时只计实际去掉已核验者且仍有已核验者的删除。只有一个或没有已核验组时标 `insufficient_groups`，删组范围与方向为 `null`。后缀 `_flip` 指严格反号，`_erases_gain` 指原有正差变为零或负数，无法比较时为 `null`。不输出标签，不计算独立人显著性、逐人重抽区间或个人错配推断。计算、反例与解释见[古籍命题与跨学科检验](../docs/INTERDISCIPLINARY.md)。运行下文命令时无需额外旗标。

**逐来源重训。** 若要问“拿掉本来源全部历史后，两臂从其他来源学到的关系能否迁移到这里”，用 [transport.py](../devkit/research/transport.py) 单独登记。八字仅用 `course_90d`，六爻仅用 `reply_7d_learned`。直接七日方向仍按原协议弃权。两科分开执行。

1. 采用上表完整计划，开启 `social_context`，省略 `source_holdout`。历史与候验必须覆盖相同的至少两个来源，所有候验者按 UTC 同一时刻封存。来源代号事前固定，一簇限于一源。全体先查跨期重号、同簇和版本，再按来源代号升序分折。每折把本源全部历史剔除，重训背景与增强两臂，只验证本源。任一折无法拟合即整批停止。
2. 在揭盲前独立保存完整名单、模型版本与第一次输出。整批摘要绑定合并参照及全部折。按 `unit_id` 字符串升序逐人绑定 `unit_receipts`，不能按折拼接或借用普通试点收据。下例中 `$plan` 是计划路径，`$digest` 来自事前独立留存的 `sealed_sha256`，`$facts` 是全部单位的盲核表路径。最后一行留到独立核验完成后运行。

```powershell
python -B devkit/research/transport.py --selftest --json
python -B devkit/research/transport.py --plan "$plan" --json
python -B devkit/research/transport.py --plan "$plan" --outcomes "$facts" --sealed-sha256 "$digest" --json
```

3. 先看 `audit.person` 的逐人差、`audit.source` 的各源等权差，和未剔除本源历史的 `audit.pooled`。正值表示背景比增强多错。每折 `audit` 含历史多数回退，`joint` 只算共同作答。每折及汇总的 `decomposition` 把净少错人数拆为共同作答的 `net` 与补位的 `fallback_net`。两组分母不同，不可直接相加比例。依赖回退、方向相反、没有可核共同作答时分别标 `gain_requires_fallback`、`joint_opposes_primary`、`no_joint_verified`。即使各折含回退的界均严格为正，也先检查这些标志。
4. 每源已核净少错人数为 S，已核人数 v，未核且两臂异向人数 u，入组人数 n。已核点值 S/v，全部入组的缺失界为 [(S−u)/n, (S+u)/n]。逐人合计后计算，来源等权分别平均各源的值与上下界。任一源无人核验时，来源等权点值停报，该源仍计入界。所有人都未核验时两种点值均停报。

整批复算匹配后才读取核验文件。结局本身、来源与身份是否真实，名单是否完整，时间是否可信，仍须独立核查。不同折可共用训练样本，不能当作多次独立试验。选模后仍需以未参与选模的新来源独立外验。

`features` 从本科允许的背景字段中事先选定，`x` 必须逐项完整。省略的字段列入 `omitted_background`，不能只选容易赢的背景。`analysis` 传本科程序给出的结构对象。用匿名编号，删除不需要的自由文本和身份信息，保留必要的时间及结构证据。不得上传私人原始资料。八字按可解析的出生日期保守筛查，封存时的 UTC 日期在 18 岁生日当天或之前均拒收。所有人均须事前独立核验资格和同意。程序无法验证实际年龄、同一人重复登记或伪造的快照。

### 滚动入组与独立登记

首人入组前冻结历史、背景字段、代码版本、终点和完整时间表。分析截止 `analysis_at` 不得早于 `validation_end`。此后只向 `predict` 追加原始行。每份收据绑定公共计划、训练资料、研究代码、该人原始输入及双臂方向，学习专题还绑定分层方向。改写计划中的原始时间字符串也可能改变收据。旧试验须用原提交和原收据复算，禁止揭晓后重签。

在仓库根用 PowerShell 执行。除摘要 `$digest` 外，以下变量均为脱敏 UTF-8 JSON 文件路径。先用合成自检确认程序可运行。

```powershell
python -B devkit/research/event_pilot.py --selftest --json
```

1. **每人当场登记。** `$onePlan` 的 `predict` 只放本次入组的一人。`--registry-entry` 只输出含一行 `entries` 的登记表，不接受名单、核验表或总摘要。独立保管人当场留存原件，核对科别、专题和版本一致后，把该行追加到 `$registry`。弃权者也要登记。命令不会自行写入文件。
2. **先核对名单。** `$plan` 含截至本次的全部入组行，`$registry` 含同期全部登记。程序按匿名编号逐一核对封存时刻和复算收据，不按行号拼接。报告中 `registration.batches` 是不同 UTC 封存时刻数，同一时刻的不同偏移写法算一批。`registration.matched` 是登记匹配人数，未给名单时为 `null`。
3. **最后盲核。** 盲核者只获得编号和核验条件。全部观察窗结束并锁定结局及缺失原因后，保管人按编号附上原始收据，形成 `$facts`。每人都须有一行，包括弃权、失访和证据不足者。程序先查名单，再打开盲核表。重复、遗漏、换人或错配收据均拒收。

```powershell
python -B devkit/research/event_pilot.py --plan "$onePlan" --registry-entry --json
python -B devkit/research/event_pilot.py --plan "$plan" --registry "$registry" --json
python -B devkit/research/event_pilot.py --plan "$plan" --registry "$registry" --outcomes "$facts" --json
```

**单一封存时点兼容原入口。** 同一 UTC 时刻一次性入组可事前独立保存 `sealed_sha256` 作为 `$digest`，并按匿名编号字典序保留 `unit_receipts` 与各人的对应关系。总摘要由排序后的收据字符串数组按无空白 JSON 编码再取 SHA-256。跨时点核验必须给 `--registry`，只交合并摘要会被拒绝。若同时给登记表和总摘要，两者都要匹配。

```powershell
python -B devkit/research/event_pilot.py --plan "$plan" --json
python -B devkit/research/event_pilot.py --plan "$plan" --outcomes "$facts" --sealed-sha256 "$digest" --json
```

**核验边界。** 工具只核对给定材料与计划时间。登记表保持原样时，同时从计划和盲核表删掉一名失访者仍会被发现。若三份材料一起漏登，或事后重造全部收据，程序无法识别。真实登记时点、名单完整性和人员独立性须由外部核实。报告保留原始作答数、弃权原因、历史常数列和错配结果。没有可用历史、全部弃权或训练列恒定时，不能用主比较宣称结构有效。

## 独立确认试验怎样执行

先填[采样和盲核操作单](../docs/CONFIRMATION-SAMPLING.md)。确认入口只支持逐人独立的 `course_90d` 和 `reply_7d_learned`，逐科运行。两臂须用同一批完整历史、相同算法和本科**全部**背景列。学习专题只给增强臂增加指定结构。直接判向、分组样本、背景缺列或历史候选列全部恒定均不接收。若共享课堂、收件人或事件使人际相关，须另做整簇设计。不得通过改编号套用本节区间。

### 无须个人资料的预算试算

`--design` 的 JSON 只填 `target_n`（固定独立入组人数，至少 2）、`delta_bp`（实用降幅，0 至 9999）、`min_coverage_bp`（最低共同作答比例）、`min_verified_bp`（最低全员核验比例，后二者取 1 至 10000）。比例按基点填整数，100 基点为 1 个百分点。另用 `--planning` 给出五个事前假设。`subject` 取 `bazi` 或 `liuyao`，`effect_bp` 为全员预期净降幅（−10000 至 10000），`discordant_bp` 为回退后两臂异向的场景比例，`unknown_discordant_bp` 为**占全体入组者**的未核异向上限（两者均取 0 至 10000），`power_bp` 取 1 至 9999。不得用确认集观测值倒推假设。

下面的 PowerShell 示例只写系统临时文件。数字为教学假设，未获现实先导支持。替换 `subject` 可单独试算另一科。

```powershell
$tool = 'devkit/research/confirmation.py'
$design = [IO.Path]::GetTempFileName()
$assumptions = [IO.Path]::GetTempFileName()
try {
    '{"target_n":100,"delta_bp":200,"min_coverage_bp":9000,"min_verified_bp":9500}' | Set-Content -LiteralPath $design -Encoding utf8
    '{"subject":"liuyao","effect_bp":500,"discordant_bp":1000,"unknown_discordant_bp":50,"power_bp":8000}' | Set-Content -LiteralPath $assumptions -Encoding utf8
    python -B $tool --planning $assumptions --design $design --json
} finally {
    Remove-Item -LiteralPath $assumptions,$design
}
```

先看 `target`。示例要求至少 90 人共同作答、95 人完成核验。但 100 人的 50 基点上限只允许 0 人未核且异向。即使仅 1 名异向者失访也违背该假设。再看 `feasibility`。示例中即使异向的 10 人全由增强臂胜出，区间下端仍不能超过 2 个百分点。`required_net` 按异向人数的奇偶性取可达净胜数，不可能时为 `null`。`can_rule_below` 检查反向的极端情形。二者都假定完整核验。`meets_budget` 只比较人数，必须另查 `flags`、可达性和可执行性。假定净效应超过异向率时，二者不相容。

**保守的充分预算**　记预期净降幅为 g，实用门槛为 δ，未核异向上限为 r，β 为 1 减去设定把握度。各量换成比例。J=1 表示事前只检验一项，J=2 表示两科各固定一项并要求两条区间同时覆盖。事前选定 J，不能按结果挑选。两科从不合并人数。给定冻结的训练与规则，每个人的完整配对差在 [−1,1]。按 [Hoeffding 定理 2](https://www.cs.rpi.edu/academics/courses/spring06/random/hoefding.pdf#page=4)，固定 N 个独立单位的双侧半宽取 `h = √(2 ln(40J) / N)`。每个未核异向者至多使完整样本的均值向不利方向移动 2/N。工具求满足下式的最小整数 N。

```text
|g − δ| − 2r > h + √(2 ln(1/β) / N)
```

若均值假设成立，达到此预算时，“未核异向比例没有超过 r，且区间未在假设方向越过 δ”这一联合事件的概率至多为 β。该界逐科适用，不能解释为给定失访后的条件把握度，也不保证两科同时成功。左端不为正时，这条充分界给不出有限人数。它不代表其他设计也无法检验。计算未计入招募、历史积累、先导或独立性审查的损耗。

| 假设 g | 未核异向上限 r | 单项所需入组 | 两科同时区间每科入组 |
|---|---|---:|---:|
| +5 个百分点 | 0 | 22,604 | 25,118 |
| +5 个百分点 | 0.5% | 50,858 | 56,515 |
| +5 个百分点 | 1% | 203,431 | 226,057 |
| 0，检验能否排除 2 个百分点的增量 | 0 | 50,858 | 56,515 |

表内统一假定 δ 为 2 个百分点、β 为 0.2。预算过大时先报告先导可行性，不能降低已登记的门槛、凑行数或边看结果边续收。

### 首人入组前到揭盲

沿用上文文件格式。下面的变量为独立保管的文件路径。`$design` 改用实际登记的四项设计，`$training` 的 `predict` 必须为空数组。取首行输出的 `protocol_sha256` 作为 `$protocol`，连同分析程序、研究登记表、选定的 J 和可信时间记录分开保存。摘要绑定程序映射、历史、时间、背景列和四项设计。人员资格、采样字典、J、规划假设与独立保管过程仍需在外部登记核对。

```powershell
python -B $tool --plan $training --design $design --freeze
python -B $tool --plan $one --design $design --protocol-sha256 $protocol --registry-entry
python -B $tool --plan $plan --design $design --protocol-sha256 $protocol --registry $registry
python -B $tool --plan $plan --design $design --protocol-sha256 $protocol --registry $registry --outcomes $facts
```

第二行每人入组时执行一次，`$one` 只含一名候验者，目标人数不改。将专用 `entries` 追加到独立保管的登记表。足额后才用完整 `$plan` 执行第三行核对。仅一个 UTC 封存时点也可用事前独立留存的 `--sealed-sha256` 代替 `--registry`。末行须等全部到期、盲核表锁定后再运行。收据按匿名编号字符串升序对应，不能借用普通试点收据。若只给收据而省略首人前摘要，`protocol_checked=false`，不能据此证明首人前注册。工具无权核实真实时间或阻止另行偷看结果。

### 判读与匿名复算

配对四格中 `model_only` 减 `baseline_only` 得已核净胜数 S。全部入组 N 人中，u 人未核且两臂异向。主项估计的完整样本范围为 `[(S−u)/N, (S+u)/N]`。各向外再加半宽 h 并截在 [−1,1]，得到均值的保守区间。确认流程保留逐人背景复算与分层错配，不重复做普通试点中仅对已核者的重采样和零差检验。

- 单项读 `audit.interval.ci95` 与 `audit.decision`。两科同时检验时分别读 `audit.simultaneous95.ci95` 与 `audit.simultaneous_decision`。前者不能替换事前约定的后者。
- 质量不足先报 `insufficient_quality`。上端严格低于 δ 报 `below_margin`，只排除所设量级。触及或跨过 δ 报 `inconclusive`。下端严格高于 δ 仍须查看 `flags` 与 `attribution_flags`。风险未排除报 `review_required`。其余也只到 `above_margin_pending_external_checks`。所有路径均保留 `real_world_gain=not_established`。
- 逐一检查历史多数、共同作答、回退、同背景错配和非线性对照。训练列恒定或冗余、确认组只有一种背景、错配超额不高于 δ 等都可能妨碍归因。`repeated_predictor_inputs` 仅提示核实重复，同值不等于同人。精确错配无变异、计算量超预算或尾概率下溢时不得把空值当零。
- 若协作方只能提供匿名汇总，可提取 `audit.counts` 后运行 `python -B $tool --counts $counts --design $design`。只收 `primary`（含回退）和 `joint`（共同作答）两组，各给 `cells` 四格 `both_correct, model_only, baseline_only, both_wrong`、未核总数 `missing` 和其中的异向人数 `missing_discordant`。共同作答须逐格为主项子集，未核同向、异向也分开核对。汇总能复算区间与质量门槛，无法审计分层错配、名单、独立性或时序，不输出确认判定。

## 背景本身能否解释增量

设背景 X 为既往结课次数，另加一列 Z 表示次数的奇偶。Z 可以直接从 X 算出。在结课倾向随奇偶交替的合成样本里，线性模型加上 Z 就能少错。若据此把改善归功于一项独立信息，就会误判。可用以下命令复算这个反例。

```powershell
python -B devkit/research/nonlinear.py --selftest --json
```

两科学习专题保留原主比较，另做精确分层的敏感性分析。事前固定字段、数值精度和人群。仅用历史资料，分别按完整 X 和完整的 X 加结构值分组。在对应历史组内，令 n 为人数、k 为已核定发生人数，按 `(k+1)/(n+2)` 平滑，达到一半记为发生。每组至少 4 人才允许作答。这是排错的工程门槛，无法保证统计精度。缺少历史支持的连续值、缺失结构和未见组合都不能临时改分箱、找邻居或取反方向。

先看 `nonlinear.support` 中两边各有多少人可答。增强方可答者中，`model_with_contrast` 统计同一背景下至少有两种结构组合各有 4 条历史支持的人数。其余人计入 `model_without_contrast`，不能从他们的预测中辨别结构和背景各自的作用。结局核验后，`nonlinear.audit` 只在两边均可答、结局已知的**同一批人**上报告分层与线性的净少错人数，均为背景错判数减去加入结构后的错判数。没有共同可核验者时结果为空。这个子集偏向常见组合，不能与全员回退主项直接相比。若线性改善在分层后消失，先检查背景表达能力、组内变异与选择偏差。即使两项都改善，也须独立确认。六爻直接判向组不计算此项。

结构内各层均拒收协议中的结局或随访字段，键名忽略大小写和下划线。自由文本和任意别名仍须人工排查。原盘声明的引擎、规则和书源版本必须一致。缺版本的精简投影不能与具名版本混用。全组均省略或均标明未知也无法证明真实来源。八字任一可解析出生日期均先做年龄筛查，时辰边界弃权不能绕过资格核对。

对“首次发生”的同一事件，短窗发生必然意味着较长窗也发生。若七天倾向发生、八天却倾向不发生，两次通用判词不能直接充当累计概率。独立的[首次回复多期限检验](../docs/EVENT-HORIZONS.md)处理这一问题。它不能改变已登记的七天终点。

## 已封存方向的独立复核

每份 UTF-8 JSON 限一个 `subject`（`bazi` 或 `liuyao`）、一个 `topic`、一个 `version`，以下合称分组字段。每人首件，历史与验证的匿名 `unit_id` 不能重复或交叉。所有时间均用带时区的 ISO 格式，按实际时刻比较。

```text
observed_at ≤ train_end ≤ registered_at < validation_start ≤ sealed_at == window_start < window_end ≤ validation_end
```

**先算背景。** 背景文件顶层为三个分组字段和 `train_end, features, history, predict`。训练只读截止时已核定的历史，历史行填 `unit_id, observed_at, x, outcome`，预测行填 `unit_id, as_of, x`。行内如另写分组字段须三项齐全并与顶层相同。历史特征也必须按当时预测前可见的信息重建。每行预测须满足 `train_end < as_of ≤ sealed_at`，不得利用后续互动。

`features` 是预注册的非空、不重复的本科字段名数组，`x` 为恰好包含这些键的对象，值须为完整、有限的非负数。事前固定分类编码、统计时段和单位。

| 科别 | 可选背景字段 |
|---|---|
| 六爻 | `channel_flag, sent_hour, wait_hours, message_type_flag, prior_contacts, prior_reply_hours`。两种标记取整数 0 或 1，发送小时为 0 至 23 的整数，联系次数用整数 |
| 八字 | `age_band, enrolled_days, course_hours, progress_fraction, prior_completions, study_sessions, available_hours, calendar_month`。月份为 1 至 12 的整数，进度取 0 至 1。年龄档、计次用整数 |

背景模型只按训练集均值和总体标准差做标准化，常数列置零。优化目标为总负对数似然加斜率平方和的一半，截距不罚。预测概率至少 0.5 取 1。历史必须同时包含 0、1 两种结局，仅满足这一条件不能保证训练充分。缺值、非法输入或拟合失败导致整份拒算时，须核对来源并按预案处理，禁止将整批失败改写成逐人弃权。

拟合残差按标签对称计算。历史中若四人的背景值为 0 且结局为 0，另四人的背景值为 2 且结局为 1，背景值 1 处的概率应为 0.5。旧算法曾在此处因舍入把方向误判为 0。接近极小值时，即使损失降幅小到无法区分，也须核实梯度最大绝对值不超过 `fit.tolerance` 才算收敛。修正可能改变临界方向及试点代码指纹。复核旧研究须同时恢复原代码、原输入和原收据，不能用新算法覆盖已封存方向。

**再封存配对。** 检查两文件的分组、训练截止、历史 ID 与结局一致。将背景输出 `predictions` 的 `unit_id, as_of, baseline, probability` 按 ID 与独立生成的模型记录一对一核对。核查编号集合完全相同、无重复且时间合规，禁止按行号拼接。只将封存的 `baseline` 写入审计行，概率留在背景报告。漏行或冲突应先纠正，不能自动补成弃权。

| 审计文件位置 | 必填字段 |
|---|---|
| 顶层 | 三个分组字段、`unit_definition, event_definition, train_end, registered_at, validation_start, validation_end, history, pairs` |
| `history` 每行 | 重复三个分组字段，加 `unit_id, observed_at, outcome`。沿用背景训练的同一历史，去掉 `x`，结局只接受整数 0 或 1 |
| `pairs` 每行 | 重复三个分组字段，加 `unit_id, sealed_at, window_start, window_end, model, baseline, state, resolved_at`。两个方向均为整数 0、1 或 `null`。弃权和失败原因另存，审计文件不加字段 |

`occurred` 的 `resolved_at` 取事件发生时刻，必须落在 `(window_start, window_end]`。`not_occurred`、`lost`、`unverifiable` 分别表示未发生、失访、证据不足，填窗末或之后的核定时刻。`pending` 填 `null`。所有封存与已核定时间不得晚于审计截止 `--as-of`。它与背景特征时点 `as_of` 分开。仅窗末不晚于审计截止者计为到期，提前已知发生但未到期也暂不纳入。审计文件严格按表填报，不接受额外字段、布尔值或浮点分数。

在仓库根的 PowerShell 中，`$backgroundFile`、`$studyFile` 分别指向脱敏背景、审计文件，`$cutoff` 为预先约定的统计截止时间。自检只使用合成记录。先生成背景预测，按上述步骤封存并对齐。全部观察窗结束后再按计划审计一次。

```powershell
python -B devkit/research/background.py --selftest --json
python -B devkit/research/background.py --input "$backgroundFile" --json

python -B devkit/research/forecast_audit.py --selftest --json
python -B devkit/research/forecast_audit.py --input "$studyFile" --as-of "$cutoff" --json
python -B devkit/research/verify_study.py --selftest --json
python -B devkit/research/verify_study.py --study "$studyFile" --background "$backgroundFile" --as-of "$cutoff" --json
```

## 数学计划

以下各量取主项 `background_with_fallback`。令 N 为到期总数，n 为 `verified`，b、c 分别为 `cells.model_only` 与 `cells.baseline_only`。主效应 `observed_delta = (b−c)/n`。若到期未知项中有 u 对回退后方向相反，则 `delta_bounds = [(b−c−u)/N, (b−c+u)/N]`。这是全部到期者在未知结局下的界限。分母为零时相应值留空。原始覆盖率看 `pre_fallback` 和 `background.coverage`，次比较看 `historical`。

- **复核原始基线。** `verify_study.py` 逐一核对两侧单位、历史截止、题目、版本和每条历史结局。若背景输入晚于封存、缺失背景方向或方向与复算不同，拒绝出具一致性结果，不能事后填改原始记录。原始审计仍由 `forecast_audit.py` 保留全部弃权及失败，另列协议偏离。两个工具均不承担登记或结果认证。比较同一独立单位内的方向差，参照[配对重采样](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)和[时间隔离要求](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage)。
- **配对区间。** 把 n 人的错判差按 −1、0、1 排列，每次按人有放回抽 n 对求均值，固定种子 `20261231`，重复 10,000 次。`bootstrap.ci95` 取排序后第 250 与 9,750 个均值，按最近秩法输出四位小数。该区间只反映已核验者的抽样波动，无法消除失访和选择偏差。
- **分歧检验。** 令 m=b+c。在独立配对、零假设下分歧方向等可能时，双侧精确 McNemar 检验给出 `p_two_sided = min(1, 2 × P[Binomial(m, 1/2) ≤ min(b,c)])`。无分歧不检验，`p_underflow` 表示数值下溢，不能报告为零。显著性不代替预设降幅门槛。
- **普通试点重采样不适用。** 无方向分歧、n 少于 30、差值恒定或区间退化时记录 `bootstrap.reason`，区间留空，不宣布超过背景。30 只是程序下限，分歧稀少时区间仍可能不稳定。工具不能证实封存真实性、样本独立性、盲态或对照公平性，错配对照须单独解读。

## 错配后仍能赢吗

若模型只看封存时段就能猜中，打乱同一时段内的个人预测也可能赢。先检查这类反例，再考虑规则是否值得继续验证。

**事前核对**　同批封存时将结局置为 `pending`、核定时间置空，以封存批次截止时刻运行上面的配对命令。将输出的 `inputs_sha256` 连同代码版本、分析时间和研究计划交独立保管。核验时用原输入，只填写结局和核定时间，在同一命令追加 `--sealed-sha256 "$digest"`，其中 `$digest` 为事前留存值。改变方向、时间、背景值、特征清单或纳入单位均会改变摘要，即使背景分类未变。按匿名 ID 排序后计算，单纯换行序不影响。未提供事前值时 `input_check=unverified`。相符仅说明两份输入一致。摘要本身不能给出可信时间戳，也不能验证外部计划或脚本版本。滚动入组须逐次独立留存原记录，不能用事后合并摘要替代。

**分层与分母**　配对复核要求背景方向完整并能复算。按已登记的全部背景字段取值、UTC 封存日期和小时、观察窗长度、模型是否弃权严格相同分层。只在到期已核验者中置换层内模型方向。弃权者留在本层，按原历史多数类补位。主项和错配项的核验人数、原始降幅必须一致。若分层过细，应在新研究开始前调整设计，不得揭晓后合并稀疏层。

**精确计算**　某层 n 人中模型报阳 m 人、结局为阳 y 人。均匀错配时交集人数 K 取 k 的权重是 C(y,k) × C(n−y,m−k)，预测正确数为 n−m−y+2k。各层权重卷积给出错配后总正确数分布。背景正确数固定。对照方法可参阅[超几何分布定义](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.hypergeom.html)。`matched_control` 报告以下量。

| 字段 | 解读 |
|---|---|
| `observed_delta`、`expected_shuffled_delta` | 原配对和随机错配相对背景的错判率降幅，按人等权 |
| `excess_delta`、`excess_bounds` | 两者之差，以及对全部到期者补全未知结局后的最小、最大值 |
| `variable_n`、`variable_blocks` | 方向与结局都存在变化的层中有多少人、多少层。其余人仍在总体分母中 |
| `p_ge` | 假定层内可交换时，错配结果至少与实际一样好的单侧概率。仅探索关联，不能替代主检验 |
| `status` | 没有核验者、没有可变层、超出计算预算或数值下溢时不报概率，原因分别为 `empty`、`no_variation`、`budget_exceeded`、`underflow` |

已核验者的每层超额正确数为 2(k−my/n)。跨层按分数精确求和，再除以总人数，避免正负抵消后因舍入误报优势。计算缺失界时按全部到期者重算各层的 m 和 n。对每人的二元预测 a，层内超额正确数中其结局的系数是 2(a−m/n)。给未知结局中系数为负的人填 1、其余填 0 得下界，反向填得上界，求和后除以到期总人数。

**按反例改进下一轮**　以下是 `flags` 的排查顺序。没有标志也不能自动宣布有效。

1. `interim_only` 或 `no_verified_outcomes` 时保留盲态，只检查流程。出现 `no_observed_gain` 时记录未观察到改善。
2. `gain_requires_fallback` 表示共同作答时优势消失，优先审查方向映射与弃权条件。`shuffle_matches_or_beats_observed` 时先加强时间和背景对照。`limited_exchangeability` 提醒只有部分样本提供可变配对，需要报告可变层覆盖。即使同一小时，分钟差异与未记录的背景仍可能混杂。
3. `missing_can_erase_gain` 或 `missing_can_erase_excess` 时先复查失访过程。合成反例中，1,000 个单位仅隐去 25 个双方同向的结局，主降幅界保持 [0.19, 0.19]，而错配超额界为 [0, 0.0475]。小尾概率仍容许零超额。修订后的规则只在下一批独立样本检验。
