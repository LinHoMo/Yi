# 八字 · 引用文档全量目录（R3 尾项迁入）

> **本文件是什么**：`bazi/README.md` 原先内联的 179 行 references 目录表，逐字迁到这里。
> 迁出理由：README 是**入口**（贡献者第一屏），不该承担逐份罗列 179 篇的职责——
> 与 `SKILL.md` 753 批的做法一致（调用者入口只指向索引，不列全量）。
>
> **真源链**：`references/bazi_doc_index.md`（10 簇主题索引，机器门 `doc_topic_index_test.py`）
> 管**按主题找**；本文件管**逐份查内容摘要**（含批次号与逐条要点）。
> 两份都不抄件数：以 `python bazi/tests/references_index_test.py` 的现场读数为准。
>
> **机器门**：`bazi/tests/references_index_test.py` 的判据 1 已改为
> 「README ∪ 本文件 ＝ references 实存」，本文件漏一行同样判红。

## 目录表（按文件名排序，与 README 原表同序）

| 文件 | 内容 |
|---|---|
| `docs/EVAL-PLAN.md` | 评分口径与维度定义（pillars / tiaohou / cong_ge / pattern 等） |
| `references/api_spec.md` | chart / analyze / narrate / render 四段契约 API |
| `references/bazi_yue_shi_ge.md` | 五虎遁 / 五鼠遁歌诀与引擎表对源 |
| `references/bazi_shishen_terminology.md` | 十神术语古今映射（古籍用字 ↔ 引擎用字） |
| `references/bazi_nayin_shiyi.md` | 纳音释义逐句（书源《命理探源》） |
| `references/bazi_ditian_sui.md` | 滴天髓要义补遗：体用、衰旺、八格取法、病药（逐字书源《滴天髓闡微》） |
| `references/sanming_tonghui.md` | 《三命通会》要义补遗：55 条「论…」条目导览＋纳音／神煞逐字断语（体例为整段散文，命例需人工读） |
| `references/judge_comparability.md` | **判准可比性矩阵**（570 批）：书载断语↔引擎字段逐类可比性判定（强弱档可比但量纲不同／吉凶断语与复合格名不可比）＋人工认定勘误 |
| `references/book_coverage.md` | **书源覆盖度可复算台账**（578 批）：24 份在盘底本按文件分列指针／案例归属，由 `dev_tools/book_coverage.py --write` 生成、`--reconcile` 守数字不漂移 |
| `references/bazi_ziping_zhenquan.md` | 《子平真诠评注》格局判据照录对账（578 批）：逐字条文、八格成败救应↔`PATTERN_CB_RULES` 逐格对账、15 条 basis 短语三态分类、36 例 ZP 行号回指 |
| `references/bazi_lingdian_buyi.md` | 零引底本体例判定与起例补遗（578 批）：五行大义／渊海子平／兰台妙选三组定义接成回归测试，其余逐本给证结案 |
| `references/bazi_changsheng_liangpai.md` | 十二长生两派（火土同宫／土从水）逐字书证、消费方审计与「不得统一两表」不变量（579 批） |
| `references/bazi_neihe_biaodui.md` | 内核静态表 ↔ 古籍逐格对账总表：纳音 30 组／旬空 6／三合 4／六冲 6／十二名 12／生旺墓 12，含底本讹字登记（579 批） |
| `references/bazi_shensha_qili.md` | 神煞起法四表（天乙贵人／咸池／驿马／华盖）逐格回指、书间异说「乙己／乙庚」与底本讹字登记（580 批） |
| `references/bazi_shensha_ganxi.md` | 干系神煞四表（禄神／文昌／羊刃／金舆）逐格回指、羊刃阴干三派异说登记（581 批） |
| `references/bazi_shensha_sanhe.md` | 三合局神煞（将星／亡神／劫煞）＋羊刃之冲（飞刃）逐格回指、派生表口径（582 批） |
| `references/bazi_shensha_fangju.md` | 方局（三会）神煞：孤辰／寡宿逐格回指、申酉戌孤取亥的口径与神峰通考 L2366 异文登记（583 批） |
| `references/bazi_shensha_rixi.md` | 日系神煞：红艳（日干 10 干，《神峰通考》L1291 口诀）＋阴差阳错（日柱 12 日，《三命通会》L730）、红艳书间异文（三命通会 L733 戊子／壬巳）登记不取（584 批） |
| `references/bazi_shensha_zaxiang.md` | 杂项神煞：天喜（年/日支 12 支，《易隐》L415 直值＋《神峰通考》L1242 红鸾逆数六冲派生）＋天医（月支前一位自洽、与《易隐》L512 月支＋3 异系统并存登记不取）（585 批） |
| `references/bazi_shensha_luopan.md` | 神煞落盘函数 `shensha_of_chart` 把已验静态表按古籍取用口径（日干神煞日干取、三合局年日支取、天医月支前一位、阴差阳错日柱）组合成盘级集合的逐格对账；年支扩展／天医异系统／童子煞不验诚实登记（586 批） |
| `references/bazi_shensha_xiaofei.md` | 神煞消费函数：`tianyi_guiren`（日干 10 干）＋`shensha_at_branches`（卜科路径：日干五神＋日支/年支四神，只报应落）＋`taohua_zhenjia`（《三命通会》L456 真假咸池旁证）逐格对账；`year_stem` 不消费口径登记（587 批） |
| `references/bazi_shishen_dingyi.md` | 十神定义式：`ten_god` 10×10＝100 格 ↔《命理探原》L379 定义＋L385-L427 五阳干/五阴干全表逐格对账；败财/劫财、偏官/七杀异名登记；十神↔六亲桥与阴阳原语（588 批） |
| `references/bazi_canggan_shishen.md` | 地支藏干→十神：`canggan_ten_gods` 120 组（10 日干×12 支）逐藏干对账《渊海子平》L42 藏遁歌（藏干集合 12/12）＋《命理探原》十神表（逐干 100 格）；本气/中气/余气层位与歌诀叙述序差异登记（589 批） |
| `references/bazi_dayun_qili.md` | 起例：大运顺逆 `dayun_direction`（20 格定义式＋四象限四例）／大运八步 `dayun_table`（4 例×8＝32 步）／小运 `xiao_yun_table`（《星平会海》诗诀四句）／五虎遁配干 `palace_ganzhi`（120 格）已验；命宫/身宫 590 批登记「与逢卯安命·逢酉安身 144/144 不符」，591 批按起例改正后 144/144 相符（含旧实现回潮守卫、金标措辞层落基线）（590-591 批） |
| `references/bazi_taiyuan_wuhe.md` | 干支派生：五合 `STEM_WUHE`/`stems_wuhe`（10 真/90 假双向）＋所化之气 `wuhe_hua_element`（土金水木火，同《命理探原》L184 一句；结构判别「非取某一方五行简写」）＋胎元 `tai_yuan`（120 月柱＝干进一位·支进三位，三例己巳→庚申/壬午→癸酉/甲寅→乙巳）；《三命通会》L342 记胎元法而议其未审、改主三百日法，两说登记不调和；`basis` 书源串偏松登记不改（592 批） |
| `references/bazi_sanxing.md` | 三刑：七个有向对由「三合加三会」逐句推出并与 `THREE_PUNISHMENTS` 三键并集完全相等（3＋3＋1＝7）、四个自刑支（辰午酉亥）、无恩／恃势两环首尾相接；刑名与刑对绑法取《三命通会》L470，《命理探原》L214 两名对调＝**书间异说登记不调和**；`sanxing_hits` 11 例（三支全见才报、自刑两见才报、顺序无关）；顺带修书证门「《命理探原》异写静默回落主底本」盲区（593 批） |
| `references/bazi_dizhi_guanxi.md` | 地支关系四族：六合 6 对＋化气 5 组（午未不派五行，结构判别 1/2/2）／三合 4 局（由「生旺墓」经十二长生表独立复算，土不立局）／六冲 6 对（＝「七位」支序+6）／六害 6 对（冲∘合＝《命理探原》L210、合∘冲＝《三命通会》L465，两条复合同解，底本十一例独缺辰）已验；**破族 `BREAK_PAIRS` 无表格式书证**（底本库「六破」0 命中、12 有向对仅「卯→午」有明文）且本科零消费，与通会「必四正相破」异系统，登记不调和；另登记 `_REL_BASIS` 两处引文失真（滴天髓「刑与穿兮」误作「刑與害兮」，改即漂措辞层）（594 批） |
| `references/bazi_banhe_gonghe.md` | 三合半合：`san_he_ban_he` 判据「补出一对须含中神」，中神由十二长生表「帝旺」位独立复算，4 局×3 位=12 格与 `SAN_HE_GROUPS` 全等（表值确为生旺墓序，`v[1]`/`v[2]` 是位置索引而非语义，改序即错位）；12 无序对拆为含中神 8 对（生旺4＋旺墓4）判半合／生墓 4 对（亥未·寅戌·巳丑·申辰）**不判**，24 方向逐格喂引擎 16 正例全出、8 反例全不出；**三名辨析**：底本「半合」仅 3 处 0 处指三合两支（千里命稿 L2419／子平真诠评注 L94 指干合隔位，渊海子平 L552 指旬空），三合两支底本称「拱合」（滴天髓 L421/L4692/L5954/L7367 四例 4/4 含中神、0/4 生墓对），通会「拱有七十二格…拱合」又是**格名**（异说登记不调和），「虚拱」为第三种（差位 2，生墓对差 4）；登记 `san_he_ban_he` basis 误引源L2528（实为三支会局、原词「会局」）不改内核；3 类变异自证均判红（595 批；596 批在千里命稿 L2465 找到「因有旺支其力非轻／因无旺支几无合意」的逐对明文补证） |
| `references/bazi_weici.md` | 干支位次：**紧贴／间隔一位／间隔二位**三档（C(4,2)=6→3/2/1），底本拿它当**裁定条件**——六合须紧贴（L2467「间隔一位或二位，即不能合」）、六害间隔不以害论（L2489）、并见以紧贴者为有力（L2492）、局合逢冲分旺支+紧贴/间隔（L2494/L2495）、五级偏序 方合>局合>六冲>六合>刑害（L2493）；`pillar_relations` **零位次维度**（源码零命中、同干支轮换柱位标签类型集合不变、8 书例 6/6 未采纳裁定），`congrge.py` 独有 `_ADJ`+`_tightly_clashed`（同仓两套口径）；**层次差不是判错**：引擎给关系候选集、底本给位次定案；登记不改（补过滤会改读数并漂 golden）；附 595「须含中神」明文补证（596 批） |
| `references/bazi_sanhui.md` | 三会（方合）：四组由千里命稿 L2459「**盖取三支一气联贯**」经「支序连续三位＋起点四生＋末位四季」独立复算，与 `SAN_HUI_GROUPS` 逐组相等（12 支不重不漏、土不立局）；三会与三合结构不同（连珠 vs 隔三），每对局**只共享中神一字**；`san_hui_present` 判据＝**三支全见**（L2466/L2468），夹闲字仍判、缺一不判，与书合；**basis 误引《三命通会》**（通会「三会」0 命中、「方合」4 处皆非此义，真出处是千里命稿 L2459）；**「三会」四义异说**——千里命稿指方合（寅卯辰）／子平真诠评注 L109 指三合（申子辰，**恰好错位**）／五行精纪 L3663 禄有三会（长生帝旺库）／易冒 L169 六爻；名实书证三方错位，登记不调和、不改名不改判据（597 批） |
| `references/bazi_tianke_dichong.md` | 天克地冲：判据三条——天干五行相克（`_tian_ke` **双向**）＋地支相冲（`CHONG_PAIRS` 无序对）＋**只与日柱比**；四字术语全库 **7 处去同文双版实 4 处文本**，八字书证**只有《滴天髓阐微》一家 2 处**（L3463 命例／L7508 通则），易隐 2＋易冒 1 为六爻占寿**不入八字书证**；命例四柱壬子丙午壬子丙午经五虎遁（壬年午月→丙午）＋五鼠遁（壬日午时→丙午）＋阳男顺行复算自洽，引擎真跑得**六步大运 0 命中／流年戊午 1 命中**，而**丁未**（壬克丁成立但子未是六害）不判——文本「初交丁未，年逢戊午，天克地冲」同句并置构成**判别控制**，坐实「天克」单条不充分；三书三例同结构异名（指迷赋 L13「甲子见庚午」称**贵格**／通会 L359「癸巳日逢丁亥」名**征**／滴天髓 L3463 称**最凶**）；**basis 误引《渊海子平》**（渊海全库「天克」0 命中、只有「天冲地击」2 处列名无定义句，书名与术语双错位，第三处连报）；**「天冲地击」四义**——甲 干支结构义（指迷赋「天元伤尅支神冲击」、通会 L5701「或曰…大运与元命相冲击」）／乙 辰戌天罡地魁（通会 L1836）／丙 天罗地网（精纪 L3671「戌亥曰天罗辰巳曰地网」、指迷赋「天门地户」，交叉两冲而戌亥辰巳各自相邻不冲）／丁 方位义（通会 L5701 东南西北），乙丙丁三义皆无天干参与；**吉凶两书相反**（滴天髓「最凶者」vs 指迷赋「却为贵格」），引擎返回项无吉凶字段；命理探源 L1133 讹作「天冲地擎」1 处照录不改；3 类变异自证均判红（598 批） |
| `references/bazi_congge_huage.md` | 从格／化格判据引文回验：`congrge.py`（814 行，最大判据模块）的书证全在 `verdicts.json` 两节，原用「《从象》任注『…』」形态、**无源L 无「」** ⇒ 对门**整节不存在**（27 键／29 组、带源L 0）；改前 32 条引文串分类：逐字 24／节录未标 2（`zhen_cong` 跳过「财官强甚，」、`cong_shi` 跳过「四柱」「不分强弱」）／跨行拼接 1（从旺 L4908 ＋ 从强 L4909 塞进一对引号）／缩写符 1（`/` 代「或」，底本无此符）／引擎口径 3／措辞漂移 1（底本「比**劫**暗生」被写成「印比暗生」）；**底本归属更正**：从象章（dz L4905）与假从章（dz L5123）、顺局诗（dz L5265）**只在阐微本**，578 批记在 wikitext 名下；**化格真化条件两底本异文并列**——《滴天髓》L341「不遇壬癸甲乙庚」vs《滴天髓闡微》L5051「合遇壬癸甲乙戊，而有一辰字」，条件强弱不同，引擎取前者、不混拼；四从系任氏自述「此四从，诸书所未载」（L4907）故不得上挂更早典籍；**阈值 0 书证**——`4.0/3.5/3.0/2.5/0.8/5.0` 在 24 份底本逐串 0 命中；门可见锚 **1→13**（带引文 0→9）；顺带登记门缺口：`SOURCE_DECL` 只认 `.dz.txt`，四份 `.wikitext.txt` 底本**永远无法进「附底本」声明**（601 批） |
| `references/bazi_bingyao.md` | 病药判据书证核验（603 批）：病药是本科**唯一没有专属机器断言的判据模块**（`bingyao.py` 已进报告，`tests/` 里却没有病药测试）；本批把 `BING_RULES_BY_KE`／`BING_RULES_BY_GOD` 与「病药引文」节逐条回指——**规则成立但出处章节挂错**：引擎的「病＝有余、药＝所克」逐字依据在《神峰通考·损益生长四药说类》源L47「损者，损其有余也…若木有余之病，用金以制之；金气有余之病，用火以克之」，不在原先挂的《病药说类》；药方向**只有三对逐字**（土→木／木→金／金→火），火→水、水→土属引擎口径；**五个病名是引擎拟的**（「土重埋身」「木旺折身」「木多塞塞」「金重伐身」「火炎焚身」「水泛身浮」在 24 份底本逐串 0 命中，只有「土厚埋金」逐字）；十神层比肩夺财／枭神夺食**逐字可回指**源L40，而「印重财轻」属**子平书另一体系**（千里命稿 L1087／子平真诠评注 L444），引擎配对是推得；底本另有雕／枯／弱三病与益／生长两药，引擎**零实现**；basis 原把底本「以火为例」的句子用 `{axis}` **插值**（引号内非逐字），本批改回逐字并把推得部分移出引号（零行为变更：40 例遮蔽 basis 后哈希逐例相同 `d295efc178f45aab`） |
| `references/bazi_chengbai_jiuying.md` | 格局成败救应引文：15 条三态落进数据层（604 批）——578 批已把「这 15 条是判据短语、不是书源逐字」查清楚却只写在文档里，数据层仍是「短语＋篇名括号」，**对门不可见、读者会误读成书句**；本批 8 条可回指补「《子平真诠评注》源L####「引文」」（L140／L142／L144／L146）＋1 条另一书（《渊海子平》源L179「火土伤官宜伤尽；金水伤官要见官」），7 条概述改写加「（概述改写·非书源逐字）」标记并由测试扫全库复算「连续命中 0」；`cai_po_bi` 原跳过「财透七煞，」六字未标省略，改取底本全句；新增 `_三态` 键逐条登记状态与回指行号（测试逐条复算）；零消费 4 条登记；**零行为变更**：15 条值反向替换回 603 旧值后，40 例 conclusion 哈希逐例相同（40/40） |
| `references/bazi_verdicts_ledger.md` | 引文真值源全表台账（605 批）：`verdicts.json` 九节 **69 条**逐条判定可回指性——**A 可回指 25**（值内《书名》源L####「引文」三要素齐备且当场逐字命中）｜**E locator 16**（dict 带 quote＋locator）｜**F 行号在他处 9**（引文逐字，行号登记在 `_meta`／`verse_source`／locator 键）｜**B 指针 9**｜**D 非引文 10**（引擎今译／口径陈述）｜**T 待办 0**；判定**直接复用门自己的函数**（`norm`／`_corpora_for_book`／`_seg_hit`），不另立真相；台账**每次跑测试现场重算**，状态漂移／待办出现当场判红；并点破「引擎的病药表是神峰《损药》章 ＋ 滴天髓《从象》章**两书合成**」 |
| `references/bazi_bingyao_sibing.md` | 病药四病四药逐条回指（606 批）：**雕**＝缺对冲之物（官无伤／财无比劫／印无财）｜**枯**＝无根｜**旺**＝太过｜**弱**＝不及（与「枯」是两件事）；**损**＝损其有余｜**益**＝益其不及｜**生**＝六阳生处｜**长**＝方长（书明说「生长二字，衰旺之不同」）；引擎**只实现「旺＋损」一支**，三病三药零实现；**口径差**：书的「药」多在**运**上（行比劫／财／官杀／水木运），引擎的「药」在**局**里（所克者一字）——两者不能互换算 |
| `references/bazi_tonghui_guanhua.md` | 《三命通会·论正官／论偏官》喜忌清单 × 引擎两格判据（607 批）：通会每格开篇列**喜／忌**（正官：喜身旺·印绶·食神·以财为引，忌身弱·偏官·伤官·刑冲泄气·贪合·入墓；偏官：喜身旺·印绶·合煞·食制·羊刃·比肩，忌身弱·财星·正官·刑冲）——引擎判据**逐条落在**书清单内（跨书佐证），但**正官格上书「喜 食神」与引擎「忌 食伤」相交**（书分两神、引擎合并），且引擎**没有行运层**（行印乡／背禄／逐马）与**条件项**（官多不贵／刑冲／贪合／入墓） |
| `references/bazi_tonghui_gebiao.md` | 《三命通会》喜忌清单 × 引擎十格成败判据**整表**（608 批）：通会七格有清单（正官／偏官／正财／印绶／杂气／伤官／食神），偏财／偏印／建禄／阳刃**书里无清单**；可对照 6 格——引擎**成条件 5/6** 落在书喜清单内（确证出自这一路的书），**忌条件只有 2/6** 落在书忌清单内（其余出自子平书），**救应（`jiu`）在通会无栏可对**（通会是喜／忌二元结构）；两处硬发现：**正财格「官」吉忌相反**（引擎说正官透＝成格，通会作「逄财防官」）、伤官格**忌清单与正文不一致**（清单无官、正文明言「伤官要见财不要见官」） |
| `references/bazi_pattern_ji_layer.md` | 格局「忌」层回查《子平真诠评注》（609 批）：源L140「何谓败？」是**一整段逐格败因**（官逢伤克刑冲／财轻比重，财透七煞／印轻逢财…／食神逢枭…／七煞逢财无制／伤官非金水而见官…／阳刃无官煞／建禄月劫，无财官，透煞印）——引擎十格的忌神**9 格 ⊆ 对应分句**，**确证出自子平书**；唯一对不上的是**月刃格**（书说刃格败于「无官煞」，引擎另列「忌食伤、财」，该分句无对应；**611 批收口**：两神出处见论阳刃章 源L564／L574／L576，仍不在本段）；两处**颗粒度差**（食神「枭」vs 印、伤官「官」vs 官杀，引擎偏宽） |
| `references/bazi_yangren_ji_source.md` | 月刃格忌神出处收口 ＋ 缺失型败条件（611 立／783 接）：609 把月刃格 `ji`＝（食伤、财）登记为待查，611 在**同一部书的论阳刃章**找到逐字出处——财＝源L574「更若阳刃用财，格所不喜」、食伤＝源L564「故反喜财印，忌制伏也」／源L576「但不喜伤食合官耳」，**仍不在源L140 本段**；两神在书里都是**条件性**忌（源L570「官煞制刃带伤食而贵者」／源L578「伤食亦不为忌」／L574 同句财可转），783 把两条登记为 `registered` 但未消费；**缺失型败条件**源L140「阳刃无官煞，刃格败也」783 已接——正格月刃无官煞（透＋藏）→破格，真从／从强跳过（ZC006／ZC007／QL004），正格实证盘丙午／甲午／丙寅／庚寅 判破、真从盘仍成格；359 例标签 0 翻转、金标未漂移；另守 610 两处更正：`shang_jin_shui_yao_jian_guan` **零消费**、该句属 **`ji` 层**分五行细则（诗诀五句只取前两句） |
| `references/bazi_shangguan_ji_source.md` | 伤官格败因三条与「非金水」条件（613 立／782 接条件位）：源L140 那条是**三条败因**（伤官非金水而见官／或生财而带煞／或佩印而伤轻身旺），第①条自带条件「非金水」。782 新增 `pattern_conditions.py`，第①条为唯一 `active`——金水盘（丁酉／壬子／庚申／丙子）改判成格并写「条件豁免:官杀」，非金水盘（壬申／癸丑／丙戌／癸巳）仍破格；②③条只登记 `registered`，在 cheng-first 下仍不可达；死常量 `SHANGGUAN_CHENG_WITH_GUANSHA` 仍未读取。359 例标签翻转 0、basis 变 3、金标未漂移；评分集不评 pattern，读数不动属预期 |
| `references/bazi_tiaohou.md` | 调候（《穷通宝鉴》月令取用）读法：调候是**取用神的一个维度**、不是全部，回答「此日干生此月气候上最需要什么来中和」；120 格表现行 **120/120、空格清零**（776 批）见 `bazi_tiaohou_gaps.md`（651 批取证、772 补甲类 4 格、776 补乙类 6 格） |
| `references/bazi_jibing_tizhi.md` | 疾病·体质（五行配脏腑）：把盘读成「体质倾向与关注部位」提示单，**不是诊断书**；说偏旺/受亏/虚实/被引动的时段，措辞边界见该文 |
| `references/bazi_liuqin_gongwei.md` | 六亲·家宅·家人：宫位与星双参；父母／配偶／子女／家里谁说了算怎么读、说到什么程度、哪句不能说 |
| `references/bazi_qianshi_yanpan.md` | 前事·验盘：用已发生的事校准这张盘——时刻切法、定时辰流程、已过往运反推；「先说说我以前」与「时辰对不对」是同一件事 |
| `references/bazi_doc_audit.md` | 文档收口（751 批）：18 dz／24 在盘口径分清，131 处位置指针改指名单，9 处错记已改 |
| `references/bazi_closed_levers.md` | 已封死的改进面（753 批）：试过、判过、不再重复试的 9 条；重开须有新书证／新案例／新字段 |
| `references/bazi_open_conflicts_for_decision.md` | 待裁清单（753 批）：书说 A 引擎做 B 的分叉与批次裁定（BC001–BC016），拍板前不动格名／用神｜ |
| `references/bazi_school_profiles.md` | 流派／异说注册面（794 批）：`divergences.json`／`schools.json` 的人读说明——四类 kind 判据、默认口径取书、26 条逐条归类理由与未决项；备选流派口径登记未实现 |
| `references/bazi_bc011_shortlist.md` | BC011 扩面候选清单（769 批）：《神峰通考》157 例机筛三档（44 方向一致／31 冲突／82 无判语）、入册 5 例、39 例储备、BC016 九例冲突候选｜ |
| `references/bazi_bc016_evidence.md` | BC016 取证（770 批）：9 例「书判贵命／引擎破格」逐条回原文，收窄为 4 核心（条件性忌神／救应缺口）＋2 交叉（BC010 格名）＋3 边界（BC015 层次）；A/B/C 方案待裁｜ |
| `references/bazi_doc_index.md` | 主题索引（752 批）：170 份 references 按 10 簇归档、每簇标权威件；先读权威再从属 |
| `references/bazi_cong_ge_gap.md` | 从格缺口（750 批）：17/18 只缺 ZC014；真/假 15 例全由章位派生 |
| `references/bazi_jian_ge_source.md` | 兼格来源（749 批）：52 例全追溯到非本气透出，24 组合中书证只覆盖 1 种 |
| `references/bazi_pattern_name_scope.md` | 格名范围（748 批）：书证引文 0/36 命中「X格」，八个类别词全在书里 |
| `references/bazi_citation_scope.md` | 引注引的是通则还是此盘（747 批，769／781 复算）：A 同句指此盘 0／B 通则＋此盘在别章 4／C 通则无此盘例 7（引注 11） |
| `references/bazi_cheng_bai_basis.md` | 成败理由出身（746 批，781 复算）：53 条全自报，指回底本 11／结构 31／概述 11／无标注 0 |
| `references/bazi_cheng_bai_level_boundary.md` | 成格≠命贫的维度边界（767 批）：BC015 裁定①——成败只判结构成立，富贵层次无客观标的不入对齐分；神峰两造作边界见证、不入册；门 `[45]` 守「expected 无层次键／两造不得入评分集／破格期望 ≥2」 |
| `references/bazi_cheng_bai_mapping.md` | 成败档位映射（778 批，BC012）：评分二分类不动；写案例按「书明言破→破格／有救应语→救应成格／其余成格」；旧 14＋1 例登记豁免，新例矛盾由 `cheng_bai_basis_label_test.py` 判红 |
| `references/bazi_cheng_bai_parity.md` | 格之成败（745 批）：逐例对读一致、三档齐，非退化满格（769 批扩到 **53 例**） |
| `references/bazi_jian_ge_inventory.md` | 兼格盘点（744 批）：214 例有柱、50 例判出兼格、格名期望 0 例——不可评测已记账 |
| `references/bazi_ge_precedence.md` | 透干／会支先后与兼格合并两问的裁定（743 批）：书要「并用」、兼格分列，6 条引文逐字锚定 |
| `references/bazi_strength_citation_audit.md` | 书证文案的行锚审计（742 批）：33 行／38 个「行·token」锚点，登记型不改定格 |
| `references/bazi_bridge_verdicts.md` | 桥测 156 件逐件实跑账：绿 156／红 0（742 批结案）；741 批的三条红已按位置判据结案 |
| `references/bazi_lazy_read.md` | 惰性遍历裸读清单（740 批）：14 处资料目录点逐条登记，风险点必须兜底 |
| `references/bazi_transient_read.md` | 惰性遍历的裸读（739 批）：整门偶发 `FileNotFoundError` 的根因与兜底 |
| `references/bazi_verdict_order.md` | 结论句唯一出口（738 批）：判红不许被吞、`--fast` 免责在前 |
| `references/bazi_dim_applicable.md` | 维度尺子长度只准增（737 批）：`DIM_APPLICABLE` 双向判红 |
| `references/bazi_denominator_sync.md` | 分母三方对账（736 批）：splits 例数＝实评 n＝`BASELINE_N`，孤儿 id 判红 |
| `references/bazi_baseline_override.md` | 本地基线覆盖只准抬（735 批）：降值被拒、未知键被拒 |
| `references/bazi_floor_ratchet.md` | 下限只准前进有机器面（734 批）：七组下限与快照逐键对账 |
| `references/bazi_dim_floor.md` | 有适用例的维度必须有下限（733 批）：tune 补 `pillars` |
| `references/bazi_fast_promise.md` | `--fast` 的承诺有机器面（732 批）：跳过即 return、不许借 `--raise` 抬基线 |
| `references/bazi_bai_ge_scan.md` | 全书带盘败格例扫描（764 批）：89 处带盘、17 处带判语，逐条读后 16 处是条件句或贵例，唯一「不上七品」例仍是成格——结论「本书没有带盘且明判破格的命例」；方法／词表可复用于换书扫描 |
| `references/bazi_baseline_numbers.md` | 基线旁 n 必须与机器同值（731 批）：两处旧数已更正 |
| `references/bazi_bridge_untracked_ledger.md` | 未入库桥测清单逐条对账（730 批）：144 条名单／136 条未入库 |
| `references/bazi_liuyao_guard_parity.md` | 两科崩栈兜底差异（729 批）：六爻门四件全无，只登记不改 |
| `references/bazi_premain_guard.md` | 兜底入口之前不许有裸崩点（728 批）：内核 import 失败先给处方 |
| `references/bazi_crash_chain.md` | 崩栈链每步都留痕（727 批）：链头/投递/末小节三处静默已改记病历 |
| `references/bazi_generated_source.md` | 生成物追得到真源（726 批）：27 条映射按 manifest 现算 |
| `references/bazi_generated_notice.md` | 入库生成物自报身份（725 批）：`_meta["生成"]`＋字节比对＋幂等 |
| `references/bazi_runtime_ignored.md` | 运行期文件不许进版本库（724 批）：规则行 9／10／19 与 8 条路径覆盖核对 |
| `references/bazi_runtime_reader_audit.md` | 运行期文件有没有人读（723 批）：7 对读点＋1 件只写登记 |
| `references/bazi_runtime_path_ast.md` | 运行期路径只认 `/` 运算链（722 批）：7 对登记、同名不许挂两处 |
| `references/bazi_runtime_prefix.md` | 运行期引用别带学科前缀（721 批）：清 `scratch/` 实测会造死链 |
| `references/bazi_runtime_dir_refs.md` | 文档运行期路径三分类（720 批）：CURRENT／PROBE／占位，野名判红 |
| `references/bazi_crash_survival.md` | 崩栈三处留存（715／716 批）：`scratch/`＋临时目录＋`logs/` 有界追加 |
| `references/bazi_run_log_identity.md` | 运行日志与崩栈都自带身份（713／714 批）：pid 对号，覆盖写 |
| `references/bazi_cache_derivation.md` | 评测缓存是纯派生（712 批）：截断后重算字节相同，写坏不改分 |
| `references/bazi_selftest_fixture_site.md` | 自检夹具落点（711 批）：6 处固定名夹具写在真源目录，并发互踩已实证 |
| `references/bazi_scratch_dependency.md` | `scratch/` 依赖面（710 批）：2 处读点全是「先写后读」，清掉能重生 |
| `references/bazi_timeout_basis.md` | 超时口径（706 批）：34 步最慢 12.4s／60s；`TimeoutExpired` 未捕＝缺陷待裁 |
| `references/bazi_cwd_basis.md` | 命令基准目录（705 批）：45 处相对路径调用全部锚 cwd，正确性在两个 `run()` 包装器里 |
| `references/bazi_flag_registration.md` | 旗标注册面（703 批）：18 处 `--selftest` 调用、0 处指向不注册的脚本 |
| `references/bazi_selftest_liuyao_run.md` | 六爻自证实测（702 批）：真注册 67 份、已知红 5 条；两科另有 4 份只转调不收旗标 |
| `references/bazi_selftest_two_disc.md` | 两科自证分工（701 批）：八字 tests 37／六爻 tests 0（自证在六爻 dev_tools 69 份） |
| `references/bazi_selftest_face.md` | 负例自证面（700 批）：118 份测试里 36 份带 `--selftest`，一度 3 份红、已修绿，两份清单成棘轮 |
| `references/bazi_regression_case_json.md` | 生成物落进 `data/cases`（699 批）：`bazi_cases.json` 一个写方、幂等守卫、5 例＝常量 |
| `references/bazi_cross_disc_reverse.md` | 跨科面反向（698 批）：六爻侧 13 份候选逐份裁定（写 1／执行 2／读 5／无 5） |
| `references/bazi_governance_map.md` | 治理表对账（697 批）：59 行逐格、软清单钉 4 条、反向跨科写 1 处已登记 |
| `references/bazi_shim_face.md` | shim 面（696 批）：`scripts/` 兼容 shim 已删，文档不许现在时说它还在 |
| `references/bazi_doc_commands.md` | 文档命令（695 批）：路径之外还要核对旗标注册、`--help` 可跑、测试在 bridge 名单 |
| `references/bazi_coverage_floor.md` | 覆盖水位（694 批）：干净克隆上本门曾是绿的，现在检视面跌破下限即红 |
| `references/bazi_ci_surface.md` | CI 直呼面（693 批）：workflow 与门里点名的每条路径都得在盘；钉住 2 条未入库脚本 |
| `references/bazi_bridge_track.md` | `bridge_test.py` 名单与版本库（692 批）：`HEAD` 上 `pytest` 会红多少条、缺口如何被钉成登记值 |
| `references/bazi_data_tracking.md` | `data/` 侧干净树自足（691 批）：磁盘＝入库＋忽略、未入库非忽略为 0、忽略区白名单 |
| `references/bazi_rules_readonly.md` | `data/rules/` 只读真源（690 批）：7 份表必须全部入库、无写方写它、提 `rules` 的写方全登记 |
| `references/bazi_write_sites.md` | 全仓写入点总表（689 批）：42 个写方／86 行写操作按桶登记，新写方与桶变化即红 |
| `references/bazi_runtime_dirs.md` | 运行期输出区 `outputs/`／`logs/`／`assets/`（688 批）：谁写谁读、死链门豁免与 gitignore 的跨门一致 |
| `references/bazi_doc_placement.md` | `docs/` 与 `references/` 的分工（687 批）：流程记录 vs 读法说明、`bazi_` 前缀与 4 份存量例外 |
| `references/bazi_docs_artifacts.md` | 生成物三界之三 `docs/`（686 批）：留存样例必须入库、非 md 件须登记、不得被 ignore 命中 |
| `references/bazi_scratch_ledger.md` | `scratch/` 读写台账（685 批）：谁写谁读、读方须有兜底或现场生成、脚本零入边 |
| `references/bazi_cross_disc.md` | 零耦合的运行时可判部分（684 批）：跨科写 0、跨科 `sys.path` 0、跨科读须标「跨科只读」 |
| `references/bazi_cache_artifacts.md` | `data/cache/` 口径（683 批）：目录被 `**/data/cache/` 忽略、`OUT_DIR` 指向它、只许 `eval_<split>.json`；凡读它的模块必须带 `.exists` 守卫——实抓 `corpus_wiring_report.py` 直接 `read_text`（缺件抛 FileNotFoundError），已按 `corpus_reports.py` 范式补齐「缺件现场生成、失败即 SystemExit」 |
| `references/bazi_entry_docs.md` | 入口文档与机器口径对账（676 批）：README 评分表的 n／总分必须等于 `check.py` 的 `BASELINE_N`／`BASELINE`（676 批登记时 61／291；现行 `BASELINE_N` 为 tune 61／holdout 298，以常量与 `evaluate.py --split holdout` 实跑为准）；文档里 6 条 `python` 命令全在盘（学科根与仓库根两种写法都认）、2 个 `--split` 在册；披露 `DIM_HITS` 有 7 维而 README holdout 行只 6 维，`shensha` 缺席（补它需先核适用例数，本批不造数） |
| `references/bazi_refs_firstscreen.md` | references 首屏自证（675 批）：107 份文档两种合格体例——「说明用途」或「标真源／真值源／书源／机器断言」；判据＝首屏 12 行内命中、首行 H1、不以表格起手；唯一缺口 `api_spec.md` 已按原文补三行体例（不加新论断）；记一次词表误判（只认「真源」漏掉「真值源／书源」，先怀疑词表再怀疑文档） |
| `references/bazi_time_input.md` | 时间输入（816 批）：农历 1901–2099 离线年表与归属许可证、真太阳时 NOAA 截断公式口径与误差量级、未知时辰不伪造时柱、节气边界张力如实标注 |
| `references/bazi_golden_baseline.md` | 金标基线（674 批）：`data/golden/digest.json` 是 40 例全字段快照的**两枚指纹**——机械层 `7f00f74111c91424`（`conclusion` 全字段＋`conclusion_sha`）、措辞层 `36c6207f753d6128`（narrate 正文；2026-11-25 规则链修复批重落，上一 instant 基线 `9527ee48d6581176`／`814390d12a70534c`，旧 day 口径 `e675a905c585dc0e`／`9f66938f8d610790`，新旧不可比）；两层分列是为了**归因**（机械层动＝行为变，只有措辞层动＝断语变）；由 `dev_tools/golden.py` 写、`check.py` 的 `[4]` 三 seed 比对 |
| `references/bazi_devtools_edges.md` | dev_tools 依赖台账（673 批）：59 个模块、**13 条**允许边逐条登记（滴天髓／神峰／手工候选：挖→建→复核；调候去重与唯一键审计借建器；逐格对拍→同步器），`check_*` 之间**零** import、整图无环；披露 `book_coverage.py` 反向借 `check_case_quotes.py` 的 helper（门改签名账台静默崩，收敛需拍板） |
| `references/bazi_scripts_entrypoints.md` | scripts 入边台账（672 批）：七模块按「import 入边／路径串入边」分开计，生产 import 24 条；`pattern.py` 是**零 import 的 re-export 壳**（仓内客户端为 0，测试里 3 处只是把它当文件名扫），登记不改（删壳属行为变更）；`render` 生产侧只余在册入口清单，真实 import 在 smoke 测试里 |
| `references/bazi_rules_consumption.md` | data/rules 消费台账（671 批）：7 张表全部有人读、生产引用 11 处；`pattern_book_cases.json`／`summary_projections.json` **只被测试读**（契约夹具，非运行时规则表，已登记）；`scratch/` 探针不计，防「探针引用遮住无人读」 |
| `references/bazi_references_index.md` | references 三向对账（670 批）：实存 102 ＝ README 102 ＝ SKILL 102；本批实抓 5 处漏登记并补齐（`bazi_tiaohou.md` 两处全缺、三篇只在 SKILL 有、`api_spec.md` 只在 README 有）；另披露 AGENTS.md §一.2 把案例库写作「`data/cases/` 与六爻侧那份案例库索引文档」的通用表述，实测八字侧无此文件（只披露不改规程） |
| `references/bazi_chlog_window.md` | CHANGELOG 滑窗对账（669 批）：主文件 15 条连续递减、滑窗最小批号 − 1 ＝ 索引最大批号（漏滚一步即红）、两文件不相交、索引重复集恰为登记例外 `{614, 615}`（历史错记，只登记不改）；索引**刻意不判全量连续**（早期批次多只在 git 历史，300–653 缺 118 个号，批量补写会造出无正文条目） |
| `references/bazi_devkit_manifest.md` | devkit 分发一致性（668 批）：`files.shared` **12** ＝ `devkit/shared/` 实存 **8** ＋ 变体 **4**（变体名仍登记在分发表、实现放 `shared/variants/<名>.<科>.py`）——这条读法当日写成断言，防止后来人把 12 vs 8 当成清单错；两科各 12 件产物与真源 **24 组 sha256 全同**；`gate_ids` 9 个共享门号合法；**不做**「号↔文件」文本对拍（两种启发式都会误判，理由写在文档里） |
| `references/bazi_devtools_mount.md` | 门挂载台账（667 批）：`bazi/dev_tools/check_*.py` 全部至少被一处挂载（`check.py` 调用表 或 `ci.yml` 直呼），只认**非注释行里的路径串**（注释里顺口提到的裸名不算挂载）；`ci.yml` 每条 `python <path>.py` 都要在盘（幽灵 CLI 即红）；`check.py` 小节号缺号必须恰为跨科对表预留集；六爻侧未挂载门只披露不处置（`check_raise_regression.py`） |
| `references/bazi_bridge_inventory.md` | 测试清单一一对应（666 批）：`bridge_test.py` 的 `MAIN_STYLE_TESTS` ↔ 两科 `tests/` 实存；本轮实抓两例「名字带 `_test` 后缀、却无 `def test_` 又未登记」= pytest 收集 0 个用例等于没跑（`liuyao/tests/use_god_dedup_test.py` 668 批齿、`liuyao/tests/yingqi_switch_test.py`），已登记、实跑各 6/6 |
| `references/bazi_case_shenfeng_ge.md` | 神峰「格名行＋命例行」锚（665 批）：`BY001`／`BY002` 两点＋引文全过（格名 L1588／L1612 独立成行、四柱与命例注同行于 L1594／L1648、引文全文 L1598／L1652）；本书 wikitext **0 个标题行**，故按线性排法取锚；同批 `case_anchor_census_test.py` 扩到十一族、无底本 9→7 |
| `references/bazi_case_anchor_census.md` | 锚族分区台账（664 批立，665 批扩）：648 例**十一族**齐账（文件指针 57／`表 L` 174／`语料行` 36／`第NN章` 36／`论X（三Y）` 59／`论X·三Y（括注）` 6／`论X·N月` 46／滴天髓章节 41／神峰格名 2／无底本 7／空锚 184）；无底本 7 例逐部断言底本缺位、入即红；空锚只允许来自候选池三文件 |
| `references/bazi_case_chapter_name.md` | 滴天髓章节锚（663 批）：41 例（`下篇·从象/假从` ＋ `通神论·NN、名`）章名 41/41 命中底本标题、引文全在章区间内；底本两篇 **63 章**、序号与篇内序位 **63/63** 自洽；「下篇」是另一版本容器名、按前缀不参与判章处理 |
| `references/bazi_case_month_anchor.md` | 「论X·N月／三Y」锚（662 批）：52 例（月式 46＋季式 6，全属穷通宝鉴）此前算「自由形态」，其实结构清楚；判日干／月支／季段三向 52/52，月段加强 45/46（书里 96→**97** 个粗体月段标记，含 `'''六月之丁'''` 变体），`MT509`（戊·七月段落为素体）登记豁免；**冬月＝十一月子、腊月＝十二月丑**两条别称已写进判据；判序先盘面后书节（否则改月名会先撞季段那条） |
| `references/bazi_case_tiaohou_section.md` | 「论X（三Y）」锚（661 批）：59 例（全属穷通宝鉴）此前无人核对；书里 `=== 三春甲木 ===` 这种季段恰 **40 个**（10 干 × 4 季），据此把「锚 ↔ 书节 ↔ 案例日干/月支」做成三向一致，实测 **59/59/59**；抓到 **8 例季段错标**（原写「三冬」而引文在春/夏/秋节内：MT464/474/488/490/496/526/528/530，已按书的结构改；其 `note` 本写「2月/3月/5月/6月/9月」，反证错的是锚不是盘）；新门 `case_tiaohou_section_test.py`，3 个负例自证 |
| `references/bazi_case_corpus_line_anchor.md` | 案例库第四族指针（660 批）：`语料行 N`／`（行 N）` **38 例**读的是该书 **wikitext** 行号（滴天髓 wikitext 11495 行 vs dz 7608 行，**8 例 dz 装不下**、wikitext 0 越界即取证）；族内三种语义（ZE 指断语行 0 行／DT 指四柱块起点 +18 行／穷通宝鉴指月份标题行）；`QTBJ015` 原写「行808」是空行、标题在 807，已修；新门 `case_corpus_line_anchor_test.py` 锁「解析到 wikitext ＋ 行在册 ＋ 非空行 ＋ 引文 0–20 行内 ＋ 8 例 dz 越界」，3 个负例自证 |
| `references/bazi_nayin_alias_policy.md` | 纳音别名（659 批）：`[8]` 报 179/182 条进报告，复算未接线恰 3 条且全落在 `己丑` 的**唯一一条别名**上——① 性质名写作「为天将之火」，**带系词，违反本表自己的口径**；② 书里 `戊子`／`己丑` 由 L261「又曰神龙之火」同得一名、数据未记；③「又为天乙本家」属**神煞归属**不入物性表。`[12]` 只遍历主条、`别称` 从未被门看过，故 `narrate` 不消费它、`[8]` 变 181/188 属诚实登记；新门 `nayin_alias_policy_test.py` 逐条守口径与引文可指回原文（3 个负例自证） |
| `references/bazi_case_book_field.md` | 案例 `book` 字段（658 批）：648 例里 **41 例「有底本指针、没书名」**（CE/HU 19 ＋ 千里命稿 22），已按底本登记 `title` 补上并**归一为登记键简体**（踩过「闡／阐」字形陷阱——照繁体写等于没写）；`[41]` 读数**不动属预期**（那些引文早已由 `provenance.file` 路由回验，本批补的是元数据完整性）；新门 `case_book_pointer_test.py` 把「`book` ↔ 指针 ↔ 底本」三者同源写成断言，改错书即红 |
| `references/bazi_location_semantics.md` | `location` 指哪一行（657 批）：`location` 与 `provenance.line` 原本同指**案例块起点（四柱行）**，53 例中 34 例两处逐字相同；654 批按「引文须在 ±2 行内」把 19 例挪到断语行，其实这段间距正是「四柱→大运→断语」的正常 9–10 行——657 已把那 19 个号全部恢复（`data/cases` 净改动归零），判据改成「两处必须完全相同 ＋ 引文在其后 0–12 行内」 |
| `references/bazi_chapter_anchor.md` | 案例库第三族指针（656 批）：`第NN章 论X` 形态的 **36 例**（《子平真诠评注》）按**标题序位**核（36／36 通过）；关键坑是底本自带编号跳号——「论伤官」实排第 41 章而底本标「四十二」（`四十一` 缺号、`四十二` 重号），照自带数字会把对的 10 例误判红，故两处底本瑕疵钉成断言；新门 `case_chapter_anchor_test.py` |
| `references/bazi_table_anchor.md` | 案例库两族指针（655 批）：带底本名的 57 例与只写「表 L」的 **174** 例；后者的语义经实证为**《穷通宝鉴》wikitext 里 wikitable 的起点行**（174 例全落在 `{|` 行上，73 例在 dz 上越界、在 wikitext 上一例不越界），且 174 例都能从表块按 时日月年 列序复原出四柱；新门 `case_table_anchor_test.py` 补上这族此前无门的空白；同批给 4 例无底本名的行号补上底本名（53→57 例纳入 654 的门） |
| `references/bazi_case_location_anchor.md` | 案例库行号锚（654 批）：648 例里 **53 例**的 `location` 带「底本名 + 行号」，逐例把 `source_quote` 拿去在所指行 ±2 行内找，**19 例落空**（全是《滴天髓阐微》顺局 CE001–CE009 与化气 HU001–HU010，偏移 +9/+10）——引文本身一字不差，是**行号旧快照**；19 例的引文在底本里均**唯一可定位**，已按实际行改回（只改行号，`git diff` 实测 19+/19−）；修复后 53／53 命中；新增门 `case_location_anchor_test.py` 补上这块此前无门的空白 |
| `references/bazi_from_type_label.md` | 真假从的标签从哪来（653 批）：652 查出的唯一非满分例 **ZC014** 追到根上——底本正文只说「格取从杀」，**「假从」来自章位**（第十四章标题与章注），不是四柱特征；反证是 ZC003（书真从）与 ZC014（书假从）天干特征完全相同（都是印比透干且被从神克）；四条只读四柱的候选通用判据实测错 8／4／3／5 例，**每条都能修 ZC014 但都带崩 3～8 例**，现行引擎 14/15 已是最优 ⇒ **裁定不修**，该例是结构性残留（`avg` 长期 99.9931→显示 100.0、`cong_ge` 长期 17/18） |
| `references/bazi_weight_carrying_surface.md` | `WEIGHTS` 的 100.0% 由什么撑着（652 批）：权重是**例内**权重（`pct`＝该例 earned/applicable，`avg`＝各例百分比的无权平均）⇒ **每例话语权相同**，只考神煞（8 分）全对与八维齐全（100 分）全对等价，且改权重数值不改变例内百分比；`n=61` 不是 61 个样本而是「每维几例」——tune 的四柱/十神/藏干/从格**各 1 例**、调候 60 例、格局/神煞/行运 **0 例**，故 tune 的 100% 实质是调候一维的均分，回归门槛几乎只对调候生效；holdout 承载 213/213/213/51/36/18/5/0，278 例满分＋**ZC014 98.08%**（从格真假判真）⇒ 例均 99.9931 被四舍五入显示 100.0，基线 ≥100 因此对未满分状态照样通过；`dayun` 12 分 0 例适用（整块闲置） |
| `references/bazi_tiaohou_gaps.md` | 调候 120 格空格（651 批取证、772 补甲类、776 补乙类）：651 批时 `data/tiaohou_quotes.json` 与内核 `TIAO_HOU` **两侧同空** 10 格；772 复核改成甲类 4 格（卯甲／巳辛／午丁／亥丙，书有逐月句）＋乙类 6 格（巳己／午己／未己／子戊／丑戊／子丁，只有季段总论；子丁月头是从杀特例，通用句属三冬总论）；772 只补甲类 4 格（110→**114/120**），776 按方案 A 补乙类 6 格（**114→120/120**，全部标 season），并修「十一二月」月词误判与两条季段句式；评分集 7 例落新格但 expected 全空 ⇒ 该维仍 N/A；金标 MP230／MP212 有意漂移 2 条（772 甲类时 MP098 1 条） |
| `references/bazi_dayun_dual_break.md` | `dayun` 双端断链取证（650 批）：633 立的那条账落到**三处断点**——① 12 例行运语料根本不在评分装载里（只作门禁 [18] 见证）；② 路径/形态不同（嵌套 `expected.dayun.排法` vs 评分器读顶层 `dayun_direction`）；③ 词汇不同（引擎 `forward/backward` vs 书「顺行/逆行」，评分器按 `==` 硬比）；归一后顺逆 **12/12 一致**——但顺逆由「年干×性别」定义唯一确定，接上即**自证**；起运侧仅 DY012 含「起运」字面、带岁数 0 例 ⇒ 结论：**不建议接**，维持 N/A |
| `references/bazi_yin_cai_tuiwei.md` | 印逢财退位核查（649 批）：把源L157「印逢财而退位」那层**关系**判据（财克印）单独读出来，落 `strength.pattern_yin_cai`（印透／财透／印财同透／退位／剩余格／未决）——**不覆盖 `pattern`、不进评分**；PBC002 两壬正印＋戊正财准确识别为「印财同透、退位」，但书的结论「格成伤官」与剩余格「正官格」不同，书未交代「伤官」从哪一步来，故只摆分歧；全库 56 例印财同透 8 例 |
| `references/bazi_pattern_policy_shadow.md` | 格名取法影子对照（648 批）：**只读实验**，不接评分——把 642 的透干候选格、643 的会支候选格当原料，试四种取格口径，在 7 例见证集上同类一致 P0 2／7、P1 4／7、P2 3／7、P3 5／7、**P4 6／7**（P4＝局神非比劫才化，照书两条会劫句反推），56 例全库各改动 2／12／12／10 例；唯一补不了的是 PBC002（书「印逢财而退位」要印财关系推理，几何判据够不着） |
| `references/bazi_pattern_book_cases.md` | 格名判据见证集（646 批立、647 批扩至 7 例）：7 例书上**明说了该造之格**的带盘实例（子平真诠 源L152／154／156／157），落在 `data/rules/pattern_book_cases.json`——**不进案例库、不进评分**；书上给确切格名的填 `expected.pattern`、只给类别的填 `pattern_class`；实测引擎**同名 1／2、同类 2／7**（PBC002 书说伤官、引擎正官；PBC003／004 书说财、PBC006 书说食伤、PBC007 书说官杀，引擎均不给） |
| `references/bazi_cheng_condition_source.md` | 成条件层的附加条件（614 立／782 补 schema／783 补败条件）：源L136 八格成句里**十二处附加条件、六类**；成层判定仍只有 `cheng_hit = [c for c in rule["cheng"] if c in roles]`＋一个 `strength`。782 把 12 条全部登记进 `pattern_conditions.py`，**全部 `registered`（求值 None、不消费）**；783 新增 `BC001` 缺失败与 `BC002` 煞刃印透两条 `active`，但它们走 `fail_pattern_records`、不是成条件附加项；成层 12 条仍未实现，实证两盘仍判成格 |
| `references/bazi_pattern_expect_fillable.md` | 格名期望可填性裁定（645 批）：56 例有全四柱的案例里，原文出现格名词仅 14 例——**可填 4（一致 2／分歧 2）／跨通道 3／非格名 6／泛论 1**，其余 42 例不含格名（只论成败 6／不谈格 36）；结论：现库撑不起 pattern 维度验证，「补 expected.pattern」不是不填而是没料可填；**本批未写任何数据** |
| `references/bazi_jian_ge_dingge.md` | 兼格核查（644 批）：本气之格为正、他神并记兼，做成读数 `strength.pattern_jian_ge`（正格／兼格／透出），**格名不合并、不进评分**；书例（辛生寅月透甲又透丙→正财格＋兼正官格）复现；比劫透出不入兼格；全库 56 例有兼格 13 例；同批把 626 批「不得出现兼格」的旧断言改写为「兼格只作登记型子字段」 |
| `references/bazi_hui_zhi_gaige.md` | 会支改格核查（643 批）：支成三合／三会则本气之格「化」，做成读数 `strength.pattern_hui_zhi`（成局列表／旺神干／局十神／候选格／现行格），**登记型不改格名**；书例（癸生寅月寅午戌→偏财格）复现，626 原盘缺戌即证明读数贴盘面；全库 56 例成局 6、候选≠现行 2 例（ZC004／ZC005） |
| `references/bazi_tou_gan_dingge.md` | 月令透干核查（642 批）：把《子平真诠》「本气不透则取透出者为格」两句做成读数 `strength.pattern_tou_gan`（本气透／透出列表／候选格／现行格／是否一致），**登记型不改格名、不进评分**；书三例全部复现（己生申月藏庚透壬→正财格、乙生申月透壬→正印格）；全库 56 例：本气透 19／他神透 11／无透 26，候选≠现行 12 例 |
| `references/bazi_single_source_regression_lock.md` | 单源化回归总锁（641 批）：把 638（analyze 27 键无 ming_shen_gong）／639（摘要九项投影声明）／640（天干唯一源）三处不变量塞进一个测试，并核对三个单点测试仍在 bridge 注册表；每条不变量回灌变异自证 |
| `references/bazi_dts_shigan_single_copy.md` | 天干十诗单源化（640 批）：删 `chapters["天干論"].stems` 的逐干副本（零读者），`day_stem` 为唯一源、章节摊平 verse/notes 保留并加等式锁；构建器不再把逐干切分写进章节（`ditian_sui.json` 仍可复现 27/43/10），三张盘 narrate/render 正文指纹前后全等 |
| `references/bazi_summary_projection_registry.md` | 摘要投影登记（639 批）：`chart_summary` 九子项按**键**全部声明为副本或投影（copy 5／projection 2／lossy 2），真值源 `data/rules/summary_projections.json`；`conclusion.pattern` 登记为 `strength.pattern` 的只读投影；契约条文见 `CONTRACT.md` §四-bis |
| `references/bazi_ming_shen_gong_single_source.md` | 命身宫单源化（638 批）：`analyze` 顶层删掉 `ming_shen_gong` 副本（28 → 27 键，白名单与 CONTRACT §四 表同步），chart 层计算仍留、`chart_summary` 命身宫仍印、正文完全不变；顺带修掉 CONTRACT §二-bis 一处早已失准的键数快照 |
| `references/bazi_single_source_candidates.md` | 同值多存清单（637 批）：chart_summary 九子项＝4 组纯副本（空亡↔xunkong、强弱↔strength.strength、格局↔strength.pattern↔conclusion.pattern 三处、命宫/身宫↔ming_shen_gong）＋4 组投影（四柱↔pillars.ganzhi、日主↔pillars.day.stem、喜用↔useful_gods（有损顿号拼接）、胎元↔tai_yuan.ganzhi）；六项候选逐项给出处置与影响面，唯一可无争议删的是 ming_shen_gong |
| `references/bazi_report_layer_audit.md` | 报告层「算了不印」审计（636 批）：analyze 28 键中 24 键有交付读者；4 键零读取——calendar_policy／discipline／question 属元数据（不印合理）、ming_shen_gong 为命身宫第二份副本（narrate 印的是 chart_summary 那份，两者 branch/ganzhi/nayin 逐项相同） |
| `references/bazi_dts_shigan_copy.md` | 天干論十诗三副本与两版差异（635 批）：`day_stem`／`chapters.stems`／`chapters.verse+notes` 三处逐字节一致但只有 `day_stem` 被 narrate 读、chapter 层两份零读者；十干全可达且 verse 全文出；与 dz 版三处实质差异——「逄辛反怯」应为「逢辛反怯」（形近字错）、「水蕩騎虎」vs「水宕骑虎」、「甲來焚滅」vs「甲木若来，必当焚灭（一本作…）」 |
| `references/bazi_xingyun_ganqudao.md` | 行运干通道量化（634 批）：实证盘壬子/壬辰/丁酉/甲辰 8 运——成格 2／变格 3／守局 3；8 个 kind 中唯一干通道 `gan_yin_chu_yi_ju` 本盘 0 次触发；第 6 步戊戌运干透伤官（同月令本气十神）而支戌冲辰、火墓 ⇒ 判变格，「干顺支逆」只报支；守局文案称「运支运干不补局」而判据层零读 ten_god |
| `references/bazi_kaodian_impl_map.md` | 考点→实现映射表（633 批）：15 个 expected 键分三条通道——8 个进对齐分（WEIGHTS 和 100）、3 个走独立见证／报告通道（strength 57 例 report-only、bing_yao 2 例见证、hua_type 22 例由门 [18] 第六层回验 22/22）、0 个无承载；`dayun` 为双端死路径——数据侧 expected.dayun 12 例与评分器读的 dayun_direction/dayun_start_age（0 例）键名不相交，引擎侧 analyze 无该键且 dayun 记录无 direction，顺逆分支永不进入 |
| `references/bazi_kaodian_ledger.md` | 考点维度台账（632 批）：入册 464 例共 15 个维度（pillars 225／ten_gods 219／hidden_stems 214／tiaohou 119／strength 57／strength_book_category 57／cong_ge 38／from_kind 38／pattern_cheng_bai 36／hua_type 22／from_type 15／dayun 12／shensha 9／bing_yao 2／pattern 2），无单例维度；split 五档 279/69/61/41/14；化格 22 例全 split=None 不计分；book 同书异写（《神峰通考》9／神峰通考 2） |
| `references/bazi_case_carry_audit.md` | 案例考点承载面审计（631 批）：全库 648 例＝入册 464（expected 非空、一例一考点）＋候选 184（无 expected）；入册 quote 含「有情」9 例而 expected 无一能承载，「因成得败」1 例（ZP031）同理；有力/无力/格之最高/用之杂者/兼格 五词入册库 0 覆盖 |
| `references/bazi_tiangan_texi.md` | 滴天髓天干论（630 批）：书六句逐字（「能煅庚金，逢辛反怯」／「能赢甲兄，输于乙妹」／「五阳从气不从势」）；`ditian_sui.json` 十干 verse/notes/location 齐全但为繁体，唯一读取者是 `narrate.py`（逐字引文）；判据层零实现——庚日透甲与透乙的生扶/克泄耗/score 完全相同 |
| `references/bazi_yincheng_debai.md` | 因成得败／因败得成（629 批）：书四句逐字（「遂有因成得败，因败得成之奇」／「乃以党煞」／「官煞不杂」）；`scripts/**.py` 四词零命中、成败仍二元；该章案例库仅 1 例（ZP031），expected 只记「破格」——书句「格成也」那半句丢失；「因败得成」方向 0 例 |
| `references/bazi_geju_gaodi.md` | 用神格局高低（628 批）：书六句逐字（「有情无情、有力无力」总纲／「三者皆备，极等之贵」／「格之最高」「格之高而次」「格之低而无用」三档名）；引擎只有日主一方净力标量（偏旺/偏弱/中和＋score），`factors` 不带力度，无三方联合判据；书标「极等之贵」两例引擎均报「中和」 |
| `references/bazi_chunza_youqing.md` | 用神纯杂·有情无情·相神（627 批）：书十句逐字（「纯者吉，杂者凶」／「有情无情、有力无力」／「相神无破，贵格已成；相神相伤，立败其格」）；引擎输出 28＋26 键里无一，`scripts/**.py` 四词零命中，成败只有「成格／破格」二元 |
| `references/bazi_dingge_bianhua.md` | 定格变化（626 批）：书六句逐字（「寅月为提，不透甲而透丙，则如知府不临郡」／「藏庚透壬，则化为财」／「格成正财，正官乃其兼格也」）；引擎定格只读 `PATTERN_BY_MONTH_GOD[月支本气十神]` 一处，透干与会支对格名零影响、无「兼格」字段；书三例（己申透壬／癸寅透丙会午戌／乙申透壬）引擎仍按本气出格 |
| `references/bazi_xingyun_chengbian.md` | 行运成格变格（625 批）：书第二十六章六句逐字（成格变格「较之喜忌祸福尤重」），五例里三例走「透干」；引擎 `judge_dayun_cheng_bai` 六个 verdict kind 全是支结构、运干十神算了不用，书的「成格而不喜／变格而不忌」无实现，`守局` 仍下「维持不变」判语 |
| `references/bazi_sanhe_shensha_source.md` | 驿马／咸池／华盖（624 批）：书三处起例（《命理探源》源L765 驿马／源L855 咸池／源L751 华盖）与引擎三表 12/12 格全同；但三表 code 零引注，且书「以日主为主」而引擎对年支、日支各起一次（不同局即出两组候选） |
| `references/bazi_yangren_source.md` | 羊刃／飞刃起例（623 批）：书四处同句「禄前一位，惟五阳有之」（源L564／L403／L1768／L540），引擎 `YANG_REN` 五格与「禄前一位」机械全同、阴干 0 入库，飞刃＝羊刃之冲五格全同；但两表 code 零引注，且库内还有「阴干亦禄前一位」（第 863 行）与「阴干禄后」（第 869 行所斥）两说未登记 |
| `references/bazi_wenchang_source.md` | 文昌贵人起例一煞三源（622 批）：库内三套互相冲突（《命理探源》源L743 引《紫薇斗数》口诀／《三命通会》源L584／另一书表行），引擎 `WEN_CHANG` 与《命理探源》8 项可核全同、与《三命通会》仅 2 项相同，但表在 code 里**零引注**、registry 的 `source.quote` 只有天乙一句 ⇒ 同一 registry 条目下各表登记密度差两个数量级 |
| `references/bazi_yongshen_arbitration.md` | 用神三套口径与仲裁层（621 立，780 改名实）：`conclusion` 并列**格局（月令）／扶抑／调候**三套，书的主线只有一条——《子平真诠评注》源L121「八字用神，专求月令」＋源L347「月令，本也；外格，末也」；仲裁字段已改 `tiaohou_fuyi_conflict`，只比调候与扶抑，格局 `ji` 仍不进场；佐神在「主神一致」与「主神落忌」两分支对称参比；实证盘 壬午／戊寅／甲申／庚午（建禄格·偏弱 −2.3）标「主神分歧·佐神一致」 |
| `references/bazi_useful_gods_source.md` | 扶抑用神表三档固定组（620 批）：`useful_gods`／`taboo_gods` 只由强弱档驱动、basis 自称「扶抑用神通行口径」且 `strength.py` 全文零「源L」；书骨架有据（《滴天髓阐微》源L1615「旺则宜泄宜伤，衰则喜帮喜助」）但**紧接两条限缩 0 实现**（「然旺中有衰者存，不可损也」）、源L1158 任氏更**指名否定**「庸俗只知旺用泄伤，衰用帮助」、源L1454 给的是条件配对「印旺泄官宜财星，印衰逢财宜比劫」、源L157 命例旺极**反取同气**；最硬是**层间冲突**（620 登记、779 已解）——从格层已判「真从·从旺」的盘原被给出官杀／食伤／财为喜、印／比劫为忌，779 批改按「顺其势」：喜印／比劫、忌克泄耗；专旺五格与假从不扩 |
| `references/bazi_ji_table_source.md` | 忌神表逐格对书（619 批）：源L140 八分句是**一句话八个分句**、每句自带条件，而 `ji` 是**单值集合** ⇒ 印／食神／伤官／建禄**四格漏「煞」支**（煞只在 `cheng` 里、于是只能成）、**月刃格 `ji` 两项（食伤／财）书里一个字没有**（书的刃格败因是缺失型的「无官煞」）；十格只有财格与偏官格逐项对齐；实证两盘（庚子／戊子／甲子／丙寅 身强印重透煞、壬子／壬寅／甲寅／庚午 建禄透煞印）皆**书判败而引擎判成**，后者 basis 同句自写「成条件透:官杀；忌神透:印」 |
| `references/bazi_sha_ren_source.md` | 煞刃格「印透化煞」条（618 立／783 改）：原 `congrge.py` 写死「偏官格＋阳刃在支＋印透 ⇒ **破格**」排在成条件判定之前；书三处说印是喜／护——源L564「反喜财印」、源L146「带伤食，而重印以护之」、源L187「煞刃逢食，格之败也」。783 撤写死分支，改 `BC002.SHA_REN.YIN_HUA_SHA`：印透＋**无食伤**才破（ZP031 仍破格）；有食伤则按 L146 走救应（对照盘壬子／戊申／甲子／丁卯 783 后救应成格）。ZP031 引文仍靠豁免册、最长连续 6 字；359 例标签 0 翻转、金标未漂移 |
| `references/bazi_strength_weight.md` | 强弱层的权重盘点（617 批）：614 把 `strength` 登记成「全书唯一条件量」，本批回查它自己的判据——书只有一句总纲（源L1614「能知衰旺之真机」），引擎却是打分：藏干层位 1.0／0.5／0.25、比劫根气 1.0／0.25、得令 ±1.2、三合三会 +2.0、阈值 ±1.5，**六组常量零书证**（`strength.py` 全文「源L」0 命中、常量定义行无引注无 provenance）；会局加分是**唯一自标** `engineering_mapping` 的一项，其余六处沉默；敏感性实证——同一盘（癸亥／丙辰／甲子／乙丑）`JU_BONUS_W=2.0` 时**偏旺 2.55**、归零即**中和 0.55**，档位翻转为用神翻转；569 批「量纲不同」登记本批钉成断言 |
| `references/bazi_dingge_source.md` | 定格层：透干改取与会支并用（616 批）：回查三层判据的共同起点——`pattern` 只由一行得出（`PATTERN_BY_MONTH_GOD[month_main_god]`，`month_main_god`＝月支**本气**藏干十神），`strength.py` 里「透干／会支／会局／司令／兼格」**0 命中**，映射表十一键单值 ⇒ 结构上无兼格位；而书给两条改取路径并带原例——源L221「甲生辰月，透戊则用偏财，透癸则用正印，透乙则用月劫」「逢申与子会局，则用水印」「一透则一用，兼透则兼用」、源L150「不透甲而透丙…同知得以作主」、源L134 建禄月劫「必看四柱有无财官煞食透干会支，另取用神」；实证两盘（甲日辰月不透戊而透癸→仍判偏财格；甲日辰月申子辰会局→仍判偏财格并**按财格判破格**，格错则判词跟着错）；既有文档早有文字登记，本批补机器断言与代价取证 |
| `references/bazi_jiu_condition_source.md` | 救应层的三种手段与路径解结（615 批立、781 补）：书给三条路（透神／合去／会合解冲，源L146 皆逐字），引擎只做**透神**＋三处写死特判（财格 `he_sha`／印格 `he_cai`／建禄 `he_shang`），「会合」在 `congrge.py` **0 命中**；615 时**七格走不到**（`jiu ⊆ cheng` 且成条件先判）；**781 已解路径**——忌神透且救应透先判「救应成格」，通用路径扩到九格，伤官格保留「带煞透印成格」例外，财格两格加「忌+救时不先判成」的门；条件项与合去/会合仍未做。走到了仍不判条件：实证盘丙子／甲午／丙寅／己丑 判「救应成格」，而书要求「阳刃**用官煞**带伤食而重印以护之」，此盘无官煞、败段明写「阳刃无官煞，刃格败也」⇒ 书判败；附成／忌／救三层合账 |
| `references/bazi_pattern_jiu_layer.md` | 格局「救应」层回查（610 批）：源L146「何谓救应」逐格分句与引擎 `jiu` 的对照——**9 格 ⊆ 该格救法**，**成／忌／救三层全部出自《子平真诠评注》**（L136／L140／L146）；**伤官格两书互斥**（子平救＝**生财**，通会救＝**用印**且须去财，引擎取通会侧）；并登记**引注撑不住判据**——引擎伤官格挂的引注是《渊海子平》「伤官宜伤尽、要见官」，句里没有救应、没有印（**611 批更正**：该键零消费、不进报告，且该句属 `ji` 层例外而非救应证据；见 `bazi_yangren_ji_source.md`） |
| `references/bazi_gate_visibility.md` | 门可见性补强（602 批）：书证门自己有三个洞——① **附底本只认 `.dz.txt`**，本仓 5 份 provenance 指向 `.wikitext.txt`（《滴天髓》《滴天髓闡微》《穷通宝鉴》《神峰通考》《渊海子平》wikitext 版）**永远无法被声明**；② **书名→底本靠「provenance 文件名改后缀」推**，对上述 5 份**一律推错**（推出的名字在盘上不存在）⇒ 声明了也绑不上；③ **引文含「……」永远比不出来**（归一化保留省略号，而比对是整串包含）——文档里「长句只取两头」的常规写法全部落盲区。三处补上后：全仓可验 **491→500**、逐字命中 **500/500、判红 0**、**跨书锚点 8→0**、**真欠账 3→0**；连带清掉四份文档的旧欠账（其中《千里命稿》L2465 的 8 对／4 对明文因**折行排版从未被验过**，本批首次真核通过）。改门自带三条变异自证（退回任一处即红），**只改八字侧变体**（六爻侧是另一套实现，未动，零耦合照旧） |
| `references/bazi_basis_audit.md` | basis 引注全量核对与门禁盲区量化：`scripts/`＋`core/` **53** 个 basis 键（静态字面量 26／f-string 27），含《书名》17、带源L 10（全绿）、不含源L 7；`_REL_BASIS` 6 条**全不含源L** ⇒ **13 条结构上不可能被门检视**——门判据是《书名》＋源L＋「引文」三要素齐备，**缺源L 即整条不可见，哪怕带引号**，595／597／598 三处误引全在这 13 条里；十三条核对：误引 2（天克地冲→渊海／三会→通会）／字面失真 2（六冲六害同引一句，底本 L356「只·冲·穿」）／偏松 1（胎元实出命理探源 L563）／**掩盖同书矛盾 1**（渊海 L487「食神是男伤官是女」vs L549「伤官是子食神是女」相反，引擎取后者而 basis 只写书名）／成立缺源L 5（穷通 L11／精纪 L215／通会 L469+L470／滴天髓 L4275+L725／命理探源 L192，逐字全中）／正面 1（童子煞 verified=false）；**一处反转**：天干合「只举三对」实测**引注精确**（wikitext 七、天干节内甲己 0／乙庚 0／丙辛 1／戊癸 2／合壬 2），问题只在**不可回验**（节名不一致＋dz 无标题＋无源L 三条叠加）；3 类变异自证均判红（599 批）。**600 批已按 §十.3 收口**：13 条盲区补 12 条（带源L 10→16、不含 7→1，仅童子煞无书证不代填），两处误引改正（天克地冲→滴天髓 L7508／三会→千里命稿 L2459）、六冲六害拆句改回底本真形、女命子星两说并列；门可见锚 **137→158**（带引文 89→110，0 判红）；金标机械 b767→c44a／措辞 c2b1→c645，**遮蔽全部 basis 后 40 例 conclusion 哈希不变（0349936d5e28347f）⇒ 零行为变更**（600 批） |
