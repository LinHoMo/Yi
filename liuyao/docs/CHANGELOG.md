## 2026-12-27 第九百九十四批（摘要措辞、规则覆盖与隔离发行）

- 文档、案例隔离与书证自检使用系统临时树，真实规则与引文仍从本科读取。旧自检遗留文件继续排除在规则版本之外。
- 安装代切换时重读状态，回滚与清理共用安装锁。负载下全测外层 60 秒先于单项 120 秒退出，按八字全测设 300 秒，专项结构对账与单测同为 120 秒，缺汇总附原错误。Python 3.12 定向复核 34 例对账、26 件测试及假测试退码均通过。
- 缺 zhconv 时拒绝校勘重算与写回，避免按不同字形重写底本对勘数。版本登记逐叶核对新增 0、变空 0、改值 1 格，仅更正 normalizer 说明，撤销本科未使用的八字补字表，补明保留乾字。校勘数据沿用原值。ZIP 直接存储以消除压缩库差异。
- DSH 检索使用宿主兼容的对象参数，空检索给出补参提示。以本机插件链接加载真实工具注册服务，核对按规则检索和同盘导出。
- Windows 旧工作树与干净检出对拍，技能中 30 件仅换行不同。交付文本、实现凭证与规则版本统一按 LF 计算，底本另按原字节核对。旧 CRLF 规则哈希与新值不可比。打包排除自检负例，闭包按学科核对通配项。
- 共享规约门的注入负例改用系统临时树，文档门同步撤销旧探针豁免。三级评测回归独立运行时启用 UTF-8 并实际执行两组断言。
- 滑窗自检只取带批号的标题，确保删除末批的负例命中。新增三级评测测试按独立文件和分科 pytest 两种路径校验。
- 六爻三级复测 441 例，绝对化命中 44 次降至 0 次。32 例摘要共 39 处改用条件化表达，另 5 处为同一题面逐字转述。L2 题面判据已变，新旧总数不可比。机械词条在原字段保留，旧摘要按同样条件重放。对拍叙述模板新增 2 格，变空 0、改值 0。288 盘金标准见上批。
- 规则注册表新增 6 格，变空 0、改值 0。月破、进退及月破取时补双向绑定和范围。执行表与登记表同号合并，完整执行条件单独复核。契约表改值 1 格为版本说明，键面相同。规则哈希排除封卷与评测门槛，新旧哈希不可比。第二口径按主干核对已审条目、实现、同盘断言和分集凭据。
- 技能包独立读取构建版本，冷启动与并发导出使用隔离记录。插件归档逐件核对入口、技能、元数据与附件。关闭八字时技能和系统提示只指示使用六爻。插件使用说明复核结果见阅读区的交付记录，学科材料与原典仍另行审查。

## 2026-12-27 第九百九十三批（回款直答、分层书证与《易冒》专题对照）

- 回款按原问题和期限先答，实际付款与入账分开核对。术语、分歧细目和候选规则移入详细推演。Markdown 与 HTML 先列判断、约期和可采取的行动，再列盘面、推演与依据。旧记录缺证如实标出，报告书证按实际生效的规则编号与现行审定索引逐项比对，过期记录不补配。
- 四段契约 §四的分析层增加 rule_trace 与可选 profile_comparison。命令行 --compare-profile 在同一原盘分别执行两条推演链，记录取用、旺衰、动变、判向及候选日期差异。评测 --profile 贯穿串行、并发、缓存与外部结果文件校验。
- 《易冒》专题研究口径使用独立取用、日月、动变和刻期分支，复用装卦、历法、现代问法归类和五行基元。伏藏按本宫法限一至五世，多现冻结、其他伏法及题类缺据时停止主判。日冲动爻按底本 416 行辨月建，独立复核发现 400 行另有动空免散，418、692 行补绝冲、月破限制。原 B009-A05 保留争议，更正卡 B009-A12 由另一隔离会话独立取证通过，归并分档、日期排序及现代题意映射仍属工程研究。该口径尚未具备正式发行所需的覆盖与审定。
- 对 HEAD 逐叶对拍（新增／变空／改值）。规则登记 110／0／0，增加财项取用、易冒专题及更正卡绑定。学校表 10／0／9，易冒名称、状态、范围首项、描述、分歧取向、书名、位置、锚点共 8 处改为实际研究实现和原书依据，火珠林 1 处缩至行人归期取三合日的语境。新专题表 29／0／0。契约允许键按集合对拍 2／0／2，变更为批号、变动说明。叙述模板 9／0／1，月份提示去掉短答术语。案例与计分基准沿用原值。
- 默认路径 288 盘机械 065a201e590c86d1，措辞 230aa6282daa83ec → 2df9c1bf20e44994。2024-02-03、2026-09-22 两时刻中孚求财分别直接说明阻力、先讲分歧，小过升迁两盘均先讲分歧，蒙行人两盘均先列可核对日期。六例均把建议前移、技术条件后置、移除未审引文，措辞新旧不可比。
- 古籍案例 strict 对齐分按 tune 20 例、内部 holdout 12 例、曾参与调参的开发集 wikisource_holdout 50 例分列。默认 98.1、93.6、80.1，专题 26.2、33.6、18.3，专题停止主判分别 19、11、42 例，按全体计分，包含装卦共通维度。该结果只用于回归和识别覆盖缺口。
- 本批试点按实际主张重建清单，五类阅读漏检改为负例。B001 的六神表逐列复核，初爻在第 718 行，原卡误用第 713 行。按表异体字归一后机械起例吻合，表值未改。A18 至 A20 另立更正卡，保留原争议。B006-A08 复核的题头留存在 chapter_heading，正文凭证仅取段落。其他试点的限制逐条见 reviews.json。
- 工程基线统一安装代、原盘导出和宿主检索，插件只同步清单中的生成件。离线与插件从同一轮技能构建组包，正式资格检查另行执行。


## 2026-12-27 第九百九十二批（天气题标签与开发集对账）

