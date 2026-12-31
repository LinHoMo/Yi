# 八字流派／异说注册面（第七百九十四批）

> 本篇是 `bazi/data/rules/divergences.json` 与 `bazi/data/rules/schools.json` 的人读说明：
> 分类原则、四类 `kind` 判据、默认口径、未决项，以及与既有 references／`rule_registry.json`
> 的指向关系。机器回验见 `tests/divergence_registry_test.py`（原生 pytest，只读不写盘；经分科子进程收集，未进 bridge 主式名单）。
>
> **边界**：本注册面只登记分歧与口径选择，**不产出吉凶断语**；登记为 `registered` 的备选
> 流派口径不能选用。专题研究口径只在已覆盖的条件内给出判断。

## 一、与既有真源的指向关系

| 层 | 文件 | 职责 |
|---|---|---|
| 规则真源 | `bazi/data/rules/rule_registry.json` | 每条规则的 `source.book / locator / quote_in_data / applicability / evaluation`；默认口径「调候取谁、格局取谁、神煞取谁」以它的 `source.book` 为准 |
| 异说注册面 | `bazi/data/rules/divergences.json` | 一条分歧一个 canonical ID：`kind / status / engine_choice / affected_fields / evidence` |
| 口径注册面 | `bazi/data/rules/schools.json` | 一个口径（profile）一组 `decisions`，把分歧选边落到具体 `choice` |
| 书证篇目 | `bazi/references/bazi_*.md` 各篇 | 逐条异说的书证与来龙去脉；注册面 `evidence.ref` 指回具体 `#Lnn` 行 |
| 待裁清单 | `bazi/references/bazi_open_conflicts_for_decision.md` | BC001–BC017「书说 A 引擎做 B」分叉；注册面用 `external_ref` 指回 BC 编号 |

注册面**不复制** references 正文，不另立第二套书证；`evidence.anchor` 是 ≤30 字、必须真实出现在
所指行上的回指锚点，整段引文仍留在原 references 篇。

## 二、四类 `kind` 判据

| kind | 判据 | 不算什么 |
|---|---|---|
| `school_dispute` | 两派／两书确有独立的起法、取法、判据或吉凶方向差异，按一面落盘即须说明另一面 | 不是同一规则的异名，也不是底本刻本差异 |
| `version_variance` | 不同底本／刻本／注本内容不同（如逐月句与季段总论、原著与注本两条条件），但并非立场对立的流派 | 不是独立起法系统 |
| `source_corruption` | 底本讹字、脱文、异体字；是文本问题，规则本身无分歧 | 不是规则分歧，不据此改盘 |
| `wording_variance` | 同一规则的不同表述、异名、名相标注差异；结构／判据相同，只是叫法或归类不同 | 不是实质判据差异 |
| `unclassified` | 真不确定：暂不归入上述四类；仅允许 `status:"open"` 且 `needs_review:true` | 不允许为凑四类硬塞 |

## 三、`status` 判据

| status | 含义 |
|---|---|
| `settled_by_source` | 书证可定，引擎按书证实现 |
| `settled_by_engine` | 引擎已定且测试钉死，书证另一侧作异说登记 |
| `frozen_by_user` | 已由 owner 明确冻结，不再重开 |
| `open` | 未决／待裁；不选边，部分条目引擎有现行落地分支但未裁部分保留开放 |
| `registered_not_implemented` | 已登记、当前引擎未实现 |

## 四、默认口径（`bazi.profile.engine_default`）

唯一默认口径，`is_default:true`、`status:implemented`。各维取书逐项照 `rule_registry.json`
实际 `source.book` 登记，不笼统写「综合古籍」：

- **调候**：《穷通宝鉴》（月支 × 日干查表）
- **格局成败**：《子平真诠》（论用神成败救应、相神紧要）
- **从格**：《滴天髓》（任铁樵注；从化／从象／假从）
- **大运起法**：《神峰通考》（机制同《渊海子平》通行口径）
- **神煞**：《五行精纪》《三命通会》《命理探源》；《神峰通考》驳说并存登记，只安星、不批吉凶
- **行运引动**：《神峰通考》《渊海子平》《千里命稿》《三命通会》

注册状态以口径表为准。其他口径包括`bazi.profile.qianli_minggao`（《千里命稿》）、
`bazi.profile.yuanhai_ziping`（《渊海子平》禄前一位说）、`bazi.profile.sanming_tonghui`
（《三命通会》断语一路）、`bazi.profile.shenfeng_tongkao`（《神峰通考》驳煞一路）。

## 五、逐条归类理由（26 条）

