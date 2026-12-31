## 2026-12-31 · 第八百七十四批（正官格透干次序、建禄与假从证据边界）

- 正官格按《子平真诠评注》第 142、251、259、261 行分辨单财单伤的先后、官伤间是否有财或正印。食伤混透不单凭财伤次序断破。相对 20e9f589 枚举 100,000 组，新增和变空均为 0。伤先财后 120、财隔官伤 40 改判救应成格，财先伤后 80、官伤无财居间 80、正印未隔 40 改判破格。另 140 组只补依据，含食伤并透 120、正印居间 20。
- 《千里命稿》第 1319、1382、1798 行先辨建禄。1985 年每天 04:30 男命共 365 盘，31 盘改建禄，原未定 15、偏财 3、食神 7、偏印 6，撤去一处误取财。该书第 1540、2476–2482 行分辨月支涉刑，保留刑轻和隔位更轻的限定。20,736 组月支涉刑标记新增 2,988，变空、改值均为 0。固定其他条件，1,780 组由有成格条件转未定，1,208 组仍未定。刑不单独断破。
- 《滴天髓阐微》第 5123–5124 行假从释义 B007-A14 经独立回查入索引。命局未逐项证明假从条件时，分析和旧档回放均不挂此卡。问题识别区分直接问强弱、否定和财星等局部旺衰，20 问新增 4 项，变空和改值均为 0。单问十神强弱时简答列明透藏、月支层位和未独立定旺衰的原因。同问事业与官杀只列一次。
- 两科从同一内核生成索引校验。检索书证编号或规则编号时，另列复核上下文和反例位置。整条规则审定须覆盖绑定主张的直接引文及对应底本。原八字索引 32 条保留，新增 1 条。独立复核释义与整条规则审核分开计数。
- 默认古籍案例对齐分按一位小数分别为调参集 61 例 100.0、内部保留集 298 例 100.0（297 例满分）。两集持平不能验证上述边界。分集、计分方法、书载期望均未改动。

## 2026-12-31 · 第八百七十三批（离线执行提速与发布前节气表校验）

- 发行目标明确为 Codex 与 DSH。Codex 本地市场包与 DSH 复用同一批技能、引擎和工具定义，Magpie 使用同一标准输入输出入口。两端按原目录读取历史记录。归档检查从实际 npm 包组装 Codex 包并在独立目录验证。
- 离线入口默认在同一进程内依次运行各段，盘面和分析仍经 JSON 传递。保留 `--inproc`，需要逐段隔离时显式加 `--subprocess`，失败即停。串行换科时恢复调用方导入环境，原记录导出沿用原盘，已有对应格式时跳过源码遍历。
- 时区对象按当次时区库加载，避免同一解释器切换安装代后仍沿用上一代的同名时区。保留调用方的全局缓存。
- 两科告警与版本血缘校验由 `devkit/shared/check_warnings_lineage.py` 统一维护，按科选择原有夹具，保留各自独立副本。节气表同步自测改走实际比对，发布前拦截缺件、改件和多件，覆盖子目录。发布清单记录 `solar_terms_sync_check`，旧提交适用范围见 `devkit/RELEASE.md`。

## 2026-12-31 · 第八百七十二批（公历问期与交节交运分段）

