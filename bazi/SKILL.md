# 八字科 SKILL

**状态：机械推演已立（非命运断言）。** 输出四柱、藏干十神、天干十神、空亡、强弱、格局、
喜用神、大运 8 步、流年干支对照；**不做**格局吉凶定论、大运流年批断、命运断语。

## 意图路由

- 问「一生格局 / 命运趋势 / 宜何业」→ 本层给机械因子与趋势骨架；解读归 LLM 转述，禁止宿命断言。
- 问「父母 / 配偶 / 子女 / 家里人」「家庭氛围」→ 读 `references/bazi_liuqin_gongwei.md`
  （宫位与星双参；不断生死、不数人数、不判离婚）。
- 问「体质 / 身体哪一路要留心 / 老毛病」→ 读 `references/bazi_jibing_tizhi.md`
  （五行配脏腑、虚实、取伤重；**不诊断、不预测生死、一律建议就医**）。
- 问「你先说我以前 / 我这盘准不准 / 出生时辰记不清」→ 读 `references/bazi_qianshi_yanpan.md`
  （定时辰与已过往运反推；两件对不上就承认这张盘可能不是他）。
- 问具体一事 → 走卜科（**六爻** `liuyao`），不越位。

## 能力

| 命令 | 作用 |
|---|---|
| `scripts/chart.py` | 出生公历/干支 → 四柱盘（含空亡、天干十神） |
| `scripts/analyze.py` | 强弱/格局/喜用/大运/流年机械推演 |
| `scripts/narrate.py` | 因子正文（明确非命运断言） |
| `scripts/render.py` | 因子报告 |
| `dev_tools/check.py` | 契约完整性 + 冒烟 + 金标准 |

## 禁止

- LLM 心算四柱或十神（铁律一）。
- 在 narrate 里编命运结论（必富必贵、某年一定）。
- 把机械推演说成「命已算准」或现实预测命中率。

## 参考文档（读法层，均带源L逐字回验）