- 对照 HEAD 旧表逐格复算，吉凶新增 0 格、变空 6 格、改值 0 格。WS025、WS028 和 WSD009、WSD010、WSD011、WSD012 各问天气，晴雨雪只能作天气结果，六处均撤销“吉”。保留其他维度，覆盖数由 58/81 降为 52/81。
- 同一引擎输出交叉评分，WS025 由 39.4 变为 83.9，WS028 由 63.6 变为 0，WSD009 由 63.6 变为 0，另三条其余维度均分持平。参与过调参的 wikisource_holdout（n=50）由 80.4 变为 80.1，wikisource_direction（n=31）由 80.6 变为 78.6，评分适用维度变化，新旧读数不可比。README 的 79.9 属动态排序前口径。
- 账台逐栏核对现值，兼容调候粗体分维。三级评测只以明确登记的保留集标注未参与调参。安装代与插件隔离缓存及用户文件，旧记录按原编号导出。

## 2026-12-27 第九百九十一批（《文王金钱课》H 模式解锁与第六本阅读试点）

- **`library/reading/prepare.py` 新增 H 模式**：`HEXAGRAM_RE` 识别「卦名＋四字吉凶象」的课辞条目（例「乾为天（困龙得水）」「天山 遁 （浓云蔽日）」），用四字吉凶象收尾把「混天甲子（地支从下往上装）」等前编说明排除。H 模式仅在正文区**既无 A–F 章标题、也无 G 序号小节**时启用，B001–B005 定界不变；正文起点改取第一个 G/H 标题（《文王金钱课》为 L49），前编序言/装卦法不入 manifest 章枚举。
- **实测**：原 0 章 / 0 段的《文王金钱课》（sha256 `81a817b94477d3935b4196089e5b347334568ae22715576de56e3d4552307613`）解锁为 **26 章 / 156 段**，`structure_confidence=high`；底本只含 26 个卦课条目（非完整六十四卦），已如实标注。`prepare.py --selftest` 扩为 10 条正负例（含卦名标题收、前编说明不收）。
- **第六本阅读试点 B006**：`library/reading/pilot/B006` 精读乾为天至火天大有八课（J00-C001~C008），**8 条原文主张、17 条逐字引文**，其余 18 课 `not_read`。六本试点合计 **551 章、86 条主张**，`verify.py` 与 `check_reading_pipeline.py` 全绿。
- 未改推演判据、案例、expected、计分口径与金标准指纹；本批只扩阅读定界与真实精读试点。

## 2026-12-27 第九百九十批（案例时刻还原交节口径统一）

- **修复 `kernel/yishu_core/common/ganzhi_calendar.py::find_solar_date` 的交节日还原**：旧实现固定取 12:00，在 boundary="instant" 口径下交节正午仍属旧月——ZS003（2022-11-07 甲子日，立冬 18:45）被还原为戌月、引擎派生 `use_god_wangshuai=休` 与书载「死」不符，ZS011（2024-02-04 戊戌日，立春 16:26）同理；改为 instant 口径下仅在**交节当天**依次试 12/18/20/8/6/0 时并取新月令时点，非交节日一律 12:00（避免把命中提前到时辰 0 的假最优候选）。经 `kernel/sync_kernel.py --write` 分发两科。
- **`liuyao/eval/case_runner.py::resolve_case_time` 同步**：干支还原改走 `boundary="instant"`，无显式时辰时保留交节安全时点（如 20:00）并记 note，不再压回 12:00。全库扫描：42 例中只有 16 例受影响且全部是交节日（ZS003/ZS011/ZS027/ZS028/BZ0492/WS024/WS046/WS048/WSD011/ZDP046/ZDP069/ZDP147/ZDP025/ZDP096/ZDP180/ZDP038），其余 26 例两口径同日期。
- **实测读数（第九百九十批，新旧不可比）**：tune strict **97.4→98.1%**（`use_god_wangshuai`/`muku` 由 14/16、15/16 → 16/16 双 100%，ZS003/ZS011 全中）；holdout 93.6% 持平；wikisource_holdout **80.1→80.4%**、top-1 29.5→31.8%、平均位次 2.19→2.15（top-3 61.4→63.6%）；zengshan_dz 88.9、bushi_zhengzong 85.8、yiin 85.8、yilin_buyi 91.2、bushi_quanshu 96.0 均持平（受影响案例不在其分片或属逐例归档口径）；prose_holdout **70.3→70.6%**、direction 70.5% 持平；suigui 44.5、yingqi_holdout 90.5 持平。
- **账台按实值回挂**：`liuyao.tune`、`liuyao.wikisource`、`liuyao.wiki top1/top3`、`liuyao.prose` 四项期望重挂并具名归因；回挂后 `readout_ledger.py --quick` **bad=0**（41/47 已跑）。
- **指纹零漂移**：288 例金标准机械 `065a201e590c86d1`／措辞 `230aa6282daa83ec` 双指纹 verify 全绿；两科 pytest 全绿；两科 `check.py --fast` rc=0。ZS003/ZS011 等 6 例在 `check.py` 的「歧义登记」按既有 `CALIBER_PENDING` 口径只提示不判红——本批还原的是**引擎月令派生与书载档一致**，不把 instant 口径强加给书侧两说。
- 未改案例、expected、计分口径；上述读数仍是古籍案例对齐分，不代表现实预测命中率。

## 2026-12-27 第九百八十九批（《断易天机》类目章段数修复与第五本阅读试点）