- 公历日、分钟及月份区间按真实交节与本口径的交运点切成左闭右开段。定月沿用内核十二节，交运沿用《命理探原》315、317 行及千里口径自身折算。逐段列两干对日主的十神，缺性别、未交首运、已超运表分别显示。以出生日期或履历为背景时不挪作问期，无效公历日和倒序月份报错。
- 1990-05-20 12:00 男问 2026 年 1 月流月，简答和同盘对照均使用上一立春年。问 2026-02-04，按 04:01:51 分年分月。问 2025-12-24，默认口径按 08:36 分运。分段仅描述历法与结构，不能确定现实事件日期。原年度结构保留，旧记录不重算。
- 1990-02-04 05:30 男在 10:14 立春前，显式 day 已取庚午年，年号原仍取 1989。现出生年标按原盘交界对齐至 1990，默认和千里专题问 2027 年均从戊申改为丁未，年序 38 改 37。instant 仍从 1989 己巳起，2027 仍丁未，年序 38。两种边界各核默认连续十二年。改变的是原盘年柱的起算年号，所问公历时段、交节和交运仍按实际时刻分段。day 为软件口径，未增书证。
- 年月目标提取与 HEAD 对照 25 问，新增 5 格、变空 0、改 1。改值为同年 5 月 20 日出生问 12 月大运，原先误取生日致月份为空，现取 12 月。2024–2028 年两性别两口径 240 个月共 484 段，4 个交运点，968 次端点复核无误。另核同年出生月、履历、中文零分与刻、子时及带秒输入。四点零二分不再截成 04:00，明确到秒或只说时辰的问期提示改用分钟。
- 日常 --auto-review 在同一原盘上分别跑默认和千里专题，仅保留与原问有关且两边都存有执行依据的偏旺与偏弱相反、所问运段或交运点差异。显式选口径和完整对照优先，专题未定不作反证。1982-03-03 12:00 男默认偏弱，千里按当令与帮扶字数取偏旺，1990-05-20 12:00 男问 2025-12-22 默认甲申，千里乙酉。1990-02-09 04:30 男千里未定，不自动提示分歧。强弱分档、计分和案例基准未改。简答模板新增 6 格、变空 0、改值 0，契约批号和范围各更新 1 格。
- 本批默认古籍案例对齐分为调参 61 例 100.0，内部保留 298 例 100.0。问期及显式日切分支未进入常规读数，持平属预期，不能推出现实命中率。
- 自动复核重放逐条核对双方执行条件、结果和存档书证与现行索引。任一侧缺证或失效，仅撤对应自动提示，保留正常主答。两组强弱及运段样本，双侧分别移除、改写凭证，八次均回到单口径简答。只问五行的日期背景不再带出整段流月和大运。
- 单源检查按五文件字面量逐行对照。仅 narrate.py 改变，chart_summary 从 8 到 9，新增对照首答复用日主投影。strength 从 16 到 19，新增三处为自动提示核主侧、核对侧与对照正文取条件时的域名，避免把同名规则的取用条件当作强弱依据。五文件合计 11→12、32→35，未增加强弱值副本。登记改 2 格，新增及变空均 0，判据与变异检查未变。

## 2026-12-28 · 第八百七十一批（交节停判回显与调候优先级）

- P2.13。调候与扶抑分歧时，对询问优先顺序或如何取舍的问法，简答先说明两套口径没有统一的先后，再按本盘已挂接且仍与现行索引相符的调候释义说明季节取向。1990-02-09 04:30 男问调候与扶抑以哪个为先，简答和报告均先交代乙木偏弱、两套取法与初春先丙的理由。移走执行轨迹、改月支或改证据摘要时，不挂未核释义。
- P3.7–P3.9。交节停判请求同盘对照时，正文、六种视图和两种格式均显示本次与对照的口径、各自停判状态及共同输入限制，共核 112 件，目标对照回显 0/70 → 70/70，单口径、旧档与正常盘 42/42 与基线逐字相同。分析层比较步骤不再把代表时刻四柱记为相同，四份受限样本误报 4 → 0，改为两侧“未定”、状态“条件不足或未覆盖”。`conclusion` 字面读者登记 15 → 16。
- 定向回归 41 项通过。40 盘金标机械与措辞指纹未变。默认调参 61 例 100.0、内部保留 298 例 100.0（最低 98.1）、外部集强弱 34/57；《千里命稿》同三集为 1.4、76.7、12/57。分集持平，以上均为古籍案例对齐分。新增独立审定 0 条，已绑定待整条审定仍为 17 项。

## 2026-12-28 · 第八百七十批（从儿取用与千里次档书证）

- 同批复查 P1.134。f901bc8b0183 的八字全测及根桥接发现三项位置与口径登记漂移。定格与书证两门共同核对 35 行、47 次、44 个行词锚点，只在真从儿取用分支核准说明和缺项两行，新增回写格名和另加改取文字均判红。仲裁门实跑建禄、真从儿两盘，固定为扶抑的两种变异均被拦截。桥接三项复验全过。
- P1.119、120、126。两张新卡分别查《滴天髓阐微》5265–5267 行和《千里命稿》981、1009 行。隔离会话从原书重新检索，核 11、16 处原文。顺局只在已辨从儿后另核提纲、财与印官，次档另查年日时支，引用分别为 B007-A13、B010-A19。项目 11 本 920 章，主张 160 → 162，独立复核接受 135 → 137，可分发 59 → 61。新增专条执行范围另按 library/reading/delivery-bazi.json 核验。
- 1989-05-25 20:00 日主偏弱 −7.45。月支本气食伤、局中见财、印官未透，按从儿顺势由喜印比改取食伤、财，巳月乙木调候主癸另列。1989-01-16 透印、10-12 月令不合，均以 20:00 复验，暂停喜忌。调候对照和跨口径表显示实际取法，原有键供历史读取。假从边界与旺极、太衰的反例留核。
- 1971-09-26 06:00 失令无天干帮扶，三支得气，最弱改次强。1992-03-19 16:00 的次弱只作条件对照。2023-03-19 14:00 全印之助且当令见官，不能仅凭助力过半判最强，依 1090–1092、1143–1145 行改记印重待辨。2041-09-25 12:00 四助均为比劫，仍取最强。三干同向、字数过半、从儿藏透限制均为项目归纳，未据书例回填评测。
- P1.128–130。五文件静态读者逐一核实。叙述层合并重复的强弱专题判断，引用 18 → 16，另四文件分别 11、0、0、5，合计 34 → 32。40 盘金标两层相符。默认调参 61 例 100.0，内部保留 298 例 100.0（一位小数，最低 98.1），外部 69 例强弱 34/57。千里同集 1.4、76.7、12/57。分集持平，未据此认定例外普遍成立。
- 逐叶比对 64fea729c75f。规则登记新增 12 格，叙述表 3 格，按 claim_id 对齐的分发索引新增 30 格，以上改值、变空均 0。契约改批号与范围 2 格。B007 顺局 C049 从未读转直接引用，引用 5/62 → 6/62，原未引章移出且后续项顺移，调整覆盖率和原范围说明。B010 增一条强弱篇引用。内核改调候比较方法名，经 kernel 同源生成。