| ID | kind | status | 引擎实现 | 归类理由与书证位置 |
|---|---|---|---|---|
| `bazi.changsheng.huotu_vs_shuitu` | school_dispute | settled_by_engine | 已实现 | 火土同宫／水土同宫是土行十二位归属的两派起法，判据不同；书证 `bazi_changsheng_liangpai.md#L17` |
| `bazi.yangren.yin_stem_schools` | school_dispute | settled_by_engine | 已实现 | 阴干是否取刃有三派独立取法；书证 `bazi_shensha_ganxi.md#L44`、`#L36` |
| `bazi.tianyi.yuezhi_qian_vs_yiyin` | school_dispute | settled_by_engine | 已实现 | 月支前一位（子平）与月支＋3（《易隐》卜筮/星命）是两套起法系统；书证 `bazi_shensha_luopan.md#L68` |
| `bazi.guchen_guasu.shenfeng_yimen` | version_variance | settled_by_engine | 已实现 | 同规则口诀异文（申酉戌孤取亥 vs 通考口诀「丑」），非独立起法；书证 `bazi_shensha_fangju.md#L52` |
| `bazi.sanxing.mingnao_duidiao` | wording_variance | settled_by_engine | 已实现 | 刑对完全相同，仅无恩／恃势名号对调，名相之争；书证 `bazi_sanxing.md#L66` |
| `bazi.sanhui.term_four_senses` | wording_variance | open | 表值已实现 | 「三会」同词四义，属术语归属差异；三支全见判据已定，名实错位与 basis 误引留待措辞专项；书证 `bazi_sanhui.md#L147` |
| `bazi.tianke_dichong.jixiang_opposite` | school_dispute | settled_by_engine | 已实现（只标结构） | 两书吉凶方向相反（最凶 vs 贵格，差别在纳音与救应）；书证 `bazi_tianke_dichong.md#L51`、`#L185` |
| `bazi.tianchong_diji.term_four_senses` | wording_variance | open | 未实现 | 同形异义术语四义；引擎不消费该词，渊海列举未明指何义不代填；书证 `bazi_tianke_dichong.md#L189` |
| `bazi.huage.zhenhua_two_editions` | version_variance | settled_by_engine | 已实现 | 《滴天髓》原著与阐微任注两条真化条件，注层底本差异；引擎取原著侧，两侧不混拼；书证 `bazi_congge_huage.md#L178`、`#L180` |
| `bazi.nayin.alias_policy` | wording_variance | settled_by_engine | 已实现 | 别称是异名表述层；别称字段叙述层不消费；书证 `bazi_nayin_alias_policy.md#L28`（BC009） |
| `bazi.yongshen.arbitration_tiaohou_fuyi` | school_dispute | settled_by_engine | 已实现 | 调候／扶抑／格局三套用神口径优先级分歧；仲裁只比调候 vs 扶抑；书证 `bazi_yongshen_arbitration.md#L13`（BC006） |
| `bazi.pattern.yueren_condition_taboo` | school_dispute | open | 部分实现 | 书里财／食伤是条件性忌，引擎落常忌；缺失型败条件已 active，条件性忌谓词未消费（BC001） |
| `bazi.pattern.sharen_yin_huasha` | school_dispute | settled_by_engine | 已实现 | 印在煞刃格是护是化，条件边界已改（BC002） |
| `bazi.pattern.shangguan_ji_tiaojian` | school_dispute | open | 部分实现 | 三条败因第①条非金水条件 active，②③条 cheng-first 下不可达（BC003） |
| `bazi.pattern.cheng_tiaojian_fuliu` | school_dispute | open | 部分实现 | 书八格成句十二处附加条件，引擎只查十神透没透；12 条全 registered（BC004） |
| `bazi.pattern.jiuying_huishe` | school_dispute | open | 部分实现 | 透神救应路径已解，合去／会合整条路未命中（BC005） |
| `bazi.congge.congwang_congqiang_xiji` | school_dispute | settled_by_engine | 已实现 | 真从盘喜忌应顺其势，原引擎相反喜忌已修（BC007） |
| `bazi.tiaohou.kongge_season_fill` | version_variance | settled_by_source | 已实现 | 逐月句缺文按季段总论补入，属覆盖表述差异（BC008） |
| `bazi.pattern.ming_kou_jing` | wording_variance | frozen_by_user | 已实现 | 格名口径名相问题；owner 维持不以书改格名（BC010） |
| `bazi.pattern.chengbai_three_tier` | wording_variance | frozen_by_user | 已实现 | 成败三档是标签归类口径，评分二分类不动（BC012） |
| `bazi.congge.congsha_threshold` | school_dispute | settled_by_engine | 已实现 | 比劫透干但无根仍不排除从煞，阈值判据已修（BC013） |
| `bazi.source.wujia_corruption` | source_corruption | open | 未实现 | 底本「戊甲」非合法日柱，通行本作「戊申」；文本讹字，按书载值为基准不覆写，入册待 schema 变更（BC014） |
| `bazi.pattern.chengbai_level_boundary` | school_dispute | frozen_by_user | 已实现 | 结构成败与富贵层次是两个维度，层次不入对齐分（BC015） |
| `bazi.pattern.sfc_guijie_gap` | school_dispute | open | 部分实现 | 比劫合杀救应已落地；条件忌与「只登记不改」待 owner 裁（BC016） |
| `bazi.pattern.smt001_buge` | school_dispute | open | 未实现 | 带盘「不成格」例只登记证据、不入评分；补识别为将来项（BC017） |
| `bazi.shensha.boshi_rejection` | school_dispute | settled_by_engine | 已实现 | 立说诸书与《神峰通考》驳说并存；引擎只安星不批吉凶，驳说如实登记；书证 `rule_registry.json#L114` |