- **修复 `library/reading/prepare.py` 类目章段数累计缺陷**：`is_cat` 分支（类目行在「黄金策直解」等大章内升格为切章标记）开新章时漏清 `para_idx`，导致 `cat_mode` 底本每章 `paragraph_count` 逐章累加。实测《断易天机》旧读数 7、32、39、45…末章 1383/1383 为假性「吞掉全文」，实际末章仅 4 段；补 `para_idx = 0` 后为 **104 章 / 1383 段**，逐章段数与 `parents.jsonl` 实际归属一致，`structure_confidence` 由假 low 恢复 high。
- **修复 G 模式被 D 过滤误杀（独立审计发现）**：`prepare.py` 的「后随散文」验证原条件 `chap[2] >= 3` 把 G 模式（序号＋顿号，索引 8）也套进去，下一行是「1、父母：」「（一）」等短行的 16 个真小节标题被丢弃（B004 旧读数 86 章 / 6987 段、12 主张 / 17 引文）。改为只用于 D/E/F（索引 3–7）后，B004 恢复 **102 章 / 6971 段**，真实精读扩到用神机要八章（新增「七、六亲取用」），**13 条原文主张、22 条逐字引文**；B001–B003 定界清单逐字段不变。
- **`library/reading/verify.py` 门禁加固**：`load_prepared` 核对每章 `paragraph_count` 与 parents 实际归属、各章之和等于总段数、parents 不得含 manifest 未列章节；新增 `check_citation_coverage` 复算覆盖计数与 uncited 清单；`check_schema_skeleton` 拒绝 schema 未知键。selftest 增负例⑪（累加计数）、⑫（覆盖计数陈旧）、⑬（schema 未知键），共 **十三类**负例全红。同步清理 B001 陈旧覆盖计数（129 章 / cited 3 / uncited 126）、B002 schema 外字段（scope_note／book_line／note 归并至 notes 或删除冗余），B005 uncited 只列有正文章（94 项）。
- **新增 B005《断易天机》占天时晴雨试点**：`library/reading/pilot/B005` 真实精读 J00-C094~J00-C098 五章（孙膑探玄歌／天玄赋／卜筮元龟／洞林秘诀／海底眼云），**13 条原文主张、15 条逐字引文**；J00-C093 六爻位置表作 `read_background`，5 个类目空章标 `empty`，其余 93 章 `not_read`。五本试点合计 **525 章、78 条主张**，`verify.py` 与 `check_reading_pipeline.py`（含 `--fast` 语义修复）全绿。
- 未改推演判据、案例、expected、计分口径与金标准指纹；本批只修阅读定界/校验与新增真实精读试点。

## 2026-12-26 第九百八十八批（评测缓存键纳入 YI_* 行为开关与第四本阅读试点）

- `liuyao/eval/evaluate.py` 的 `_engine_git_key` 在 git 状态、ids、verbose 之后，把环境里所有以 `YI_` 开头的开关按名称排序、以 `\0名字=值` 拼入 sha256 缓存键；切换 `YI_YINGQI_DYN=0` 等行为开关后不再命中旧引擎输出缓存，避免把旧阶序读数当默认读数。
- 新增 `liuyao/tests/eval_cache_env_test.py`（10 项）：开关改变键、七个已登记行为开关逐一进入哈希、无关环境变量不改键、恢复开关恢复原键；pytest 10 passed。
- 实测（同一工作树、同一命令）：默认动态阶序 tune strict 97.4%（n=20；应期 top-1 70.6%、平均位次 1.47，15 例可定位），`YI_YINGQI_DYN=0` 时 97.2%／64.7%／1.53；wikisource_holdout 默认 80.1%／top-1 29.5%／平均位次 2.19，关闭后 79.9%／27.3%／2.28。两态各自复现，缓存不再串读数。
- **第四本阅读试点《卜筮全书》**：`library/reading/prepare.py` 新增序号＋顿号小节锚（`NUM_SECTION_RE`），**仅在正文区完全没有既有 A–F 章标题时**启用 fallback，B001–B003 重跑切分不变。原 0 章的《卜筮全书》现切出 86 章 / 6987 段（正文起 L694，confidence=high）；标题与冒号说明排除句读，`--selftest` 7 条正负例全过（「一、动爻可以生克动爻；」等正文序号句不误切）。新增 `library/reading/pilot/B004`：真实精读用神机要七章（J02-C003–C009），12 条原文主张、17 条逐字引文，其余 79 章逐章 not_read；四本试点合计 405 章、64 条主张，`verify.py` 与 `check_reading_pipeline.py`（含新 selftest 判据）全绿。
- 未改推演判据、案例、expected、计分口径与金标准指纹；上述分数仍是古籍案例对齐分，不代表现实预测命中率。

## 2026-12-26 第九百八十七批（应期动态排序与第三本阅读试点）

- **应期排序从静态阶序改为动态层**：`liuyao/scripts/timing.py` 新增 `_dynamic_yingqi_order()`，按题类、动静、旺衰、独发与书证机制重排既有候选名次，不新增候选、不改写候选池、不按案例 ID 分支。五条规则各带底本行号书证与准入门：R1 用神发动临日辰提首（《增删卜易》L958、《易冒》L437）；R2 疾病类独发官鬼值日提首（《易冒》L1051、L435）；R3 近病用神旬空次日出旬提首（《增删卜易》L1573、《卜筮正宗》L1066）；R4 全卦安静、用神旺相被日月合住时冲用神之日提首（《易冒》L1459、《增删卜易》L957/L962）；R5 行人归期、用神静而失气时冲用神之日提首（《易冒》L437/L1459、《增删卜易》L964）。总闸 `YI_YINGQI_DYN=0` 完整还原旧序，单规则另有 `YI_DYN_*` 开关。
- **实测读数（第九百八十七批，排序层开启后，新旧不可比）**：tune 97.4%（n=20）、holdout 93.6%（n=12）、wikisource_holdout 80.1%（n=50，top-1 29.5%、基准应支平均第 2.19 位）、zengshan_dz_holdout 88.9%（n=29，top-1 48.3%）、bushi_zhengzong_holdout 85.8%（n=38，top-1 31.6%）。排序层开启前为 97.2 / 93.6 / 79.9 / 88.3 / 85.6，top-1 27.3 / 44.8 / 28.9；候选名次均无新增或删除，逐例归因见 CAPABILITY.md T2。
- **金标准有意重录**：应期排序属语义变化，机械指纹 `982a57985096218b → 065a201e590c86d1`、措辞指纹 `f0a61f21f630f542 → 230aa6282daa83ec`，已用 `dev_tools/golden.py capture` 记录归因，`verify` 全绿；`profile_selection_test.py` 的硬编码常量同步更新。总分、verdict、用神、旺衰未因排序层改变，仅候选名次变化。
- **第三本阅读试点**：新增 `library/reading/pilot/B003`（《易林补遗》），143 章 / 1790 段，主题「疾病占断」，真实精读 8 章、24 条原文主张；三本试点合计 52 条主张、319 章处置，阅读校验与阅读门实跑全绿。未改 B001/B002、底本、prepare/verify 判据。
- **门禁超时不放宽判据**：`check_doc_refs.py --selftest` standalone 约 33s，并发编排争用下曾超 60s 判假红；两科 `STEP_TIMEOUTS` 按 817 批同款口径把该步放宽到 120s，不改动任何活引用判据。
- 未改案例、expected 与计分口径；上述读数仍是古籍案例对齐分，不代表现实预测命中率。