- 终审。八字十二项记录含 472 处逐字证据，按书号、行和引文去重为 293 处。七条原审继续通过。三版各 6516 盘对照中，格局用神相对基线变化 85 盘，完整流年轨迹 568 → 564 → 479。核验 99 个印重待辨、76 个次档盘的运年关系和撤引。另验分科两口径各 3840 步运、2412 个交节时辰和 804 个季令界。五项强弱及取用执行仍有反例，P1.133 的季夏余气、月令暗藏与从伤三组留核。详见本地 scratch/next-strength-final.md 与 scratch/next-years-closed.md。

## 2026-12-28 · 第八百六十九批（千里流年分段与原局克合）

- 同批复查 P1.86。e44ccdd2c781 的干净检出在全测面发现读者登记遗漏。独立核对五个文件，流年简报多读一次 strength.pattern_use，strength 字面引用 33 → 34，另外六键计数一致。顶层判断与摘要投影关系仍由原断言逐项校验。
- P1.30。按《千里命稿》整理本 1917、1983–1986、1992–2013、2384、2395、2415、2425–2430、2437 行，分析层按岁干、岁支本气记录同类、生克、原局克合与同期运的直接、间接关系。叙述只读分段和已存关系，缺性别或未交运仍列原局克合。格局用神待定或无同期运时不挂 B010-A15 整条执行依据。合与克可同时列出，争合、解救与吉凶另判。
- 1990-01-05 10:00 问 2015 年，缺性别原局克合 0 → 4，男盘直接 0 → 3、间接 0 → 3。2014 年 8 月 26 日 16:06 运内换权重，2019 年同一月日时分换运。实施侧按 1990–2049 年复算 180 份输入，合计 660 条原局关系，121 个交叠运段共 1174 条。120 个旧结果重放简报逐字一致。
- 独立复核见 library/reading/delivery-bazi.json。复核者独立检索底本后取 32 项流年书证，315 组含 129 组无匹配运，186 组共 201 个相交运段，176 条满足完整引用条件。39 组默认简报逐字同旧，原 6 条已审规则的实现依赖增量均有复核。通过数 6 → 7，缺绑定 2、已绑待核 15。范围限 B010-A15 的机械判断，1994 行“生畏”异文不作定性依据。
- 默认口径调参集 61 例、内部保留集 298 例古籍对齐均 100.0（一位小数，保留集 297 例满分），外集 69 例强弱 34/57、调候 6/7。千里专题同两内集分别为 1.4、76.7，外集强弱 12/57。现有评测未覆盖本次流年关系，持平属预期。40 盘默认指纹一致。层间新增嵌套字段见 CONTRACT.md 与本科 layer_contract.json。

## 2026-12-27 · 第八百六十八批（调候单元格书证、交节窗口和无日期盘）

