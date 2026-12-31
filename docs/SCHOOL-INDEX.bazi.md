# 八字（bazi） 流派 / 异说分类索引

> 本文件由 `devkit/build_school_index.py` 机械生成，勿手改；真源为 `bazi/data/rules/divergences.json` 与 `bazi/data/rules/schools.json`。候选线索见 `devkit/school_research.json`。
> 索引只登记结构口径与书证位置；古籍案例对齐分不等于现实预测命中率，医疗、法律、投资与重大决策以专业意见为准。

## 默认口径与计数

- 默认 profile：`bazi.profile.engine_default`
- 注册 profile：5（已实现 2 / 登记待办 3）
- 异说条目：26（engine 已实现 23 / open 未决 9）
- 按 kind 计数：流派之争 `school_dispute` 16，版本异文 `version_variance` 3，底本讹脱 `source_corruption` 1，措辞口径 `wording_variance` 6，未分类待裁 `unclassified` 0

## 一、共享层定义

| kind | 含义 |
|---|---|
| `school_dispute` | 流派之争 |
| `version_variance` | 版本异文 |
| `source_corruption` | 底本讹脱 |
| `wording_variance` | 措辞口径 |
| `unclassified` | 未分类待裁 |

- status：`settled_by_engine` 引擎已落地、`settled_by_source` 书证已裁、`frozen_by_user` 用户冻结、`open` 未决（待书证/实现补齐）。
- profile `status`：`implemented` 已进引擎；`registered` 仅登记备选，未实现。

## 二、流派层 profile

| profile | 名称 | 状态 | 默认 | 决策数 | 覆盖范围 |
|---|---|---|---|---|---|
| bazi.profile.engine_default | 本仓现行实现（多书合成，按 rule_registry 逐项取书） | implemented | 是 | 26 | 调候、格局成败、从格/化格、神煞、大运、行运引动、强弱扶抑 |
| bazi.profile.qianli_minggao | 《千里命稿》专题研究口径 | implemented（专题研究） | 否 | 1 | 强弱扶抑、月令取格、八格取用、从格/化格、神煞、大运、流年 |
| bazi.profile.sanming_tonghui | 《三命通会》断语口径（登记未实现） | registered | 否 | 1 | 岁运吉凶 |
| bazi.profile.shenfeng_tongkao | 《神峰通考》驳煞一路（登记未实现） | registered | 否 | 2 | 神煞 |
| bazi.profile.yuanhai_ziping | 《渊海子平》口径（登记未实现） | registered | 否 | 1 | 神煞 |

### 第二口径候选研究

研究线索按底本物理行标记，包含专占、注解或例示。各组须另核适用条件与例外。

| 候选与底本 | 强弱 | 格局 | 喜用 | 岁运 | 差异与验证 | 缺口 |
|---|---|---|---|---|---|---|
| `bazi.profile.qianli_minggao` `library/books/bazi/qianli_minggao_dz.dz.txt` | 965、968、978、989、1014 | 1379、1380、1512、1746、1795 | 1596、1597、1650 | 287、1917、1919 | 1321、1322 行另分阴干见刃。同盘测试中四柱与首运相同，月刃格改取正财格，交运时刻有别。 `bazi/tests/report_views_test.py` 的 `test_profile_comparison_runs_each_branch_and_reports_limitations` | B010 限专题。中间强弱、调候、复合格局及正官以外成败仍缺完整规则，七字过半的分界须独立验证。 |
| `bazi.profile.sanming_tonghui` `library/books/bazi/sanming_tonghui_dz.dz.txt` | 254、347 | 1599、1656、1657 | 347、1600、1601 | 346、347、348 | 359 行论征太岁。默认口径标结构，原书另有岁运条件与判断。 | 须区分征太岁、真太岁与运岁解救条件，逐组落实和独立验证。 |
| `bazi.profile.shenfeng_tongkao` `library/books/bazi/shenfeng_tongkao_dz.dz.txt` | 41、44、45、50 | 1495、1496、1692 | 39、40 | 1310、1312 | 25 行质疑日贵等说。默认口径仍列神煞。 | 病药、旺弱与格局的先后次序和例外待核，尚缺独立执行与反例验证。 |
| `bazi.profile.yuanhai_ziping` `library/books/bazi/yuanhai_ziping_dz.dz.txt` | 56、1252 | 1019、1334 | 164、240 | 84、2445 | 403 行举甲禄前取刃。阴干取刃方向仍须另证。 | 须查清阴干例证与各格用法的反例，逐组建立独立推演和验证。 |

每组须核对已审书证、执行规则、同盘测试和独立样本。候选须有应一致及实质差异的实例，调参集与保留集分列核分。冻结、未决或实现缺口会阻断排名。直接书证 35 分、主干覆盖 30 分、实质差异 20 分、可执行与独立验证 15 分。每项按有验收凭据的组数除以四计分，同分按口径编号升序排列。

正式候选排序：尚无符合条件的第二口径。

## 三、异说清单（按 kind 分组）