## 2026-12-26 第九百八十六批（扩读试点与单点应期候选池注记修复）

- **古籍真实精读扩面**：`library/reading/pilot/B001`（《增删卜易》）由只读六神章扩到用神分类定例第八、元神忌神仇神章第九，新增 7 条主张；`B002`（《卜筮正宗》）由前四论扩到飞神正论第五、伏神正传第六，新增 3 条主张。引用全部取定界产物 `parents.jsonl` 的逐字段，处置账逐章登记，阅读校验与阅读门实跑全绿（两试点 28 条主张、176 章处置完整）。
- **单点应期候选池注记修复**：《易林補遺》BYQ016 的 `note` 原为结果句（“十月甲辰日卜得家人之益，果应己酉日到”），不含占问语义，重放时引擎取父母@亥；按同行书证回注为“问行人·妇占夫到，果应己酉日到”后，现场重放取官鬼@酉（伏神），书载应期支酉排候选首位。**开卷历史记录未改**：判卷只追加不改写，`open_result`、`result_sha` 与各案 `enroll_status` 原样保留，复验器全绿；该案属于候选池注记缺陷，不是引擎演进，也不构成读数增量。
- **构建器防回归**：`build_bushi_yingqi_candidates.py --write` 重建基座时保留既有 `open_result` 与已开卷状态，避免重写把已开卷池静默打回未开卷并丢失判卷指纹；复验器与开卷器 `--verify` 实跑全绿。
- 未改案例、expected、计分口径与引擎判读；上述读数仍是古籍案例对齐分，不代表现实预测命中率。

## 2026-12-20 第九百八十五批（生活场景问法补题类）

- 生活场景常见问法补题类：出国留学→考试学业，保险／理赔／养老金／存钱→财务往来，退休→工作变动，摇到号→摇号，快递／物流／配送→文书进度，投诉／申诉→诉讼，拖欠工资／欠薪→薪酬。
- 新增回归测试覆盖上述 8 个问法。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；外部集读数不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-12-20 第九百八十四批（价势题：涨跌不按事件成败读）

- 求财题的涨跌问法（“股票会涨吗／会跌吗”“这只股票能涨吗”“股票走势如何”）此前不触发价势轴，判定器仍按“成·中／平吉”的事件成败措辞回答。价势关键字补“涨／跌／走势”后，判定块标“不适用·价势”。
- 简答对价势题加边界：卦象不给出确定涨跌方向或价位，原判词「平吉」不是涨跌方向；“金价会涨吗”等仍走取用待确认（只凭“价”字取用容易误读）。
- 新增回归测试覆盖涨、跌、走势三组价势问法。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；外部集读数不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-12-20 第九百八十三批（购房、胎产、还债、驾照与项目上线的问法补齐）

- “买到房”归房屋（父母），“怀上／生孩子／要孩子”归胎产（子孙），“出院”归身体病情，“还清债／还债”归款项收回（妻财），“驾照／科目一至三／路考／论文”归考试学业（父母），“毕业证”归文书进度（父母）。
- 项目进展两行问法补 `use_key=项目`：验收、按时交付、按时上线不再退到世爻，而是按项目题取妻财并给出项目交付建议。
- 新增回归测试覆盖上述 10 个问法。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；外部集读数不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-12-20 第九百八十二批（常见申请与竞聘问法的题类归一）

- 常见现代问法不再退到世爻：落户／政审归文书进度（父母），摇号／中签／车牌／拍牌新增“摇号”主题（父母，建议按受理回执核对），保研／推免／奖学金／考上重点归考试学业，竞聘／试用期／转正归求职录用，被优化／末位淘汰归工作变动，融资／募资／拨款归财务往来，客户续约归合作，脱单／找对象归婚姻感情。
- 合作题补 `use_key=合伙`，续约类问法不再只取世爻而无法给出建议。
- 婚恋题退到世爻时（如“今年能脱单吗”）一律按“关系未明”处理：判定块标“不适用·取用未定”，简答请用户补明关系，不按世爻硬断成败。
- 新增回归测试覆盖 11 个新问法与 4 个关系未明反例。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；zengshan_dz 88.3%、bushi_zhengzong 85.6% 不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-12-20 第九百八十一批（农历节日与清明的期限换算）

- 六爻随包新增 `data/lunar/`（MIT 年表副本＋ATTRIBUTION＋许可证）与 `scripts/lunar_calendar.py`，与八字同一张 cnlunar 0.2.5 年表；只用于节日期限换算，不参与排盘。
- 应期窗口现在把春节／除夕／元宵／端午／七夕／中元／中秋／重阳／腊八按农历年表换算成公历日期；清明按内核节气表换算。“明年春节前”“2028年端午前”等带年份写法按所给年份换算，不再整段放弃。
- 换算失败（节日已过、超出 1901–2099 年表或缺所问年份）时仍只报“期限待换算”，不猜日期；简答措辞相应改为“未能换算（已经过去或超出年表范围）”。
- 新增回归测试覆盖七个节日窗口、带年份写法与失败分支。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；外部集读数不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-12-20 第九百八十批（今年年底、明年年底与本月末的完整期限）

- “今年年底前”“明年年底前”不再被拆成“今年/明年”与“年底”两个时段导致整段不识别；前者按起卦日至今年 12 月 31 日，后者按明年 1 月 1 日至 12 月 31 日。
- “本月末前／这个月末前／下个月末前”现在作为完整期限词识别，原词、起止日期与候选过滤一致，不再只截成“本月”。
- 新增回归测试覆盖上述组合期限。288 盘金标准指纹未漂移；tune 20 例 strict 97.2%、未参与调参的 holdout 12 例 93.6% 持平；外部集读数不变。未改案例与计分口径，不代表现实预测命中率。

## 2026-11-25 · 共享账台登记回挂（八字金标指纹＋api 键面；非六爻行为变更）