- P1.15–53 中八字相关项。整条独立复验见 library/reading/delivery-bazi.json，7 条中 6 条按所列范围通过，71 处底本短证。ming.dayun 和千里的 direction、start、decades、blade、season 通过。千里流年 years 的缺性别原局关系与岁运生制仍有争议。用三次增量凭证串接旧盘重放及兼容显示，字典形和列表形分别回验。正式资格检查中缺绑定 3 → 2，已绑待整条核验 21 → 16，调候仅 7 个格子可用，整表待审。随包材料 58 件待核。
- B011《穷通宝鉴》按季、月独立短标题重切，预演 16 章改为 116 节，6 节直接取证，11 个标题无独立正文，99 节未读。独立会话从题面重检两本，13 张规则卡均按限定范围通过，7 张可按实际执行的月支、日干、主佐值分发。另 6 张含条件或异文，留在研究区。三处标题证据与 47 处段落证据分存。未覆盖部分不得补挂。见 library/reading/pilot/B011 的资产、校读和复核记录。
- 与 3bb4d0aa8b1f 对照。引文表主、佐、原文三个字段新增 1、变空 3、改值 3；内核主佐新增 1、变空 2、改值 2。维基转录本 915 行正二月并称，寅戊由条件句癸改为先丙后甲，补佐甲，原文改用并称句。整理本 539 行后字下有脱字疑点，541 行独证先丙。245、269 行戌乙专取癸，撤去丙主和重列的佐癸。278 行限十月木局透癸，丑乙撤戊并撤引文。两本重复十一月，缺十二月依据。酉乙按 255 行、整理本 142 行分秋分前取癸与秋分后先丙后癸，缺公历或跨界时不定。原始月表保留后段值，分析和誊抄门另验分界。八条非冬季月词定位从三冬归回春夏秋。调候同步改写真源，再由内核分发。
- 先按书证修订基准。MT455 只验 917 行所明言的除寒需丙，MT464 另验并称主佐，二者同节。MT516 为秋分前，撤旧主丙佐癸，改验癸。MT526 按九月例外改验癸。MT553 原样引文与日期转入排除账，丑乙缺证回归检查须留空。MT561 新取 1105 行冬末戊土丙主甲佐，按历法独立反查 1984-01-15 10:00。五项均可回查，评分分母和下限未缩减。旧样本与新样本不可直接比较。建器隔离重跑两次，保留全部既有校订、编号与说明，未回写主册。
- 默认古籍 strict 调参集 61 例 100.0，未参与本轮调参的内部保留集 298 例 100.0（一位小数，297 例满分），调候分维分别 60/60、51/51。独立外集 69 例强弱 34/57，调候 6/7。千里专题同三集为 1.4、76.7、强弱 12/57，均属同口径回归，分数持平不能作新书证。
- 输入层核对 2,412 节与相邻时辰共 7,236 组。漏报 660、误报 612、无关候选 4 组均归零。37 个整分交节与前后各两分钟共 185 组符合时间契约。千里季内按四立前十八日另判，复核 804 个切点，同日子时 771 次误定、次日 36 次误报均归零。输入时段、时区和误差是工程约定。
- 无公历时刻的四柱按顺逆列干支，起点、起运岁数和余月日留空，取消占位纪元流年。旧档显示时剔除占位流年派生冲克，保留运序项。40 盘中九个纯四柱样本变动，五盘联动天克地冲和对应标签。其余 31 盘机械层一致。历史叙述另有 MP070、MP072、QTBJ007 五月丙火季名纠正。机械指纹 213ddea1797c65c3 → 9d553357fbd44540，措辞 8ea58e95ec4c640f → 07e99388cfd18d12，新旧不可比。

## 2026-12-27 · 第八百六十七批（可复现安装、日期冲突与交付复核）

- 落点检查注册 --selftest 与帮助，扫描期间读不到模块或变体时逐件列出路径并判红。复验命令、旗标、遍历保护、空目录负例及八字全测。
- 文档、案例隔离与书证门使用独立临时树。落点检查按实际扫描模块、根变量与历史夹具残留验收，移除旧落点豁免。登记新建临时目录的写点和六爻动态旗标调用行。
- 安装代切换时重读状态，避免先取旧列表再核新指针。安装、回滚与清理共用运行区锁。指针无效或当前代不完整时拒绝清理。临时区重放切换及指针损坏两例。
- 校勘重算及写回要求 zhconv 与本科补字表可用。开发环境装入 zhconv 1.4.3 后复验，离线技能只需标准库。ZIP 直接存储条目，使不同压缩库构建的同一版可逐字节对拍。
- DSH 检索使用宿主兼容的对象参数，空检索给出补参提示。以本机插件链接加载真实工具注册服务，核对按规则检索和同盘导出。
- Windows 旧工作树与干净检出对拍，技能中 29 件仅换行不同。交付文本、实现凭证与规则版本统一按 LF 计算，底本另按原字节核对。旧 CRLF 规则哈希与新值不可比。打包排除自检负例，闭包按学科核对通配项。
- 共享规约门改在系统临时树复现四项负例。登记临时目录创建写点，撤销文档门对旧探针文件名的豁免，避免并行构建误收探针。
- 农历日期与公历日期或时刻同传时拒绝冲突，补齐命令行正反例。仅宽泛时段仍交由用户补充时辰。干净克隆改用在库校订本和登记的首参照，书源覆盖台账排除可选抓取件，负例改动实际行数。覆盖范围与旧表不可比。
- 规则注册表对拍新增 6 格，变空 0、改值 0。月令透藏、三日折岁、行运喜忌补充主张编号及范围，仅支持所述原理。契约表改值 1 格为版本说明，键面相同。正式口径需另对照本组的审定主张、实现、实际同盘断言和分集记录，候选继续研究。
- 发布包以包内构建状态及提交标记版本。源码与包内的规则哈希同时排除格名见证、案例豁免、评测门槛。规则哈希新旧不可比。随包材料按实际裁剪后字节核对。Windows 冷启动预建日期目录，重复导出按同一成品核验。运行代支持按编号回滚。