### 流派之争 `school_dispute`（16）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| bazi.changsheng.huotu_vs_shuitu | 引擎已落地 | bazi/references/bazi_changsheng_liangpai.md#L17（丙火、戊土长生俱在寅） | strength、pillars | 是 | bazi.profile.engine_default |
| bazi.congge.congsha_threshold | 引擎已落地 | bazi/references/bazi_open_conflicts_for_decision.md#L26（从煞） | conclusion | 是 | bazi.profile.engine_default |
| bazi.congge.congwang_congqiang_xiji | 引擎已落地 | bazi/references/bazi_open_conflicts_for_decision.md#L20（从旺／从强） | conclusion、strength | 是 | bazi.profile.engine_default |
| bazi.pattern.cheng_tiaojian_fuliu | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L17（格局成条件） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.chengbai_level_boundary | 用户冻结 | bazi/references/bazi_open_conflicts_for_decision.md#L28（书判贫／无成） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.jiuying_huishe | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L18（救应） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.sfc_guijie_gap | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L29（书判贵命） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.shangguan_ji_tiaojian | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L16（伤官格） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.sharen_yin_huasha | 引擎已落地 | bazi/references/bazi_open_conflicts_for_decision.md#L15（煞刃格） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.smt001_buge | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L30（不成格） | conclusion | 否 | bazi.profile.engine_default |
| bazi.pattern.yueren_condition_taboo | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L14（月刃格忌神） | conclusion | 是 | bazi.profile.engine_default |
| bazi.shensha.boshi_rejection | 引擎已落地 | bazi/data/rules/rule_registry.json#L121（原取名之不据理出） | shensha | 是 | bazi.profile.engine_default |
| bazi.tianke_dichong.jixiang_opposite | 引擎已落地 | bazi/references/bazi_tianke_dichong.md#L51（最凶者天克地冲） | tian_ke_di_chong | 是 | bazi.profile.engine_default |
| bazi.tianyi.yuezhi_qian_vs_yiyin | 引擎已落地 | bazi/references/bazi_shensha_luopan.md#L68（天医 卯辰巳午未申） | shensha | 是 | bazi.profile.engine_default |
| bazi.yangren.yin_stem_schools | 引擎已落地 | bazi/references/bazi_shensha_ganxi.md#L44（泥于禄前一位为刃之说） | shensha | 是 | bazi.profile.engine_default |
| bazi.yongshen.arbitration_tiaohou_fuyi | 引擎已落地 | bazi/references/bazi_yongshen_arbitration.md#L13（八字用神，专求月令） | conclusion、tiaohou、strength | 是 | bazi.profile.engine_default |

### 版本异文 `version_variance`（3）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| bazi.guchen_guasu.shenfeng_yimen | 引擎已落地 | bazi/references/bazi_shensha_fangju.md#L52（申酉戌人嫌丑未） | shensha | 是 | bazi.profile.engine_default |
| bazi.huage.zhenhua_two_editions | 引擎已落地 | bazi/references/bazi_congge_huage.md#L178（不遇壬癸甲乙庚） | conclusion | 是 | bazi.profile.engine_default |
| bazi.tiaohou.kongge_season_fill | 书证已裁 | bazi/references/bazi_open_conflicts_for_decision.md#L21（调候空格） | tiaohou | 是 | bazi.profile.engine_default |

### 底本讹脱 `source_corruption`（1）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| bazi.source.wujia_corruption | 未决 | bazi/references/bazi_open_conflicts_for_decision.md#L27（戊甲） | conclusion | 否 | bazi.profile.engine_default |

### 措辞口径 `wording_variance`（6）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| bazi.nayin.alias_policy | 引擎已落地 | bazi/references/bazi_nayin_alias_policy.md#L28（又曰神龙之火） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.chengbai_three_tier | 用户冻结 | bazi/references/bazi_open_conflicts_for_decision.md#L25（成败三档口径） | conclusion | 是 | bazi.profile.engine_default |
| bazi.pattern.ming_kou_jing | 用户冻结 | bazi/references/bazi_open_conflicts_for_decision.md#L23（格名口径） | conclusion | 是 | bazi.profile.engine_default |
| bazi.sanhui.term_four_senses | 未决 | bazi/references/bazi_sanhui.md#L147（会者，三会也，申子辰之类） | san_hui | 是 | bazi.profile.engine_default |
| bazi.sanxing.mingnao_duidiao | 引擎已落地 | bazi/references/bazi_sanxing.md#L66（为恃势之刑） | pillar_relations | 是 | bazi.profile.engine_default |
| bazi.tianchong_diji.term_four_senses | 未决 | bazi/references/bazi_tianke_dichong.md#L189（天干地支大运与元命相冲击） | tian_ke_di_chong | 否 | bazi.profile.engine_default |

### 未分类待裁 `unclassified`（0）

（无）

## 四、未决清单（status=open）

| id | kind | 书证 | 受影响字段 | profile |
|---|---|---|---|---|
| bazi.pattern.cheng_tiaojian_fuliu | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L17（格局成条件） | conclusion | bazi.profile.engine_default |
| bazi.pattern.jiuying_huishe | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L18（救应） | conclusion | bazi.profile.engine_default |
| bazi.pattern.sfc_guijie_gap | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L29（书判贵命） | conclusion | bazi.profile.engine_default |
| bazi.pattern.shangguan_ji_tiaojian | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L16（伤官格） | conclusion | bazi.profile.engine_default |
| bazi.pattern.smt001_buge | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L30（不成格） | conclusion | bazi.profile.engine_default |
| bazi.pattern.yueren_condition_taboo | school_dispute | bazi/references/bazi_open_conflicts_for_decision.md#L14（月刃格忌神） | conclusion | bazi.profile.engine_default |
| bazi.sanhui.term_four_senses | wording_variance | bazi/references/bazi_sanhui.md#L147（会者，三会也，申子辰之类） | san_hui | bazi.profile.engine_default |
| bazi.source.wujia_corruption | source_corruption | bazi/references/bazi_open_conflicts_for_decision.md#L27（戊甲） | conclusion | bazi.profile.engine_default |
| bazi.tianchong_diji.term_four_senses | wording_variance | bazi/references/bazi_tianke_dichong.md#L189（天干地支大运与元命相冲击） | tian_ke_di_chong | bazi.profile.engine_default |