## 六、未决项与排除项

- **`unclassified`：0 条。** 本批每条都能归入四类之一；拿不准的才留 `open` ＋ `needs_review`。
- **仍 `open` 的条目**：`sanhui.term_four_senses`（名实专项）、`tianchong_diji.term_four_senses`
  （词义归属）、`pattern.yueren_condition_taboo`、`pattern.shangguan_ji_tiaojian`、
  `pattern.cheng_tiaojian_fuliu`、`pattern.jiuying_huishe`、`source.wujia_corruption`、
  `pattern.sfc_guijie_gap`、`pattern.smt001_buge`。未裁前不改引擎判据，不写私有分支凑过例。
- **排除在本注册面之外**：BC011 是评测面覆盖宽窄问题（候选清单见 `bazi_bc011_shortlist.md`），
  不是流派／版本／讹字／措辞分歧，不进 `divergences.json`。
- **`no_verbatim_source`：本批 0 条。** 每条登记都有可回指的锚点；若后续补入无书证条目，
  必须写 `evidence_status:"no_verbatim_source"` ＋ `no_source_reason`，不得编引文。

## 七、机器回验

`tests/divergence_registry_test.py` 断言：JSON 可解析且 `count` 一致；canonical ID 唯一、
前缀 `bazi.`、无跨科引用；别名归一化后不冲突、可解析；`kind/status/evidence_status` 合法；
书证 `#Lnn` 真读文件且锚点在行；`affected_fields` 为子进程实跑 chart→analyze 的真实顶层键；
默认口径唯一；`registered` 口径的 `decisions` 全部指向未实现分支。负例自证：重复 ID、悬空别名、
非法 kind、两条 `is_default`、跨科引用、书证锚点失配，六类均判红。

## 八、《千里命稿》专题研究

使用 bazi.profile.qianli_minggao 显式选择。implemented 表示程序能够执行，maturity 为 research 表示专题覆盖。读者可用同一次排盘分别核对月令、格局、取用和岁运。研究索引经复核后按规则编号提供书名、版本和章节定位。未经复核的条目只显示工程条件和局限。

- 月令按四立前十八日另取土旺。只给四柱且落在季末月，或时辰范围跨越分界时，保留待核。日干之外三干与四支本气合计七字，帮扶或克泄过半是项目暂定的数量条件，财另列。
- 先看季令、透干与年日时三支。失令、少助、三干无助而三支皆得气时取次强。当令、少克泄、三干皆助而三支皆在病死绝时取次弱。三干同向是从书例归纳的限制。印当令且过半、又见官杀时暂缓定档。再看季令与数量同向的最强或最弱，其他交叉条件保留未定。
- 月支为日干之禄时取建禄格，不再从月支其他藏干取八格。此处只核建禄的构成，尚未按建禄格另取用神。《千里命稿》底本第 1319 行列十干禄，第 1382 行排除禄刃，第 1798 行说明建禄格。末条的「丙戊日已月」据第 1319 行「丙戊见巳」按巳月处理。
- 见刃与月刃格分列。阴干按天干逆行查帝旺。甲卯、庚酉、壬子取月刃格。建禄、月刃以外，按本气透干优先，再查其他透出的月支藏干。排除比劫，多候选时保留力量与克合的复核要求。正官格列出已核的成破条件。从杀与丁壬化木只给候选和未决条件。
- 正官格按第 1540 行查月支所遇刑冲破害，并参考第 2476–2482 行对刑力的限制。寅巳、巳申、丑戌、戌未两支即查刑，申寅和未丑单列冲，另核子卯及辰午酉亥自刑。刑只作较轻的反证，月支仅与时支隔位相刑时作用更轻，不能单凭刑判破格。成格条件与刑并见时暂不定成败。此处不改其他口径的三刑判据。
- 扶抑与格局用神分别处理。普通身强喜抑，身弱喜扶。从杀或化木待辨时暂停取用。八格举例中的多、重暂按十神组在七字中数量单独最多处理，结果仅覆盖本次已提取的条件。
- 大运按年干与性别从月建顺逆排，女命方向依据该节两例。满三日折一年，余一日折一百二十天。十年运在第五年末切换干支侧重。对照流年时取立春年与运段交集，兼看年干年支与原局、大运的克合。无明确格局用神时仅列结构关系。

可用 1990 年 2 月 9 日 04:30 男命复核。日干乙，月支寅。默认口径按月令本气劫财取月刃格，专题口径见刃而另查月内透干，戊透取正财格。两者首运同为己卯，余日折算法会改变实际交运日期。