## 2026-12-27 · 第八百六十六批（问题优先报告、规则定位与《千里命稿》专题口径）

- P3.5 核对《千里命稿》底本第 1540 行与地支篇。正官格破坏条件只并举刑冲破害，缺少地支相破的具体配对。撤去套用的破表，规则轨迹中列为待核。以 1984 年 9 月 17 日 08:30 男命的子年酉月复验，报告不再据此列月支逢破。
- 契约新增 question_calendar、rule_trace 与可选 profile_comparison，普通分析 34 键，含 time_input 与对照块的白名单 36 键。节日与月中干支在 analyze 阶段转换。默认 Markdown 与独立 HTML 共用正文，DSH、离线 render 和 narrate CLI 按问题先给简答。身强弱说明相对扶耗、健康边界和交节变化，调候主佐分歧与扶抑、格局取用分列。
- 正式报告仅用执行记录中的审定释义与定位。原术语和工程权重均作项目说明。历史研究接口 narrate(a) 保留原始语料供内部金标准和研究回验，独立入口与报告走 details_only。旧记录缺少执行依据时标明缺项。研究语料、术语及所有旧参考资料的全面独立复核仍是发行前置条件。
- 《滴天髓阐微》原卡 B007-A08 留存争议，删去底本无据的“得物力”另制 B007-A11，由独立会话复核。原注册规则逐项对拍均相同，另追加 profile_rules。B010 的《千里命稿》专题按原书建立 18 张规则卡。口径为 implemented、maturity=research，支持显式选择、同盘对照、独立评测和分口径缓存。中间强弱、复合格局、调候、取用及外格条件有缺口，适用范围与工程约定见 references/bazi_school_profiles.md 第八节。学校表删去误归《千里》的阐微见辰决策。该口径只达到专题试用阶段。
- MT478、MP066、MP070、QTBJ007 四盘强弱依据原先漏列合局项，现按藏干分项、得令与合局独立复算一致。40 例金标准机械指纹 213ddea1797c65c3，历史叙述指纹 8ea58e95ec4c640f。正式报告改为问题先答、去未核长引、显示规则依据，三盘及默认报告指纹重录，动态审定条目单测。滑窗的删除负例改为定位最后一个有批号的标题，避免只删掉无批号的历史段。
- 实跑古籍案例对齐分，默认 tune 61 例 100.0%，未参与调参的 holdout 298 例 100.0%（一位小数，从格 19/20，大运无适用例）。独立 external_holdout 69 例的强弱对齐 34/57。专题研究口径使用同一评测标准，tune 61 例 1.4%，holdout 298 例 76.7%，external_holdout 69 例强弱 12/57。研究口径保留未判，缺项仍计失配，tune 中有 60 例需要独立调候。当前计分与三集预期均沿用原值，仅作古籍案例回归。
- 独立复核结果逐卡绑定作者、主张摘要、版本、底本行号和逐字证据。改动失效时旧报告重导不再展示失效释义。B007-A12 补入月时相附条件。书源覆盖表按生成器重建，扫描文件数 540 改为 547，未归属书名指针 193 改为 192，底本行覆盖无改值。候选脚本和回归已跟踪。


## 2026-12-27 · 第八百六十五批（阅读流水线 I 模式《》章标题与第二本八字试点 B008）