- **账台**：`readout_ledger.py` 三项期望值随八字规则链修复批重捕结果回挂——八字金标
  `9527ee48d6581176`／`814390d12a70534c` → `7f00f74111c91424`／`36c6207f753d6128`；
  `CAPABILITY.md` 八字指纹文本回流；八字 api 合同键探针面 49/49 → 64/57（B3 dayun 四键
  入扫描面；7 条 miss 为条件可见的 `time_base` 内层键与 **lunar_date_base_mismatch** 告警码，
  非代码缺键、非契约漏登记）。六爻双指纹 `bd64dffe1092bfff`／`1da56f36c9dff8f5` 本批未动。
- 回挂后账台 bad=0（47/47）；未改六爻 expected／评分／门判据，未刷新封存证据，未 commit。

## 2026-11-25 · 共享编码门扫描面扩至仓根交付入口（C-4 关闭）

- **C-4（编码门长期漏扫仓根入口）**：`check_cli_encoding.py` 原按科根扫四目录，仓根
  `runtime_template/bin/yi.py` 永不进扫描面。`devkit/shared/` 真源新增
  `EXTRA_ROOTS=("runtime_template/bin",)`，按目录现扫（不钉文件名），记名 `../<rel>/<name>`；
  两科副本由 `sync_devkit.py --write` 重生成（手改仍判红）。
- **负例自证（真注入，非空跑）**：临时放一个 GBK 输出的中文 argparse 入口于该目录，
  门同时报「入口缺 UTF-8 守卫（静态红线）」与「CLI 编码退化…stdout 出现非 UTF-8 字节」并点名，
  rc=1；撤销后两科门 rc=0、`sync_devkit --check` 零差异（入口数由命令现数，不抄快照）。
- 本项不新增门、不放宽任何判据，仅补漏扫面。

## 2026-11-25 · 规则链小修批（六爻侧：旺衰双字段显式化／日破口径待裁／时区双轴入口）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-rules-2026-11-25/{report.md,impact_quant.md}`；未改
> expected／案例库／评分口径／split／书源底本，未调低任何门限。四集合对齐分实测
> tune 97.2(n=20)／holdout 93.6(n=12)／wikisource 79.9(n=50)／prose 70.2(n=69)，
> 与基线持平；读数仍为古籍案例对齐分，不代表现实预测命中率。

- **B2 旺衰档位与终分双字段显式化（方案 B，零行为变化）**：`step3_strength_analysis`
  原把「定档本体分」与「含暗动／三刑加成的终分」混作一个 `effective_score`，两者不同
  源自相矛盾。本批**不动档位与终分取值**，新增 `strength_score_before_mod`（定档所用
  本体分）、`strength_score_final`（含加成终分）、`strength_level_basis="before_modifier"`；
  docstring 注明「档位按本体分定档，与终分不同源，属引擎口径」。隔离 B2 单跑 441 例，
  `strength_level`／终分／verdict 逐例零差异，金标机械 `bd64dffe1092bfff`、措辞
  `1da56f36c9dff8f5` 零漂移。
- **B1 日破：只标记不扣分（方案②，口径待裁，零行为变化）**：审计发现 `compute_an_dong`
  对「休囚静爻受日冲」返回 `is_an_dong=False, an_dong_modifier=0.3`，旧实现该分支乘数未落地。
  本轮**不保留无逐字书证的 0.3 扣分**：乘数应用门仍为 `is_an_dong=True`（真暗动 0.7）；日破
  分支对外乘数回 1.0，0.3 仅作内部待裁标记，不进终分、不进格局标签；reason 中性化（删去
  「无力」字样）；`chain_assembly` 两处暗动标签门改判 `is_an_dong`，日破不挂「格局-暗动」。
  日破定义书证：《增删卜易》L692/L833、《断易天机》2836；**是否扣分、扣多少幅度均无逐字
  书证，现行不扣分，标「引擎口径待裁」**。方案①（日破同轨月破扣分）的实验数据留档于
  `scratch/audit-liuyao-rules-2026-11-25/`（14 例进分支，10 例终分/档位实变、4 例处地板未
  吸收，strict 对齐分逐例不变；当时机械指纹 `b6f3464673484b11`），**不进运行口径**。退回后
  金标机械回到 `bd64dffe1092bfff`、措辞 `1da56f36c9dff8f5`；reg_06／thinking case_06／
  profile_selection 三条夹具红色随之消失。
- **C1 时区双轴入口（六爻自持，不跨科读 bazi）**：新增 `scripts/time_tz.py`
  （IANA 名／固定标准时偏移双入口，离线 tzdata 挂 `sys.path`）；`data/runtime_tz/`
  复制 tzdata-2026.6（Apache-2.0；IANA 时区库 public domain，归属见 `ATTRIBUTION.md`）。
  `chart.py` 加 `--tz <IANA>`、`--utc-offset <分钟>`（标准时偏移、不含 DST）；双轴口径：
  instant 轴（物理瞬间折北京墙钟）定年柱／月柱／月建／交节判定，local 轴（出生地标准
  时、扣 DST）定日柱／时柱；两参数同给 rc=2、坏 IANA 名 rc=2、偏移越界 rc=2。产物回写
  `divination_time.time_basis`／`time_base{tz,utcoffset_min,dst_min,standard_offset_min,
  instant_utc,local_standard_datetime,instant_beijing_datetime}`／`notice`；analyze 透传、
  DST 回拨提升 `dst_normalized` 顶层告警，默认缺省只留 `assumed_tz_cn` 标记。
  `runtime_template/bin/yi.py` 的 `CHART_FLAGS["liuyao"]` 挂两旗标；`readout_ledger.py`
  补 liuyao tzdata 二进制豁免前缀。实测六时区（上海／东京／伦敦／纽约／悉尼／UTC）×
  立春前后 ±1 分钟／跨日 00:00 UTC／DST 窗口：同一物理瞬间年／月柱全同，日／时柱随
  当地标准时，DST 分钟数如实回拨。
- **C-4 编码门扫描面补仓根入口**：`devkit/shared/check_cli_encoding.py` 加 `EXTRA_ROOTS`
  按目录现扫仓根 `runtime_template/bin/`（不再只按科根钉名单），`yi.py` 纳入中文 CLI UTF-8
  守卫面；共享件经 `sync_devkit.py` 同步两科复制件，`--check` 同源绿；门号与判据未改。