| 文件 | 管什么 | 何时读 |
|---|---|---|
| `references/bazi_liuqin_gongwei.md` | 六亲·家宅·家人：宫位与星双参、五种「破」的关系语义、禁句表 | 问父母/配偶/子女/家庭氛围 |
| `references/bazi_jibing_tizhi.md` | 疾病·体质：五行配脏腑、虚实、相生亦生病、措辞边界 | 问身体、体检该留意什么 |
| `references/bazi_qianshi_yanpan.md` | 前事·验盘：时刻切法、定时辰流程、已过往运反推 | 问「我以前」或校出生时辰 |
| `references/bazi_shishen_terminology.md` | 十神术语释义 | 术语对不上时 |
| `references/bazi_yue_shi_ge.md` | 五虎遁/五鼠遁与月支格局 | 排盘口径有疑时 |
| `references/bazi_ditian_sui.md` | 滴天髓要义：体用、衰旺、八格取法、病药（引擎未实现结构化格局） | 问格局取法、体用扶抑、病药 |
| `references/sanming_tonghui.md` | 《三命通会》条目导览与纳音／神煞断语（引擎未实现条目级判定） | 问《三命通会》怎么说、纳音总断 |
| `references/judge_comparability.md` | 判准可比性矩阵：书载断语与引擎字段哪些能比、哪些不能 | 拿古籍断语对引擎输出前先查 |
| `references/book_coverage.md` | 书源覆盖度台账：哪本书被引到哪几行，三口径分列（不可读作判据完备度） | 问「某部古籍挖了多少／还差哪些」 |
| `references/bazi_ziping_zhenquan.md` | 《子平真诠评注》格局成/败/救应逐字条文与引擎规则表对账、异文登记 | 问格局取法所本、成格破格依据 |
| `references/bazi_lingdian_buyi.md` | 零引底本体例判定：五行大义相生相克干合、渊海子平藏遁歌、兰台妙选官星 | 问「这些书里有什么能用／为何不接线」 |
| `references/bazi_changsheng_liangpai.md` | 十二长生两派并存、阳顺阴逆干级长生、为何不能统一两表 | 问长生/墓绝口径或内核表何以不一致 |
| `references/bazi_neihe_biaodui.md` | 纳音/旬空/三合/六冲/十二名的古籍逐格回指与底本讹字登记 | 问「这张表书上有吗／底本字为何不同」 |
| `references/bazi_shensha_qili.md` | 天乙贵人/桃花/驿马/华盖起法所本、两书异说取用 | 问神煞怎么起、为何两本书不一样 |
| `references/bazi_shensha_ganxi.md` | 禄神/文昌/羊刃/金舆起法所本、羊刃阴干三派异说取用 | 问禄位/文昌/羊刃为何只取阳干 |
| `references/bazi_shensha_sanhe.md` | 将星/亡神/劫煞起法所本（三合绝/临官/中位）、飞刃＝羊刃六冲、派生表口径 | 问三合局神煞怎么起、为何是派生表 |
| `references/bazi_shensha_fangju.md` | 孤辰/寡宿起法所本（三会进前一辰为孤、退后一辰为寡）、申酉戌孤取亥、神峰通考 L2366 异文 | 问孤辰寡宿怎么起、申酉戌为何取亥不取丑 |
| `references/bazi_shensha_rixi.md` | 红艳起法所本（日干 10 干，《神峰通考》L1291 口诀）、阴差阳错起法所本（日柱 12 日，《三命通会》L730）、红艳书间异文（三命通会 L733 戊子/壬巳）登记不取 | 问红艳/阴差阳错怎么起、红艳为何不从三命通会 L733 异文 |
| `references/bazi_shensha_zaxiang.md` | 天喜起法所本（年/日支 12 支，《易隐》L415 直值＋《神峰通考》L1242 红鸾逆数六冲派生）、天医起法所本（月支前一位，与《易隐》L512 月支+3 异系统并存登记不取） | 问天喜/天医怎么起、天医为何不从《易隐》L512 异系统 |
| `references/bazi_shensha_luopan.md` | 落盘函数 `shensha_of_chart` 把已验起法表按取用口径组合成盘级集合：日干神煞日干取、三合局年日支取、天医月支前一位、阴差阳错日柱；年支扩展／天医异系统／童子煞不验诚实登记 | 问某神煞"取哪一柱"、落盘为何同年支又取日支、天医为何取月支不取年支 |
| `references/bazi_shensha_xiaofei.md` | 消费函数 `shensha_at_branches`（卜科只报应落：日干五神＋日支/年支四神）／`tianyi_guiren`／`taohua_zhenjia`（《三命通会》L456 真假咸池旁证，不改安星）逐格对账；`year_stem` 参数不消费的沿革差异登记 | 问六爻挂盘怎么安神煞、"应落"与"盘中出现"有何别、真假咸池怎么判 |
| `references/bazi_shishen_dingyi.md` | 十神定义式：`ten_god` 100 格 ↔《命理探原》L379「以日干为我…阳见阴为正、阳见阳为偏」＋五阳干/五阴干全表；败财/劫财、偏官/七杀异名；十神↔六亲桥 | 问十神怎么定、为何甲见乙是劫财、败财与劫财/偏官与七杀是不是一回事 |
| `references/bazi_canggan_shishen.md` | 地支藏干→十神：`canggan_ten_gods` 120 组逐藏干对账《渊海子平》L42 藏遁歌＋《命理探原》十神表；本气/中气/余气层位、歌诀叙述序与引擎权重序的 5 支顺序差异登记 | 问地支藏哪些干、藏干各是什么十神、为何丑藏干顺序与歌诀不同 |
| `references/bazi_dayun_qili.md` | 起例：大运顺逆（阳男阴女顺／阴男阳女逆，按**年干**阴阳）、大运八步（生月柱起±1）、小运（时柱起·一位一岁）、五虎遁配宫干、命宫身宫（**逢卯安命·逢酉安身**，591 批改正后与三书合证 144/144） | 问大运怎么排顺逆、八步从哪起、小运怎么起、命宫身宫怎么定、为何身宫恒为命宫对宫 |
| `references/bazi_taiyuan_wuhe.md` | 五合与所化之气（甲己土·乙庚金·丙辛水·丁壬木·戊癸火，《命理探原》L184 一句同载）、胎元（月干进一位·月支进三位，两算例在 L565）；化气非「取某一方五行」简写；《三命通会》L342 记胎元法而议其未审、改主三百日法 | 问哪两干相合、合成什么五行、胎元怎么起、胎元为何要进三位、三命通会是否取此胎元法 |
| `references/bazi_sanxing.md` | 三刑：七对有向（申→寅·子→卯·寅→巳·戌→未·巳→申·丑→戌·未→丑，三合加三会推出）＋自刑四支（辰午酉亥，两见才报）＋无恩／恃势成环；刑名绑法取《三命通会》L470，与《命理探原》L214 相反（异说登记不调和）；只报结构不判轻重 | 问哪些支相刑、自刑怎么算、无恩之刑与恃势之刑各是哪三支、为什么三刑能成环、两书刑名为何对调 |
| `references/bazi_dizhi_guanxi.md` | 地支关系：六合（子丑·寅亥·卯戌·辰酉·巳申·午未，化气土/木/火/金/水,午未不派五行）／三合四局（生旺墓三点）／六冲（隔六位）／六害（合被冲，或冲被合，两条同解）；破族无书证且引擎不用 | 问六合是哪六对、合化什么、三合为什么是那三支、六冲怎么算、六害怎么来的、有没有六破 |
| `references/bazi_banhe_gonghe.md` | 半合：命局一支＋运/岁支补一支，**须含中神**（生旺·旺墓共 8 对）才算，生墓 4 对（亥未·寅戌·巳丑·申辰）不算；「半合」在古籍里指天干隔位合，三合两支古称「拱合」，「虚拱」是隔一位取中间支（另一结构） | 问什么叫半合、拱合、半合为什么不含生墓对、虚拱和拱合是不是一回事、半合要几支 |
| `references/bazi_weici.md` | 位次：紧贴/隔一位/隔二位三档决定合冲成立与否——六合须紧贴才合、六害间隔不论、局合逢冲看旺支与紧贴、冲合刑害并见按 方合>局合>六冲>六合>刑害 取舍；引擎只报「候选关系」不分位次，下游要裁定需自己补 | 问年时遥隔的合还算不算、隔柱的冲成不成立、冲合同时出现听谁的、为什么子午隔了丑就不冲 |
| `references/bazi_sanhui.md` | 三会（方合）：寅卯辰木／巳午未火／申酉戌金／亥子丑水，三支**一气联贯**（连续三位），须三支全见才成局（只二支不算、夹闲字仍算）；与三合只共享中神一字；「三会」一词在古籍里另指三合（申子辰），两书相反 | 问三会是哪四组、三会和三合差在哪、为什么缺一支就不算、方合夹了别的支还算不算 |
| `references/bazi_tianke_dichong.md` | 天克地冲：**天干相克＋地支相冲双全**才算（只天克只算「天克地害」，如丁未对壬子）；只与**日柱**比，运/年柱另一侧；「天冲地击」是另一术语、至少四义（干支结构／辰戌天罡地魁／戌亥辰巳天罗地网／东南西北方位），只有干支结构义与它同构；吉凶两书相反（滴天髓「最凶」／三命指迷赋「贵格」），引擎一律不判 | 问什么是天克地冲、天克但地支只是害算不算、是不是跟所有柱都比、天冲地击和天克地冲是不是一回事、天克地冲一定凶吗 |
| `references/bazi_basis_audit.md` | 引注为什么会「看起来有出处、其实没人验过」：引擎 53 条 basis 里曾有 **13 条不含源L**（机器门判据缺源L 即整条不可见），595/597/598 三处误引全在其中；**600 批已收口 12 条**（带源L 10→16，仅童子煞无书证保留），两处误引改正、六冲六害拆句、女命子星同书两说并列、天干合由「不可回验」转「可回验」 | 问某条判定凭什么、basis 里的书名靠不靠得住、报告的「出处」能不能查、引注与底本为何对不上 |
| `references/bazi_nayin_shiyi.md` | 纳音释义 | 用到纳音取象时 |
| `references/bazi_congge_huage.md` | 从格（从财／从官杀／从儿／从旺／从强／从气／从势）与化格（真化／假化／不化）凭什么判：29 组引文全部逐字回指底本；**四从是任铁樵自述「诸书所未载」**（滴天髓闡微 L4907），故其阈值（食伤≥3.5、主导差<0.8 等）**24 份底本里一个数字都没有**，属引擎自定刻度；化格「真化」条件两底本**写法不同**——滴天髓「不遇壬癸甲乙庚」vs 闡微本「合遇壬癸甲乙戊，而有一辰字」，引擎取前者 | 问凭什么判从格／化格、这些阈值是书上的吗、为什么同一命两本书结论不同 |
| `references/bazi_bingyao.md` | 病药（病＝原所害之神，药＝得一字以去之）：引擎取**月令本气为轴、有余为病、所克为药**——逐字依据在《神峰通考·损益生长四药说类》（源L47），药方向只有三对有明文；病名多为引擎拟名；十神层「印重财轻」出自子平书而非病药章 | 问凭什么判病药、这个「病」是书上的名字吗 |
| `references/bazi_chengbai_jiuying.md` | 格局成败救应（成／忌／救应三层）：哪些判据是《子平真诠评注》**逐字原句**（8 条，已补行号可回验）、哪些是**引擎的今译**（7 条，明标非书源逐字） | 问这条格局判据是书上原话还是引擎改写、依据在哪一行 |
| `references/bazi_verdicts_ledger.md` | 引文台账：本科 69 条引文哪些是**书上的原句**（可回指 25）、哪些是**引擎的今译**（非引文 10）、哪些只是路标（指针 9）——一张随时会报警的活表 | 问这条引文到底是不是书上原话、能不能回验 |
| `references/bazi_bingyao_sibing.md` | 病药的四病四药：书里怎么判「雕／枯／旺／弱」与「损／益／生／长」，以及引擎只做了其中哪一支 | 问病药有哪几种病几种药、引擎实现了多少 |
| `references/bazi_tonghui_guanhua.md` | 通会的正官／偏官喜忌清单与引擎那两格判据的关系：哪些是书里的、哪些引擎合并了、哪些维度引擎根本没有 | 问正官成格的条件是什么、引擎漏了哪一层 |
| `references/bazi_tonghui_gebiao.md` | 通会十格喜忌与引擎十格判据的整表差异：哪一层对得上、哪一层对不上、哪一格吉忌相反 | 问引擎的格局判据和古书差在哪、差得多不多 |
| `references/bazi_pattern_ji_layer.md` | 引擎的格局忌神到底出自哪本书：《子平真诠评注》源L140「何谓败」逐格八句与引擎十格忌神的对照（九格 ⊆ 该格败因）；**月刃格不在本段**——两神出处已由 611 批收口到同书论阳刃章，见 `bazi_yangren_ji_source.md` | 问格局的忌神是书上的吗、哪一格对不上、月刃格为什么另算 |
| `references/bazi_cheng_condition_source.md` | 成条件层的附加条件（614 批）：源L136 八格成句里有**十二处附加条件、六类**，而引擎成条件只查「十神透没透」＋一个 `strength`（刑冲破害／位置／根气／有无／制伏五类**无字段**）；两盘实证——财印双透＋卯酉冲仍判成格、月刃齐透且 basis 写明「忌神透:食伤/财」仍判成格；与 611／613 同一根因，补条件须同时补救应 | 问「书说官逢财印又无刑冲破害才算成，引擎查了吗」、问为什么有冲照样判成格 |
| `references/api_spec.md` | chart／analyze／narrate／render 四段契约 API：输出机械因子与推演标签、无命运断言 | 问「模块之间能传什么键」「输出字段有哪些」时；改实现前先核契约 |
| `references/bazi_tiaohou.md` | 调候（《穷通宝鉴》月令取用）读法：调候只是取用一个维度；120 格现状见 `bazi_tiaohou_gaps.md` | 问「调候用神怎么来的」「为什么不全看调候」时 |
| `references/bazi_doc_audit.md` | 文档收口结论（751 批）：引用门请写件名，不写项号；份数用 18 dz／24 在盘两套口径 | 改文档时 |
| `references/bazi_doc_index.md` | 主题索引（752 批）：按 10 簇查文档，簇内先读权威件 | 找某主题的文档时 |
| `references/bazi_cong_ge_gap.md` | 从格（750 批）：真/假期望＝章位标签，不可评；94.4% 是结构判与章位的一致率 | 引用从格分时 |
| `references/bazi_jian_ge_source.md` | 兼格的来源与书证（749 批）：兼格＝引擎叠算层，书的支持 1/24 | 谈兼格时 |
| `references/bazi_pattern_name_scope.md` | 格名不可评测的原因（748 批）：书认类别词、不认「X格」；格名靠单源表＋结构门 | 谈格名覆盖率时 |
| `references/bazi_citation_scope.md` | 引注范围（747 批）：真同源 0/5，引注可回验 5/5；通则是常态 | 引用"理由有书证"时 |
| `references/bazi_cheng_bai_basis.md` | 成败理由出身（746 批）：理由同源 5/36，结论满格不等于理由满格 | 引用成败结论时 |
| `references/bazi_cheng_bai_parity.md` | 格之成败逐例对读（745 批）：36/36，破格 5 例在册 | 核格名体系时先看这一面 |
| `references/bazi_jian_ge_inventory.md` | 兼格盘点（744 批）：50 例有兼格、无格名期望，六数可复算 | 谈「兼格准不准」时 |
| `references/bazi_ge_precedence.md` | 格之先后裁定（743 批）：源L221「透与会并用」、源L157 兼格分列 | 讨论格名或取格优先级时 |
| `references/bazi_strength_citation_audit.md` | 书证行锚（742 批）：「零书证」管打分面，登记型核查的书证文案合法 | 改 `strength.py` 或收窄判据时 |
| `references/bazi_bridge_verdicts.md` | 桥测逐件实跑账：在盘 ≠ 能绿，156 件的读数（742 批已全绿） | 怀疑某门「没人跑过」时 |
| `references/bazi_lazy_read.md` | 惰性遍历裸读（740 批）：`rglob` 后裸读的已知盲区与登记表 | 新增文件扫描类门时 |
| `references/bazi_transient_read.md` | 惰性遍历裸读（739 批）：门偶发崩的已知类，见 `VANISHED` NOTE | 门偶发报 `FileNotFoundError` 时 |
| `references/bazi_verdict_order.md` | 结论句出口（738 批）：读“通过”前先看它有没有守卫 | 怀疑门绿得可疑时 |
| `references/bazi_dim_applicable.md` | 维度尺子长度（737 批）：某维适用例数缩小／变多都会被拦 | 见 `[7]` 维度判红时 |
| `references/bazi_denominator_sync.md` | 分母三方对账（736 批）：读 `[7]` 的 `n=` 有疑问时看它 | 见 `[7]` 分母判红时 |
| `references/bazi_baseline_override.md` | 覆盖文件 `check_baseline.json` 只准抬（735 批）：写低值会被 `SystemExit` 拦下 | 见 `check_baseline.json` 或 `--raise` 时 |
| `references/bazi_floor_ratchet.md` | 下限只准前进（734 批）：改小即红、改大要同批更新快照 | 动 `BASELINE`／`DIM_HITS`／`FLOOR_*` 时 |
| `references/bazi_dim_floor.md` | 维度下限覆盖（733 批）：新增维度有适用例就必须登记下限，否则门会抓 | 动 `DIM_HITS`／扩样时 |
| `references/bazi_fast_promise.md` | `--fast` 时 `[7]` 未生效、`--raise` 拒绝登记（732 批实测） | 用 `--fast` 或 `--raise` 时 |
| `references/bazi_baseline_numbers.md` | 基线注释的 n 与 `BASELINE_N` 同值（731 批）：改基线时同批改注释 | 动 `BASELINE`／扩样时 |
| `references/bazi_bridge_untracked_ledger.md` | 未入库清单（730 批）：git 不可用时本门返回 2，别当成绿 | 看 `KNOWN_UNTRACKED` 或问“红了多少条”时 |
| `references/bazi_liuyao_guard_parity.md` | 六爻门无崩栈兜底（729 批实测）：别把八字侧的兜底当成两科通用 | 以为“两科同款门”时 |
| `references/bazi_premain_guard.md` | 导入期崩点（728 批）：门起不来时先看处方，退出码不代表校验结果 | 门报「门禁自身起不来」时 |
| `references/bazi_crash_chain.md` | 崩栈链每步都留痕（727 批）：改 `_crash_dump` 前必读，不许新增 `except …: pass` | 动崩栈留存逻辑时 |
| `references/bazi_generated_source.md` | 改 `core/`／`dev_tools` 共享件前先查真源：产物手改会被 `[35]`／`[37]` 判红 | 想改共享门或内核模块时 |
| `references/bazi_generated_notice.md` | 动 `data/cases/bazi_cases.json` 前先看：它是生成物，手改会被覆盖 | 想改回归用例时 |
| `references/bazi_runtime_ignored.md` | 运行期文件必须被 `.gitignore` 覆盖（改锚定写法会造脏文件） | 动 `.gitignore` 或新增运行期目录时 |
| `references/bazi_runtime_reader_audit.md` | 只写不读的运行期件必须登记并写理由 | 新增运行期文件或怀疑某件没人读时 |
| `references/bazi_runtime_path_ast.md` | 运行期路径拼法用 AST 判；同名文件不许挂两个目录 | 想新增运行期文件时 |
| `references/bazi_runtime_prefix.md` | 写 `bazi/scratch/…` 会成死链，一律写 `scratch/…` | 想在文档里点名运行期文件时 |
| `references/bazi_runtime_dir_refs.md` | 文档里写 `scratch/`／`logs/` 路径前先看这张表：死链门不管这些路径 | 想在文档里举例运行期文件时 |
| `references/bazi_crash_survival.md` | 崩栈同时落 `scratch/`、临时目录与 `logs/check_crash.log`（有界追加） | 清过 scratch／要看历史崩栈时 |
| `references/bazi_run_log_identity.md` | 日志首行 `# run pid=`、崩栈首行 `# crash pid=`，两者 pid 必须一致 | 看到可疑日志／崩栈时 |
| `references/bazi_cache_derivation.md` | `data/cache/` 可删可坏，门会重算覆盖（712 批实证） | 想清缓存或怀疑分数异常时 |
| `references/bazi_selftest_fixture_site.md` | 别同时起两个 `check.py`（711 批实证会双双假红） | 想并行跑门禁时 |
| `references/bazi_scratch_dependency.md` | 读 `scratch/` 必须写清谁写的（710 批）：写点相对路径、读点绝对路径，靠门绑住 | 想清 scratch 或改输出路径时 |
| `references/bazi_timeout_basis.md` | 门里任一步超时会让整门 traceback 崩（706 批取证）：读崩栈时先看是不是超时 | 门报 traceback 时 |
| `references/bazi_cwd_basis.md` | 起子进程用相对路径必须锚 `cwd=`（705 批）：否则从哪个目录跑就指哪儿 | 写新门／新脚本调子进程时 |
| `references/bazi_flag_registration.md` | 「给某脚本传某旗标」必须该脚本真注册（703 批）：否则 rc=2 静默失效 | 加新门／加 CI 步骤时 |
| `references/bazi_selftest_liuyao_run.md` | 「带 --selftest」指真注册（702 批）：只转调给别人不算 | 统计自证面时 |
| `references/bazi_selftest_two_disc.md` | 「某个 0」要带理由（701 批）：六爻 tests 无自证是分工不是缺失 | 看见一科某侧为 0 时 |
| `references/bazi_selftest_face.md` | 门的负例自证怎么算数（700 批）：`--selftest` 必须有非零退出路径 | 新写一份测试时 |
| `references/bazi_regression_case_json.md` | 机械回归用例文件是生成物（699 批）：别手改，改 `REGRESSION` 常量 | 有人要改 `bazi_cases.json` 时 |
| `references/bazi_cross_disc_reverse.md` | 跨科引用的四种形态（698 批）：无／读／执行／写，各要什么标注 | 判「这算不算跨科写」时 |
| `references/bazi_governance_map.md` | 治理档位与是否被执行（697 批）：表说执行就得真引用 | 查这个 dev_tools 会不会被跑 时 |
| `references/bazi_shim_face.md` | 评测实现的落点（696 批）：评测实现只在 `eval/evaluate.py` | 查「评测器在哪、`scripts/` 里有没有」时 |
| `references/bazi_doc_commands.md` | 文档命令的判据（695 批）：写了 `--flag` 就得在脚本里注册过 | 抄命令前不确定参数名时 |
| `references/bazi_coverage_floor.md` | 克隆态的实验结论（694 批）：`check.py` 绿不代表它看见了全部文档与测试 | 查「克隆上为什么全绿」时 |
| `references/bazi_ci_surface.md` | CI 的顺序与断点（693 批）：书源对齐门早于 pytest，先炸的决定你看到什么 | 查「CI 为什么在 pytest 之前就红」时 |
| `references/bazi_bridge_track.md` | 桥接名单的入库口径（692 批）：新增测试必须入库，否则克隆上 `pytest` 必红 | 问「新测试要不要提交」「CI 为什么红」时 |
| `references/bazi_data_tracking.md` | `data/` 的入库口径（691 批）：什么该进版本库、什么该被忽略 | 问「这份数据要不要提交」「data 下能不能随便 ignore」时 |
| `references/bazi_rules_readonly.md` | `data/rules/` 的机器判据（690 批）：真源入库、谁能写、同步方向 | 问「规则表能不能改／谁来改」时 |
| `references/bazi_write_sites.md` | 写入点总表（689 批）：谁往哪个桶写、留存区写方名单 | 问「这份产物由谁生成」「新脚本该往哪儿写」时 |
| `references/bazi_runtime_dirs.md` | 运行期输出区的机器判据（688 批）：产物落哪儿、文档可不可以引用 | 问「报告／日志该写哪儿」时 |
| `references/bazi_doc_placement.md` | 文档归属判据（687 批）：新文档该进 docs 还是 references | 问「这份文档放哪儿」时 |
| `references/bazi_docs_artifacts.md` | `docs/` 的机器判据（686 批）：留存区／忽略区／工作区的边界 | 问「这份产物该放哪儿」时 |
| `references/bazi_scratch_ledger.md` | `scratch/` 的机器判据（685 批）：写方登记表＋读方兜底＋零入边 | 问「scratch 能不能删」「往 scratch 落文件要不要登记」时 |
| `references/bazi_cross_disc.md` | 零耦合的机器判据（684 批）：跨科写／路径注入／只读标注 | 问「两科能不能互相引用」「跨科只读要怎么标」时 |
| `references/bazi_cache_artifacts.md` | `data/cache/` 口径（683 批）：生成物「清掉即重生」的机械判据 | 问「data/cache 能不能删」「缺件为什么报 FileNotFoundError」时 |
| `references/bazi_entry_docs.md` | 入口文档与机器口径对账（676 批）：文档里的 n／总分／命令必须与机器常量同值 | 问「README 说的 100.0% 和门打印的是不是同一个数」时 |
| `references/bazi_refs_firstscreen.md` | references 首屏自证（675 批）：每份文档首屏须能判断用途或真源 | 问「这份文档和我手上的问题什么关系」时先读它首屏 |
| `references/bazi_golden_baseline.md` | 金标基线（674 批）：两枚指纹是什么、谁写谁读、漂移纪律 | 问「100.0% 是跟谁比的」「改了断语要不要重算 digest」时 |
| `references/bazi_devtools_edges.md` | dev_tools 依赖台账（673 批）：门与门零 import、允许边恰 13 条、无环 | 问「两个门有没有耦合」「流水线谁建谁复核」时 |
| `references/bazi_scripts_entrypoints.md` | scripts 入边台账（672 批）：哪个模块真被用、哪个只剩壳 | 问「这个 scripts 文件还有用吗」时先查这张账 |
| `references/bazi_rules_consumption.md` | data/rules 消费台账（671 批）：哪张表被生产读、哪张只是测试夹具 | 问「改这张 rules 表会不会动报告」时先查这张账 |
| `references/bazi_references_index.md` | references 三向对账（670 批）：实存＝README＝SKILL 三向相等；漏登记＝文档写了没人能找到 | 问「某篇读法文档在哪」「新写文档要不要登记」时 |
| `references/bazi_chlog_window.md` | CHANGELOG 滑窗对账（669 批）：滑窗 15 条连续、与索引紧邻差 1、不相交；重复批号例外 {614,615} | 问「某批是不是滚丢了」「CHANGELOG 为什么只有 15 条」时 |
| `references/bazi_devkit_manifest.md` | devkit 分发一致性（668 批）：分发表 12 ＝ 实存 8 ＋ 变体 4；两科 24 组产物与真源 sha256 全同 | 问「devkit/shared 到底几个文件、两科副本有没有被手改」时 |
| `references/bazi_devtools_mount.md` | 门挂载台账（667 批）：`check_*.py` 全部至少被一处挂载（`check.py` 调用表或 `ci.yml` 直呼），只认非注释行的路径串；ci 直呼幽灵即红；小节缺号为跨科对表预留；六爻侧未挂载门只披露 | 问「某道门到底在不在 CI 里跑」、「check.py 的 [N] 号为什么跳号」时 |
| `references/bazi_bridge_inventory.md` | 测试清单一一对应（666 批）：`MAIN_STYLE_TESTS` ↔ 两科 tests 实存；实抓两例「收集到 0 个用例＝等于没跑」已补登记 | 问「某个测试到底进没进 CI」「tests 里有没有空转文件」时 |
| `references/bazi_case_shenfeng_ge.md` | 神峰「格名行＋命例行」锚（665 批）：BY001/BY002 两例三判全过；本书无标题结构（0 标题行），按线性排法取锚 | 问「神峰通考那两个例子出处对不对」时 |
| `references/bazi_case_anchor_census.md` | 锚族分区台账（664 批）：648 例十族齐账，一例不漏；无底本 9 例拆「在库待收 2／确不在库 7」 | 问「案例锚一共分几族、各多少」、「哪些例子没法回验」时 |
| `references/bazi_case_chapter_name.md` | 滴天髓章节锚（663 批）：41 例章名/序号/章区间三向一致，底本 63 章序号自洽 | 问「滴天髓案例的章节锚对不对」、核 ZC/ZE 例出处时 |
| `references/bazi_case_month_anchor.md` | 「论X·N月／三Y」锚（662 批）：52 例判日干/月支/季段三向一致，月段加强 45 例；冬月＝十一月子、腊月＝十二月丑 | 问「调候案例月份标得对不对」、核 MT 月式锚时 |
| `references/bazi_case_tiaohou_section.md` | 「论X（三Y）」锚（661 批）＝《穷通宝鉴》的「三春甲木」等 40 个季段；锚／书节／案例日干与月支三向一致（59/59），8 例季段错标已改 | 问「这例调候段位对不对」、核 MT 系列锚时 |
| `references/bazi_case_corpus_line_anchor.md` | 案例库第四族指针（660 批）：`语料行 N`／`（行 N）` 36 例是 **wikitext 行号**（不是 dz 行号，8 例可证）；同一族内 ZE 指断语行、DT 指四柱块起点（引文在 +18 行）、穷通宝鉴指月份标题行 | 问「案例那个行号是哪份文件的行」、核案例 locator 时 |
| `references/bazi_nayin_alias_policy.md` | 纳音别名与性质名口径（659 批）：`己丑` 别名此前写作「为天将之火」（带系词，违规）且 `戊子`／`己丑` 共有的「神龙之火」漏抽；`别称` 字段叙述层不消费，故不进报告 | 问「纳音性质名怎么取名」、问某柱纳音是不是还另有别名时 |
| `references/bazi_case_book_field.md` | 案例 `book` 字段（658 批）：41 例有指针没书名已补齐（值须用登记键简体，繁体「闡」写进去等于没写）；`[41]` 读数不动属预期；新门锁「`book` ↔ 指针 ↔ 底本」同源 | 问「这例出自哪本书」、查案例书源是否错标时 |
| `references/bazi_location_semantics.md` | `location` 指哪一行（657 批，自我更正）：`location` 与 `provenance.line` 同指案例块起点（四柱行），断语在其后 9–10 行（隔大运）；654 批按 ±2 窗口误挪了 19 例，657 已全部恢复并把判据改为「两处完全相同 ＋ 引文在其后 0–12 行内」 | 问「案例引文怎么定位」、怀疑案例行号时 |
| `references/bazi_chapter_anchor.md` | 案例库第三族指针（656 批）：36 例只写「第NN章 论X」，按标题序位核 36／36 通过；底本《子平真诠评注》自带编号在「论伤官」处跳号（实排第 41、标号四十二），故判据用序位不用标号，两处瑕疵已钉成断言 | 问「这例出自子平真诠哪一章」、核对章号时 |
| `references/bazi_table_anchor.md` | 案例库两族指针（655 批）：带底本名的 57 例之外，另有 174 例只写「表 L<n>」——实证确认它指《穷通宝鉴》wikitext 的 wikitable 起点行，表块内可复原四柱，现由 `case_table_anchor_test.py` 兜住 | 问「案例的四柱取自哪张书表」、核对穷通宝鉴命例时 |
| `references/bazi_case_location_anchor.md` | 案例库行号锚（654 批）：53 例带「底本名 + 行号」的案例里 19 例行号指偏 9–10 行（引文本身没错），已按底本唯一出现行改回；此类指针此前无门，现由 `case_location_anchor_test.py` 兜住 | 问「案例引文能不能指回原文」、查某例书证位置时 |
| `references/bazi_from_type_label.md` | 真假从为什么判不准（653 批）：书正文对 ZC014 只说「格取从杀」，真/假从的标签是**章位**给的（假从章），不是四柱特征；ZC003 与 ZC014 特征相同却一真一假；四条候选规则都要带崩 3～8 例，现行 14/15 已最优，故不修 | 问「真假从怎么判」「为什么有一例总不对」时 |
| `references/bazi_weight_carrying_surface.md` | 评分权重与承载面（652 批）：8 维权重是例内的、跨例等权；tune 61 例里四柱/十神/藏干/从格各只有 1 例、整块分数几乎是调候一维；holdout 唯一非满分例 ZC014 98.08%，例均 99.9931 被四舍五入显示 100.0；行运 12 分 0 例适用 | 被问「100% 到底考了多少例」「权重怎么分」时，先答这条 |
| `references/bazi_tiaohou_gaps.md` | 调候空格（651 批）：120 格里 10 格主辅引文全空、内核表也查不到（卯甲·巳己·巳辛·午丁·午己·未己·亥丙·子丁·子戊·丑戊）；书上其实有内容，分两类成因——5 格有逐月句只是抽取没落、5 格只有季段总论（三夏己土／十一二月）须「以总论代月」；评分落这 10 格的 4 例双端皆空，属覆盖缺口非错分 | 问「调候为什么有些日干月支查不到」「调候表全不全」时 |
| `references/bazi_dayun_dual_break.md` | 行运维度为什么不评分（650 批）：12 例语料不在评分装载里、期望写在嵌套 `expected.dayun.排法` 而评分器读顶层 `dayun_direction`、引擎词汇是 forward/backward 而书文是顺行/逆行；归一后 12/12 全中恰恰说明它是定义式（接上＝白送 8 分，不是验证）；起运 0 例带岁数 | 问「行运为什么不进评分」「行运顺逆准不准」时 |
| `references/bazi_yin_cai_tuiwei.md` | 印逢财退位（649 批）：648 的几何判据补不了 PBC002，因为缺的是**财克印**这层关系；本条把关系读出来（`strength.pattern_yin_cai`：印透／财透／同透／退位），PBC002 关系成立、但书的「格成伤官」推不出来，只摆分歧；56 例里 8 例同透；不改格名、不进评分 | 问「书说印被财夺，引擎认不认」、问为什么几何判据补不全时 |
| `references/bazi_pattern_policy_shadow.md` | 按书改格名到底能补回几例（648 批）：影子对照 7 例书证——现行 2／7、会支优先 4／7、透干优先 3／7、两者叠加 5／7、**书则版（局神非比劫才化）6／7**；全库 56 例改动 2／12／12／10 例，即最保守口径也要动 10 例无书证的推断 | 问「按书改格名值不值」、问会支／透干各自补几例时 |
| `references/bazi_pattern_book_cases.md` | 书明说格名的 7 个盘（646 批立、647 扩）：见证集 `data/rules/pattern_book_cases.json` 收了 7 例「书上明说了该造之格」的实例，引擎同名 1／2、同类 2／7；**不进评分**，只用来量「引擎格名与书差在哪」 | 问「书说该是财格，引擎怎么判成伤官」、想量格名判据的差距时 |
| `references/bazi_pattern_expect_fillable.md` | 案例库里到底有几例书说了格（645 批）：56 例有全四柱，原文出现格名词只有 14 例，其中**真为该造定格的可填者 4 例**，其余是从格通道／评价词／章节通例；结论是「补格名期望＝没料可填」，要验证得另取书例新增案例 | 被问「能不能用现有案例验证格名改动」、想补 expected.pattern 时 |
| `references/bazi_jian_ge_dingge.md` | 一个盘会不会有两个格（644 批）：`strength.pattern_jian_ge` 报正格（本气之格）与兼格（他神之格），**格名不合并**；书例辛生寅月＝正财格＋兼正官格，全库 56 例有 13 例带兼格 | 问「除了正格还有没有兼格」、两个十神都透时怎么记 |
| `references/bazi_hui_zhi_gaige.md` | 支成三合／三会时格会不会变（643 批）：`strength.pattern_hui_zhi` 报成局、局十神与候选格，与现行格并列；**只登记不改格名**，全库 56 例成局 6 例、2 例与现行格不一致 | 问「支全都成局了，格还是原格吗」、想知道三合三会对格名的影响 |
| `references/bazi_tou_gan_dingge.md` | 月令本气不透时书取谁为格（642 批）：引擎现在给出 `strength.pattern_tou_gan`——本气透没透、同字透出了哪个藏干、按书该是什么格，与现行格并列对比；**只登记不改格名**，全库 56 例有 12 例两者不一致 | 问「月令本气没透，格该怎么定」、想知道引擎格名与书判据差在哪 |
| `references/bazi_single_source_regression_lock.md` | 三次单源化改动怎么一起守住（641 批） | 担心守卫被摘/断言恒真时 |
| `references/bazi_dts_shigan_single_copy.md` | 同一段文字存三份时怎么收成一份（640 批） | 要删数据副本时 |
| `references/bazi_summary_projection_registry.md` | 摘要里哪些数是抄的、哪些是算的（639 批） | 想改 `chart_summary` 任一项时 |
| `references/bazi_ming_shen_gong_single_source.md` | 改层界四步怎么走、零行为变更怎么取证（638 批） | 要删或并一个输出键时 |
| `references/bazi_single_source_candidates.md` | 同一信息存了几份、删哪份（637 批） | 问「这个字段能不能删」 |
| `references/bazi_report_layer_audit.md` | 哪些字段算了但报告里看不到（636 批） | 问「这个数为什么报告里没有」 |
| `references/bazi_dts_shigan_copy.md` | 天干十诗存了几份、与另一版差在哪（635 批） | 问「滴天髓数据是不是唯一真源」 |
| `references/bazi_xingyun_ganqudao.md` | 行运只看支、干那半边怎么丢的（634 批） | 问「运干到底有没有参与裁决」 |
| `references/bazi_kaodian_impl_map.md` | 每个考点由哪个函数算、`dayun` 哪条分支是死的（633 批） | 问「这个考点到底有没有在测」 |
| `references/bazi_kaodian_ledger.md` | 评测集里各考点各几例、哪些不计分（632 批） | 问「这个判据有多少案例在测」 |
| `references/bazi_case_carry_audit.md` | 案例库到底能测到哪些判读（631 批） | 问「这个判据有没有被案例覆盖」 |
| `references/bazi_tiangan_texi.md` | 十天干各自的脾气（630 批） | 问「丙火是不是克庚金」「庚为什么反而怕乙」 |
| `references/bazi_yincheng_debai.md` | 格是先成后败还是本来就败（629 批） | 问「这盘看着成格，怎么会破」 |
| `references/bazi_geju_gaodi.md` | 这个格是高是低、有没有力（628 批） | 问「同样是成格，为什么高低差这么远」 |
| `references/bazi_chunza_youqing.md` | 用神清不清、格高不高（627 批） | 问「同样是破格，为什么差别很大」「相神是什么」 |
| `references/bazi_dingge_bianhua.md` | 月令本气以外的十神会不会改格（626 批） | 问「这盘到底算什么格」「透出的十神算不算格」 |
| `references/bazi_xingyun_chengbian.md` | 行运能不能成格变格（625 批） | 问「大运会改变格局吗」「运干透十神算不算变格」 |
| `references/bazi_sanhe_shensha_source.md` | 三合局三煞取值与取柱（624 批） | 问「驿马／桃花／华盖怎么起」「神煞按年支还是日支」 |
| `references/bazi_yangren_source.md` | 羊刃只五阳还是一并阴干（623 批） | 问「羊刃怎么起」「阴干有没有刃」「飞刃是什么」 |
| `references/bazi_wenchang_source.md` | 文昌贵人一煞三源与 registry 登记密度不均（622 批） | 问「文昌贵人怎么起」「同一个神煞书里有几套说法」「神煞出处登记在哪」 |
| `references/bazi_yongshen_arbitration.md` | 用神三套口径与仲裁层名实不符（621 批）：名为「调候 vs 格局」实比「调候 vs 扶抑」；佐神在分歧分支缺席 | 问「喜用和格局哪个算数」「调候和格局冲突怎么处理」「为什么同一盘又说印是忌又说印是喜」 |
| `references/bazi_useful_gods_source.md` | 扶抑用神三档固定组与其书证缺口（620 批）：书骨架有据但限缩与否定未实现；从格层判「真从·从旺」的盘仍给相反喜忌 | 问「喜用神怎么来的」「为什么从旺格还喜官杀财」「中和档有书吗」 |
| `references/bazi_ji_table_source.md` | 忌神表逐格对书（619 批）：书源L140 八分句每句自带条件，`ji` 却是单值集合 ⇒ 四格漏「煞」支、月刃格两项书里没有；两盘实证书判败而引擎判成 | 问某格到底忌什么、问「透煞为什么还判成格」、问月刃格忌食伤财的出处 |
| `references/bazi_sha_ren_source.md` | 煞刃格写死特判与书方向相反（618 批）：引擎「偏官＋阳刃＋印 ⇒ 破格」且在成条件之前；书四处说印是喜／护（反喜财印、重印以护之、或是印护＋命例）、败因是「逢食」⇒ 败因被从食换成印；支持它的唯一案例 ZP031 引文在底本最长连续仅 6 字、靠豁免册在册 | 问为什么偏官格见阳刃又见印就判破格、问这个煞刃盘书上到底怎么断 |
| `references/bazi_strength_weight.md` | 强弱层的权重盘点（617 批）：书只有「衰旺之真机」一句总纲，引擎是打分——六组权重/阈值全部零书证（无引注、无 provenance），唯一自标 engineering_mapping 的正是 +2.0 会局加分；实证同一盘 +2.0 时偏旺 2.55、归零即中和 0.55 ⇒ 档位（及用神）由一分没有出处的加分决定 | 问身强身弱是怎么算出来的、为什么这个盘会被判偏旺、这些权重书上有吗 |
| `references/bazi_dingge_source.md` | 定格层：透干改取与会支并用（616 批）：格名只由「月支本气藏干十神查表」得出，无透干/会支/兼格路径；书却按透出之神与会局改取（甲日辰月三透、申子会局的原例），实证会局盘被按错格判破格 | 问格局名是怎么定出来的、为什么月令本气不透还按那个格论、会局了为什么不改格 |
| `references/bazi_jiu_condition_source.md` | 救应层的三种手段与死路径（615 批）：书给透神／合去／会合解冲三条路，引擎只做透神＋三处写死特判，会合整条路 0 命中；`jiu ⊆ cheng` 使七格的通用救应分支恒不执行（只有印格两格与月刃格走得到），走到了也只看「救应神在不在」——月刃盘判救应成格而书因无官煞判败 | 问「书里的合煞、会合解冲引擎做了吗」、问为什么月刃格无官煞还说救应成格 |
| `references/bazi_pattern_jiu_layer.md` | 格局救应的书证：十格 `jiu` 哪些对得上源L146、伤官格两书互斥（子平救财／通会救印，引擎取通会侧）；伤官格所挂的《渊海子平》引注**零消费、不进报告**（611 批更正：那句属 `ji` 层例外，非救应证据） | 问格局的救应出自哪本书、伤官格该用财还是用印 |
| `references/bazi_yangren_ji_source.md` | 月刃格忌神收口＋缺失型败条件缺口（611 批）：财＝论阳刃章源L574「更若阳刃用财，格所不喜」、食伤＝源L564／L576，**仍不在源L140 败段**；书里两神都是**条件性**忌（源L570／L578／L574），引擎抹成常忌；更硬的缺口是源L140「阳刃无官煞，刃格败也」为**缺失型**败条件，而引擎只认「忌神透」⇒ 无官杀的月刃盘真跑判「成格」、用神却仍列官杀（反向断言，修好即红）；另更正伤官格引注层位与诗诀五句按五行分列 | 问月刃格忌食伤财是哪本书哪一行、为什么无官杀的阳刃盘引擎还说成格、伤官格那句书证到底算什么 |
| `references/bazi_shangguan_ji_source.md` | 伤官格败因三条与「非金水」条件（613 批）：源L140 那格是**三条败因**，第①条「伤官**非金水**而见官」自带条件；引擎规则表只有 cheng／ji／jiu 三键、值全裸十神类名 ⇒ **没有写条件的位置**，金水伤官见官（书与诗诀都说不忌）照样判破格；第②③条（生财带煞／佩印而伤轻身旺）在 cheng-first 顺序下**不可达**；另登记死常量 `SHANGGUAN_CHENG_WITH_GUANSHA` 零消费 | 问伤官见官什么时候算败、金水伤官为什么该见官、为什么引擎把「伤官生财带煞」判成格 |
| `references/bazi_gate_visibility.md` | 门可见性补强（602 批）：书证门自己有三个洞——① **附底本只认 `.dz.txt`**，本仓 5 份 provenance 指向 `.wikitext.txt`（《滴天髓》《滴天髓闡微》《穷通宝鉴》《神峰通考》《渊海子平》wikitext 版）**永远无法被声明**；② **书名→底本靠「provenance 文件名改后缀」推**，对上述 5 份**一律推错**（推出的名字在盘上不存在）⇒ 声明了也绑不上；③ **引文含「……」永远比不出来**（归一化保留省略号，而比对是整串包含）——文档里「长句只取两头」的常规写法全部落盲区。三处补上后：全仓可验 **491→500**、逐字命中 **500/500、判红 0**、**跨书锚点 8→0**、**真欠账 3→0**；连带清掉四份文档的旧欠账（其中《千里命稿》L2465 的 8 对／4 对明文因**折行排版从未被验过**，本批首次真核通过）。改门自带三条变异自证（退回任一处即红），**只改八字侧变体**（六爻侧是另一套实现，未动，零耦合照旧） |

## 另两条铁律（操作版；全文见仓库根 `AGENTS.md` §一）

- **铁律二（案例库物理隔离）**：`data/cases/` 的命例只供评测层与用户明确要求的
  事后校验使用；解读交付前禁止打开案例库、提及命例编号、以命例类比佐证。
- **铁律三（口径诚实）**：本仓库分数一律是**古籍案例对齐分**（引擎与古书案例要点的
  吻合度），**不是现实命中率**；不得出现「预测准确率 X%」，报数必带集合名 + n +
  是否未参与调参；凶象用「偏向/有…信号/结构上」，不用「注定/一定」。
  完整读数与限制见 `README.md` 与 `docs/EVAL-PLAN.md`。