- **定界器新增 I 模式《》章标题**：`library/reading/prepare.py` 此前只在正文区无 A–F 章结构时按 G 序号小节或 H 卦名四字象切块；《渊海子平》底本使用《》圈起章名，旧跑 **0 章 / 0 段、conf low**。新增 `BOOK_TITLE_RE`：整行 `《…》` 圈起的 2–30 字章名（可含全角空格），允许紧随 ≤12 字且不含 ★ 的短说明，兼容《论　五　行　生　剋　制　化》各有所喜所害例、《干　支　体　象》天　干、《宝法》第　一／第　二；**排除《诗诀》★…、《甲》★…这类「短标题＋★＋歌诀正文」行**，避免诗诀正文误切为章。模式序号为 G/H 之后，只在正文区既无 A–F 章、也无 G 序号小节、也无 H 卦名条目时启用，B001–B007 定界逐字段不变。`--selftest` 扩到 16 条，新增 I 模式正例 3 条与诗诀/单字《甲》负例 3 条。
- **第二本八字类阅读试点 B008**：`library/reading/pilot/B008` 用《渊海子平》真实精读五行生剋制化（J00-C003）、日为主（J00-C004）、月令（J00-C005）、大运（J00-C008）、弃命从杀论（J00-C071）五章，**10 条原文主张、13 条逐字引文**，其余 72 章 `not_read`。定界读数 **77 章 / 2366 段、正文起 L27、structure_confidence=high**，无一章 0 段；`verify.py` 与 `check_reading_pipeline.py` 全绿，八本合计 **690 章、106 条主张**。
- **边界与诚实**：B008 只确认定界结构与选章可复现，不宣称已精读全书；`reader_status=engineering`，未做隔离模型交叉验证或真人盲评。未改推演判据、案例 expected、计分口径、金标准指纹与既有阅读试点的定界清单。
- **验证**：`prepare.py --selftest` 16 条、`verify.py --selftest` 十三类、`check_reading_pipeline.py --selftest` 三类全过；`check_reading_pipeline.py` 全绿（8 本、690 章、106 条主张）；`readout_ledger.py --quick` bad=0（41/47、跳 6）；`chlog_window_test`（第865→851批、索引最大850）、`floor_ratchet_test`、`write_sites_test`、`entry_docs_test`、根 docs fast 全过；`scripts/ci_fast.py --stop-on-error` 6 步全过（首次并发组内 dsh_plugin 因既有并发竞态偶发红，单独复跑与二次 CI 均 rc=0）。根 pytest 171 passed／1 failed，唯一红仍为既知未入库 `bazi/data/cases/qianli_candidates.json`（未 commit/stage，不放宽门）。

## 2026-12-27 · 第八百六十四批（穷通宝鉴命例 instant 反查修正：四柱／十神／藏干满格）