- **口径与未做项**：六爻仍不做农历换算、不接真太阳时（`--longitude` 仅记录）；农历
  日期归属口径本批未接入，六爻无农历输入；封存候选池只读未刷新；未新增产品门／视图／
  profile／发布层；未动 `engine_calendar.py` 排柱算法。

## 2026-11-24 · 时间边界正确性批（六爻侧：交节瞬间分柱＋四态歧义；与八字批串行）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-time-2026-11-24/report.md`、规格
> `scratch/spec-time-boundary-2026-11-24.md` §E/§F/§G；未改 expected／案例库／评分口径／
> split／书源底本。**两套口径（day／instant）读数新旧不可比**，下表 instant 为现行口径实测值。

- **改了什么**：
  - **月建／年柱默认改 instant（交节瞬间分柱）**：年柱边界＝立春交节瞬间，月柱边界＝
    十二月「节」交节瞬间；占卦时刻的 hour/minute 真实参与判定，**去掉旧实现当日 12:00
    正午代理**。节气时刻走内核 `solar_term_instant`（1900–2100 表内 `precision=table`；
    表外回退 Meeus `approx_meeus` 并发 `solar_term_precision_approx`，边界归属按不确定处理）。
    新增 CLI／环境开关 `--boundary instant|day`（env `YI_GANZHI_BOUNDARY` 兜底，默认 instant）；
    选 `day`（交节日整日切换）无古籍明文、属排盘软件惯例，analyze 发 `boundary_day_no_source`。
  - **四态歧义显式标注**：锚点精度分 `minute`／`branch`／`date`／`unknown`；交节瞬间落在
    不确定窗内（minute ±60 秒；branch 时辰两小时窗；date／unknown 当日全天；approx 不论
    窗内一律）→ `calendar_policy.boundary_certainty=ambiguous`，`boundary_ambiguities` 逐条
    给 `kind`（year／month）／`term`／`instant`／`precision`／`window`／`reason`／
    `candidates`（before／after 两候选干支）；确定的柱（如日柱）不置空；不跑全套候选盘派生。
    analyze 挂 `JIEQI_MONTH_AMBIGUOUS` 告警，禁止在两候选间静默取一边。
  - **清理 `explicit_time` 死分支**：`build_hexagram_result` 原 `explicit_time` 直填四柱分支
    全仓无调用方、无文档、无测试，是绕过历法的隐性口径通道；本批删除（不接真值测试），
    签名改为 `(yao_values, question, method, year, month, day, hour, minute=0,
    boundary=None, certainty="minute")`，既有位置传参调用方向后兼容。
  - **日辰／旬空／六神／时支维持现状**：日辰 JDN 取模、夜子默认属当日；旬空随日柱；
    六神随日干；时柱五鼠遁随 hour。底本未立子初／子正与交节粒度条文——这一事实在
    `references/api_spec.md` 粒度登记条如实写出，不充作立法依据。
  - **契约／文档同步**：`layer_contract.json` 两侧加 `calendar_policy` 白名单（6 键）；
    `CONTRACT.md` §四 键数表与 §四-ter 科间口径差异条同步；`SKILL.md`／`cli_usage.md`／
    `api_spec.md` 写明口径、开关、告警码、歧义字段与粒度登记。
  - **day 口径时刻同源修复（复核回抓）**：`--boundary day` 路径原在归属比较之外另用
    Meeus 自算交节时刻，报出 `month_jie_instant` 与 instant 路径表内时刻不一致，且精度标
    规格外枚举 `meeus_day`。修复后 day／instant 两条路径都取 `qualified_term` 同一张表的
    真值瞬间（表内 `table`，表外 `approx_meeus`）；day 只把归属比较换成日期整日，不另算时刻。
    `solar_term_precision` 取值域收敛为 `table`／`approx_meeus`，`meeus_day` 枚举删除。
  - **minute 态月建候选秒精度修复（复核回抓 A-1）**：旧月建 prev 分支把内核交节串
    按 `%H:%M` 回解析，丢掉秒；交节秒数非零时回解析落到分钟边界，`instant±1s` 两侧
    算出同月柱（候选塌同侧，如 1988-02-04 22:43 误报 `癸丑/癸丑`，应得 `癸丑/甲寅`）。
    内核 `GanzhiMoment` 新增 `month_jie_dt`／`li_chun_dt` 两个秒精度原始 `datetime`
    字段对外可取；六爻侧删字符串回解析，归属比较与候选生成一律用该对象；`moment`
    与歧义条目的 `*_instant` 展示串取秒级对象（`YYYY-MM-DD HH:MM:SS`），判断用秒、
    展示不截断。修法在 `kernel/` 真源，经 `sync_kernel.py --write` 重生成两科产物。
  - **内核 bootstrap 修复**：共享 `calendar_check.py` 自检路径补 `core` 父目录（产物副本以
    `yishu_core` 包名导入）；B1 年界探针改贴表内瞬间（Meeus 与表内可有 ±15 分钟差，
    ±1 分钟探针须用引擎实际使用的瞬间）。修法在 `kernel/` 真源，经 `sync_kernel.py --write`
    重生成两科产物，未手改 `<科>/core/`。
- **判据／读数（instant 口径实测，n 与基线同）**：

  | split | day 旧口径（归档） | instant 现行 | 备注 |
  |---|---|---|---|
  | tune | 97.9 / top1 64.7 / rank 1.53（n=20） | **97.2** / 64.7 / 1.53 | 2 例交节日歧义案月建派生维度未决 |
  | holdout | 93.6 / 50.0 / 1.6（n=12） | **93.6** / 50.0 / 1.6 | 持平，未参与调参 |
  | wikisource_holdout | 80.3 / 29.5 / 2.24 | **79.9** / 27.3 / 2.28 | 3 例交节日歧义 |
  | wiki top1/top3 | 29.5 / 61.4 | **27.3** / 59.1 | 同片应期位次 |
  | prose_holdout | 70.4 | **70.2** | 计分例 2 例交节日歧义（另 3 例仅 shadow 片） |
  | prose_direction | 70.5 | **70.5** | 持平 |
  | zengshan_dz | 88.0 / 48.3 | 88.0 / 48.3 | 持平 |
  | bushi_zhengzong | 85.5 / 28.9 | 85.5 / 28.9 | 持平 |
  | yiin | 85.6 / 18.2 / 3.11（n=11） | 85.6 / 18.2 / 3.11 | 持平 |
  | bushi_quanshu | 96.0 / 96.0 | 96.0 / 96.0 | 持平 |
  | yilin | 91.2 / 99.6 | 91.2 / 99.6 | 持平 |

  基线表 `check.py BASELINE` 按 instant 实测重挂；旧 day 值入 `BASELINE_DAY_LEGACY` 归档不判分。
  金标准 288 条机械／措辞指纹零漂移（`golden.py verify` rc=0），未重 capture。