- **真实缺陷（《穷通宝鉴》命例 datetime 反查口径）**：`bazi/dev_tools/build_bazili_cases.py` 的 `build_datetime_index()` 旧用 `boundary="day"`，先按午时三柱筛日、再直接取时支代表中点。引擎 `chart` 既已走 **instant**，5 例 MP 命例的 `pillars.datetime` 落在交节当天但时支在交节时刻之前，instant 下仍属旧月／旧年，四柱取错：MP100（2072-11-06 00:30，立冬前）月柱庚戌≠辛亥；MP118（2060-02-04 03:30，立春前）年柱己卯／月柱丁丑≠庚辰／戊寅；MP176（2003-03-06 07:30，惊蛰前）月柱甲寅≠乙卯；MP178（2003-03-06 00:30，同上）月柱甲寅≠乙卯；MP374（2046-04-04 03:30，清明前）月柱辛卯≠壬辰。四柱之外，月柱十神与月支藏干随之失真。
- **通用修复**：新增 `candidate_clock_times()`（时支内取两小时中点 `:30` 与首尾安全边 `:05`／`:55`；子时含 00 时与 23 时两段），`build_datetime_options()` 改为在 1900–2100 先按年柱每 60 年筛候选公历年、再以 `day_ganzhi_of` 筛日柱、命中日才用完整 `ganzhi_of(..., boundary="instant")` 复核四柱；`build_datetime_index()` 取首个合法候选，新增 `sync_existing_datetimes()` 与 `--sync-only`（只同步存量 MP 命例）。存量已在合法候选内者保留；不合法者取「日历日差最小、再钟点差最小」的合法候选，优先 `:30` 锚点。正常增行改用 `(book, source_quote)` 判重避免重复追加。不改 `expected`、`source_quote`、`note`、`id` 与计分口径。
- **同步 5 例（仅 `pillars.datetime`）**：MP100 2072-11-06 00:30→23:30；MP118 2060-02-04 03:30→2000-02-19 03:30；MP176 2003-03-06 07:30→08:30；MP178 2003-03-06 00:30→23:30；MP374 2046-04-04 03:30→1986-04-19 03:30。逐例独立核验：`ganzhi_of(..., boundary="instant")` 对 `expected.pillars` 174/174 命例全等，案例总数仍 359（tune 61／holdout 298），无增删。
- **实测读数（第八百六十四批，新旧不可比）**：`bazi/eval/evaluate.py --split tune` **100.0%**（n=61，tiaohou 60/60）持平；`--split holdout` **99.5%→100.0%**（一位小数，n=298；pillars **227/232→232/232**、ten_gods／hidden_stems **208/213→213/213**、tiaohou 51/51、pattern 53/53、cong_ge 19/20、shensha 5/5）；**满分例数 292→297/298，仅剩 ZC014 98.1%**（从格真假），均分四舍五入 100.0 不代表满分饱和。这些是古籍案例对齐分，不代表现实预测命中率。
- **基线、账台与登记同步**：`bazi/dev_tools/check.py` 的 `BASELINE.holdout` 99.5→100.0、`DIM_HITS.holdout`（pillars 227→232、ten_gods/hidden_stems 208→213）、`FULL_CASES.holdout` 292→297；`bazi/dev_tools/check_floors.snapshot.json` 同批上抬（batch `2026-12-27-mp-instant`）；`bazi/README.md`、`bazi/docs/EVAL-PLAN.md`、`CAPABILITY.md`、`liuyao/dev_tools/readout_ledger.py`（bazi.holdout 与分维）同步回挂。账台 `QUICK_SKIP` 的 bazi.holdout 分维标签自上批改标签后陈旧未匹配、导致名义跳过 5 实跑 43，本批修正为现行标签（232/232 213/213×2 51/51 53/53 19/20）；`bazi/tests/write_sites_test.py` 写点指纹按新增同步写行补为两条。**全量账台另抓一处 863 批遗留登记**：`bazi(tiaohou94.1 … b39c0)` 自调候修正后实际已是 tiaohou 100.0／b=42 c=0，但该项在 quick 跳过集内未显形；本批按实重挂为 `bazi(tiaohou100.0 pattern100.0 常数从100 b42c0)`。复跑全量账台 **47/47 全一致（bad=0）**；quick 为 41/47、跳过 6、bad=0。
- **验证**：`floor_ratchet_test.py`、`write_sites_test.py`（46 写方／105 行写操作）、`entry_docs_test.py`、`chlog_window_test.py`（滑窗第864→850批、索引最大第849批）全过；`bazi/dev_tools/check.py` 全量 rc=0；`scripts/ci_fast.py --stop-on-error` 6 步全过；根 pytest 171 passed／1 failed，唯一红为既知 `data_tracking_test` 报 `bazi/data/cases/qianli_candidates.json` 尚未 git 入库（本批未 commit/stage，不放宽门）。
- 未改引擎判据、案例书载真值、expected、计分口径与金标准指纹；旧 99.5／98.9 及更早读数归档，与本批不可比。

## 2026-12-27 · 第八百六十三批（调候案例 instant 反查修正：tiaohou 满分）

- **修 `dev_tools/build_tiaohou_cases.py` 的调候案例反查口径**：`find_datetimes()` 旧用内核默认 `day` 边界扫 1984–2003 的公历时刻，而引擎 `chart` 用 **instant** 边界。结果八例调候案例的 `pillars.datetime` 落在交节当天 10:00，在 instant 口径下仍属上月，`tiaohou` 表取错月令——tune 掉 3 例（MT455/464/474）、holdout 掉 3 例（MT034/035/045）。
- **修复与同步**：构建器改走 `ganzhi_of(..., boundary="instant")`，新增 `sync_existing_datetimes` 与 `--sync-only`（只同步存量 datetime，不新增案例），并同步 **8 例** `bazi_classical_cases.json` 的 datetime；不改 `expected`、`source_quote`、`content_key`。
- **实测读数（第八百六十三批，新旧不可比）**：`bazi/eval/evaluate.py --split tune` **95.1% → 100.0%**（n=61，tiaohou 60/60）；`--split holdout` **98.9% → 99.5%**（n=298，tiaohou 51/51，pattern 53/53，pillars 227/232、ten_gods/hidden_stems 208/213）。这些是古籍案例对齐分，不代表现实预测命中率。
- **基线与登记同步**：`bazi/dev_tools/check.py` 的 `BASELINE` 按实测重挂（tune 95.1→100.0、holdout 98.9→99.5）、`DIM_HITS`（tune tiaohou 57→60、holdout 48→51）、`FULL_CASES`（tune 58→61、holdout 289→292）；`bazi/README.md`、`bazi/docs/EVAL-PLAN.md`、`CAPABILITY.md`、`liuyao/dev_tools/readout_ledger.py`（bazi.holdout 与分维）同步回挂；quick ledger bad=0。构建器 UTF-8 守卫提前到 argparse 前，修 CLI 编码门。`bazi/dev_tools/check_floors.snapshot.json` 同步上抬到同批实测值（batch `2026-12-27-tiaohou-instant`），`floor_ratchet_test.py` 由红转绿；`check.py` 顶部口径注释同步改为 100.0/99.5 与 292/298。
- 未改引擎判据、案例书载真值与计分口径；旧 98.9／95.1 归档，与 863 后不可比。