- **16 例交节日歧义登记**（锚点正午合成、书无占卦时辰；书载月支合 day、不合 instant，
  归 `ambiguous`，月建两候选未决；派生旺衰／墓库在 `build_extra_dimensions.py` 的
  `CALIBER_PENDING` 登记，不判同源、不用 instant 引擎输出回填 expected）：

  | ID | 相邻之节 | day 月支 | instant 月支 | 所在 split |
  |---|---|---|---|---|
  | ZS003 | 立冬 | 亥 | 戌 | tune |
  | ZS011 | 立春 | 寅 | 丑 | tune |
  | ZS027 | 立冬 | 亥 | 戌 | excluded（不计分） |
  | ZS028 | 立春 | 寅 | 丑 | excluded（不计分） |
  | BZ0492 | 小寒 | 丑 | 子 | bushi_zhengzong_holdout |
  | WS024 | 大雪 | 子 | 亥 | wikisource_holdout（自带公历锚点，−327.9 分唯一分歧者） |
  | WS046 | 立冬 | 亥 | 戌 | wikisource_holdout |
  | WS048 | 立冬 | 亥 | 戌 | wikisource_holdout |
  | WSD011 | 惊蛰 | 卯 | 寅 | wikisource_direction |
  | ZDP046 | 惊蛰 | 卯 | 寅 | prose_direction |
  | ZDP147 | 大雪 | 子 | 亥 | oc008_core_shadow（shadow-only，不计分） |
  | ZDP069 | 惊蛰 | 卯 | 寅 | oc008_core_shadow（shadow-only，不计分） |
  | ZDP025 | 白露 | 酉 | 申 | prose_direction |
  | ZDP096 | 立冬 | 亥 | 戌 | prose_holdout |
  | ZDP180 | 立冬 | 亥 | 戌 | prose_holdout |
  | ZDP038 | 寒露 | 戌 | 酉 | oc008_core_shadow（shadow-only，不计分） |

  split 归属以 `data/cases/case_splits.json` 台账为准：计分 prose 片为 holdout 2
  （ZDP096／ZDP180）、direction 2（ZDP046／ZDP025）；ZDP147／ZDP069／ZDP038 仅在
  shadow 片，不进对齐分分母。

- **登记不动项**：六爻仍不做农历↔公历换算、不做真太阳时校正；时区／历史 DST／真太阳时
  条款仅约束八字科。交节粒度、子初／子正日界在六爻底本中无立法条文，相关仓库登记口径属
  实现选择，不引为古籍依据。

## 2026-11-24 · 技术修复（审计 P1/P3/P4/P5/P6/P7/P11；流派项与底本瑕疵登记不动）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-2026-11-23/report.md`、`scratch/audit-time-2026-11-23/report.md`；
> 未改 expected／案例库／评分口径／split／书源底本。

- **改了什么**：
  - **P1 时间口径（时间审计·中）**：遗留入口 `python -m engine` 不再对经度做真太阳时
    换算；`--longitude` 仅记入日志、不参与推算。删除 `scripts/engine_calendar.py` 中不再
    需要的 `apply_true_solar_time`／`_hour_to_shichen` 弱实现（标准经线写死 120°、
    `int()` 截断、跨日只模 1440 不翻日辰、无入参校验）；两科共享干支历内核未动。口径与
    `SKILL.md`／`api_spec.md` 既有边界一致，`references/cli_usage.md` 把遗留入口标注为
    遗留/实验入口、不做真太阳时换算。
  - **P1 纳甲表（六爻审计·低）**：`references/najia_rules.md` 五张地支表（速查表＋四张
    明细表）13 格文档错位，由新同步器 `dev_tools/sync_najia_reference.py` 从内核
    `NAJIA_BRANCHES` 生成回填，并与《卜筮全书》L480-483、《卜筮正宗》L229-237 机读核对；
    新增回归测试 `tests/najia_reference_test.py` 守文档↔内核一致，禁手抄。
  - **P3 旺衰散文**：`najia_rules.md` 休／囚释义互换已纠——休＝生令者（母），
    囚＝克令者；下方四季表与 `util.element_strength_in_month` 未动。
  - **P11 六神异体字**：文档层「腾蛇」统一为内核写法「螣蛇」，首见处括注「书亦作腾蛇／
    縢蛇」；书源底本与案例库逐字引文未改。
  - **P4 引擎入参校验**：`build_hexagram_result` 增加爻值域最小校验（非 6 爻、0／负／
    非整数／bool／域外值 6/7/8/9 之外拒绝并报错）；**P6** number 模式在 chart 入口与
    `number_based_hexagram` 两层拒绝 0／负／非整数；**P7** 删除 `chart.py` 重复的
    `elif mode == "coin"` 死分支。回归测试 `tests/input_validation_test.py`。
  - **P5 口径补注（不改算法）**：`najia_rules.md` 六亲配置节补注——动爻变出之爻六亲仍按
    **本宫卦五行**配属，不按变卦宫另配；主流口径，书源逐条书证待补。
- **判据／读数**：
  - `golden.py verify` rc=0：288 例异常 0；机械 digest `bd64dffe1092bfff` **零漂移**，
    措辞 digest `1da56f36c9dff8f5` 未变；eval／golden／`chart.py` 主路径不经过被删的
    真太阳时实现。`check.py --fast` rc=0；`run_all_tests.py` rc=0（15 测试）。
  - 纳甲同步器 `--check` rc=0；书源核对通过。