## 2026-12-27 · 第八百六十二批（G 模式目录跳过与第一本八字阅读试点 B007）

- **修 `library/reading/prepare.py` G 模式目录跳过**：正文无 A–F 章结构、回退到「序号＋顿号」小节（G 模式）时，旧回退把正文前目录整切成 0 段空章。现按「下一非空行是长散文」的 G 标题定位正文起点：《滴天髓阐微》原误切 124 章／5688 段（含 62 个目录空章），改为 **62 章 / 5687 段**、正文起 L69、`structure_confidence=high`、无 0 段空章；目录不入 manifest 章枚举。B001–B006 重跑定界清单逐字段不变。
- **第一本八字类阅读试点 B007**：`library/reading/pilot/B007` 用《滴天髓阐微》真实精读体用、精神、月令、生时、中和五章（J00-C013–C016、C018），**10 条原文主张、13 条逐字引文**，其余 57 章 `not_read`。七本试点合计 **613 章、96 条主张**，`verify.py` 与 `check_reading_pipeline.py` 全绿。
- 未改推演判据、案例 expected、计分口径与金标准指纹；本批只修阅读定界与新增真实精读试点。

## 2026-12-27 · 第八百六十一批（共享内核 find_solar_date 增 boundary 参数；八字无行为变化）

- 共享内核 `kernel/yishu_core/common/ganzhi_calendar.py` 的 `find_solar_date` 新增 `boundary` 参数（默认 `day` 保持原行为；`instant` 时交节当天依次试安全时点并只取新月令时点，非交节日 12:00 不变）。经 `kernel/sync_kernel.py --write` 分发两科；该函数仅六爻 `eval/case_runner.py` 调用，八字无调用方、无行为变化。
- 八字典故、案例 expected、评分口径、读数与金标准指纹均未改动。

## 2026-12-26 · 第八百六十批（《千里命稿》候选池一次性开卷）

- 按预注册对《千里命稿》候选池 74 案一次性开卷：`open_candidate_pools.py` 纳入 qianli 池，并把显式日主强弱标签机械映射为书载强度档（最强／中强／次强／身强／身旺／强旺／日主自强→偏旺；最弱／中弱／次弱／身弱／日主虚弱／官重身轻／财重身轻／财多身弱／财强身弱／杀重身轻／母旺子虚／母多子病→偏弱；化木／化水等形态词不映射，记不适用）。
- 开卷结果：可判 25 案（命中 17／未命中 8），不适用 49 案（无强弱判准或四柱不可还原）；可判 n=25<30，按冻结口径 `aggregate=null`，只报逐例红绿，不出率值、不作能力声称、不入评分分片。`result_sha=c1107e39374ff6a1`，记录 `open_count=1`、指标冻结。
- 复验器改为双态（未开卷 null／已开卷合法留痕），补 `result_sha` 复算、冻结指标、状态一致性与开卷留痕负例；提取器 13 类、复验器 22 类内存负例与专项 pytest 全绿。未改引擎判据、案例 expected 与既有读数。
- **基础设施登记随 859 扩池补齐**：`case_carry_audit_test` 与 `case_anchor_census_test` 改为全库 741 例／候选 258（含 qianli 74）；`devtools_edges_test` 登记 4 条 qianli 依赖边；`write_sites_test` 登记 `mine_qianli_candidates.py` 的写点；`selftest_face_test` 记为 97 份不带自证；`flag_registration_test` 动态登记行号随 check.py 改为 1080；`bridge_untracked_ledger_test` 登记三份待入库原生 pytest（`qianli_candidates_test.py`／`eval_cache_env_test.py`／`yingqi_order_rule_test.py`）。根 pytest 171 passed、1 failed：仅 `data_tracking_test` 如实指出 `bazi/data/cases/qianli_candidates.json` 尚未 git 入库（本轮未 commit/stage，未绕过该门）。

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