- **登记不动项**：
  - **P2 底本瑕疵**：《卜筮全书》L480 坎外卦「申戊子」之「戊」应为「戌」，系底本 OCR／
    字形瑕疵；内核作 申戌子 为正解，**底本按字节核对未改**，仅在此登记。
  - **P8** 疾病／行人／婚姻用神门类映射、**P9** 土行寄旺两派，属流派／口径选择，未动；
    内核两派分存未混用。**P10** 变卦世／应标志位未输出属产物覆盖观察，按约定先报编排方，
    本批未自行加字段。

## 2026-11-23 · checkpoint（措辞门集成接线＋时间口径边界落档）

> 配合本地 checkpoint；本轮无编排批次号。本批只做 Phase D 措辞门的集成收口与时间口径边界
> 声明，不改 expected／案例／评分／既有门基线；八字侧条目见 `bazi/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **门挂载定档**：`dev_tools/check_certainty_language.py` 实跑 0.007s（check.py 内 0.018s，
    冷启动 0.28s），归**快档**；接进本科 `check.py` [54] 门表，随 `--fast`／默认完整跑同批
    执行，不进完整档专属区；`ci_fast.py`／`ci_full.py` 沿用调 `check.py` 既有接线，未在 CI
    直呼副本。
  - **账台对账**：`dev_tools/governance_map.py` 中该门由 ondemand 改登记为 blocking 并更新
    guard 文案；重生成 `GOVERNANCE-MAP.json` 后 blocking／软清单计数据实回挂，逐行归因见
    `dev_tools/readout_ledger.py` 注释与回执；未抬期望凑分。
  - **时间口径判定（不复用八字农历／真太阳时）**：六爻起卦只吃公历 `--datetime`／`--hour`，
    `--longitude` 仅记录；梅花易数用公历年月日时数起卦，不排四柱、不依赖节气月柱。在两科
    零耦合禁令下复用须把农历年表＋真太阳时＋时间口径块＋`time` 视图＋时间门整套复制进
    `liuyao/`，价值低（时辰争议已有 `--hour`／`--zi-hour-type` 显式覆盖），判定**不复用**。
    边界写入 `SKILL.md` 起卦时间行与边界条目、`references/api_spec.md` 边界节：六爻只按公历
    起卦时间，不做农历／真太阳时换算。
- **判据／可比性**：未改 expected／案例库／评分口径／split；新门 `--selftest` 负例自证全过；
  机械 digest 与上一批 Phase D 记录一致，未再改生成叙述。
- **已知遗留**：六爻本轮不挂 `--view time`；门计数与账台读数以 `readout_ledger.py` 实跑为准。

## 2026-11-23 · Phase D（L2「必」绝对化措辞治理＋生成叙述绝对化措辞门）

> 配合本地 checkpoint；本轮无编排批次号。八字条目见 `bazi/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **盘点**：从 L2 措辞卫生缓存（`data/cache/tiered_eval/liuyao.json`，141 例、488 个「必」token）
    逐条回溯到运行时全文与源文件／行／字段，清单落 `liuyao/scratch/l2-certainty-inventory.json`
    ／`.csv`（盘点器 `scratch/inventory_certainty.py`、分类器 `scratch/classify_certainty.py`，
    均可重跑复核）。
  - **A/B/C 分类**：A 书源逐字引文／案例题面 5 条；B 在册固定断语词条（机械层
    adv_summary／conclusion 收录、带书名或条目依据）147 条；C 生成叙述／建议／断语 336 条。
  - **仅改 C 类生成叙述**（不改判读强度语义之外的结论方向），保留表述替换共 4 个源叶子：
    ① `narrative_templates.json#strength_phrases.极弱`「妄动必凶」→「此时妄动偏向不利」
    （引号内古法引文逐字保留）；② `verdict_texts.json#step5_classical_notes.chong_bian_he.text`
    「离而必合，不看用神亦以吉断」→「有复合之象；此格偏向吉，仍须参看用神」；
    ③ `verdict_texts.json#effect_phrases.month_he_use_success`「事必成就」→「事多可成」
    （样本外附加，不在 488 缓存内）；④ `rules/registry.json` 规则14 `detail_tmpl` 同②口径
    改写。B 类词条实证改写会漂移机械指纹，按铁律回退原文保留。
  - **新门** `dev_tools/check_certainty_language.py`：只扫 5 个生成叙述面 JSON；引文字段按
    字段名白名单整串跳过（不靠文本相似度猜）；B 在册词条走 RETAINED 显式登记表；成语与
    否定／告诫 hedge 豁免。`--selftest` 六类负例：真绝对化叙述判红并点名、逐字引文放行、
    引文字段内「必」放行、「通常／偏向」放行、在册 B 词条放行、否定 hedge 放行。
- **判据／读数**（2026-11-23 本机实跑）：
  - `python liuyao/dev_tools/check.py --fast` rc=0；`golden.py verify` rc=0（288 例异常 0）；
    新门 `--selftest` rc=0、实跑 rc=0，单次运行约 0.007s（快档量级；是否挂 check.py／ci.yml
    留待后续集成统一定档，本批保持 ondemand、未接线）。
  - 指纹对照：**机械 digest `bd64dffe1092bfff` 零漂移**；**措辞 narrate digest
    `733e2f64b48995ff → 1da56f36c9dff8f5`**，仅 2 条 narrate 样本文案变长，rating／verdict／
    采分点判定未变；已 capture 归因入 `data/golden/digest.json#narrate_drift_log`。
- **判据／可比性**：**仅改生成叙述，引文零改动**——书源目录 81 文件 SHA256 前后逐字节一致
  （`scratch/evidence_snapshot.py after`），改写五文件 496 个引文叶子逐字一致
  （`scratch/evidence_quotes.py`）。**新旧措辞不可比**；机械层零漂移，评分与 verdict 未受影响。
  未改 expected／案例库／评分口径／split；未读案例库作解读佐证。
- **已知遗留**：新门未接进 `check.py`／`ci.yml`／devkit 门禁链；B 类保留词条的所本依据登记在
  门内 RETAINED 表；账台 `governance` 八字计数一项由并发八字代理在其科内处理，不在本批边界。
