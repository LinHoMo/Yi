# 六爻口径 Profile 与异说注册面（第七百九十五批）

> 本文件是 `data/rules/schools.json` 与 `data/rules/divergences.json` 的说明版，机械注册表为真源；
> 两表由本批首次建立，不复制既有真源条目——每条分歧以 `external_ref` 指回
> `data/rules/domain/adjudications.json` 或 `data/rules/open_conflict.json`。
>
> **口径纪律**：`status: registered` 的口径**当前引擎未实现**，登记不等于已支持；
> 选择未实现口径时 CLI 须 rc=2 报错，不得静默回落默认（契约第七百九十七批落地）。
> 仓库内分数一律是古籍案例对齐分，衡量引擎输出与古籍案例要点的吻合度，**不代表现实预测命中率**。

## 一、Profile 清单

| Profile ID | 书名/口径 | 状态 | 取向要点 |
|---|---|---|---|
| `liuyao.profile.zengshan_yelhe` | 本仓现行实现（《增删卜易》野鹤口径为主，多书合成） | implemented（默认） | 旬空采增删简化；冲散从旺相论；三合空破待填待冲；月破救法条件化；应期以用神取支为纲 |
| `liuyao.profile.huozhulin` | 《火珠林》麻衣道者传统一系 | registered（未实现） | 行人归期取三合日的例外 |
| `liuyao.profile.huangjince` | 《黄金策》口径 | registered（未实现） | 空亡为重、冲散为轻 |
| `liuyao.profile.yimao` | 《易冒》专题研究口径 | implemented（研究用） | 动爻受日冲，临月建与动空免散。动空另辨月破及绝冲 |
| `liuyao.profile.yiyin` | 《易隐》曹九锡口径 | registered（未实现） | 占坟以官鬼为亡人 |

## 二、默认口径（implemented）所本

默认 profile 的每条取向都指回注册表中已裁决条目，书证锚点可在 `data/sources/` 对应行回验：

| 分歧 ID | 默认取向 | 书证位置 |
|---|---|---|
| `liuyao.xunkong_variants` | 真空/假空互斥判定（增删简化，不采十一类名目） | `data/sources/zengshan_buyi_dz.dz.txt#L643`，锚点「非比休囚之真空」 |
| `liuyao.clash_scatter_weight` | 旺相冲不破、休囚始论散 | `data/sources/zengshan_buyi_dz.dz.txt#L692`，锚点「旺相者冲之愈强」 |
| `liuyao.sanhe_empty_break` | 空破待填/待冲，不以空破即废 | `data/sources/zengshan_buyi_dz.dz.txt#L767`，锚点「待填满之日月成之」 |
| `liuyao.month_break_day_stem` | 月破救法条件化（临日建/日合/日辰生扶，忌神动伤用例外） | `data/sources/zengshan_buyi_dz.dz.txt#L708`，锚点「临日建而不破」 |
| `liuyao.huaxtui_xingren_gui` | 行人归占化退归志层（双轨实装） | `data/sources/zengshan_buyi_dz.dz.txt#L1246`，锚点「兄动化退，已有归志」 |

## 三、《易冒》专题研究口径

用 `python scripts/analyze.py chart.json --compare-profile liuyao.profile.yimao` 对同一张原盘分别推演。单用研究口径可将参数换成 `--profile liuyao.profile.yimao`。评测器 `eval/evaluate.py` 接受相同的 `--profile`。

共用装卦、历法、五行关系及现代问法归类。独立链路在 `scripts/yimao.py`，规则释义按触发编号从审定索引读取。研究范围为财项、文书、试文、仕途、主体明确的营谋。取用、伏藏、日月、动变、分档和刻期分别记录，日期只用于核实进度。多现取舍冻结，仅列候选。缺用时一至五世查本宫，其他伏法与缺少题类依据时停止主判。用爻状态归并、日期排序和现代职业类比属项目研究，发行资格须另验。

## 四、已登记未实现口径（registered）

下列口径供后续研究，每条 decision 都指向
`data/rules/divergences.json` 中与默认分支不同的一侧。

### `liuyao.profile.huozhulin`（《火珠林》）

- `liuyao.sanhe_empty_break` 的该处依据限于行人归期取三合日，其他三合空破取法未定。定位见 `data/sources/huozhulin_dz.dz.txt#L244`。

### `liuyao.profile.huangjince`（《黄金策》）

- 分歧：`liuyao.clash_scatter_weight`——取向「空亡为重、冲散为轻」，与默认「旺相冲不破」分支不同。
- 书证：`data/sources/zengshan_buyi_dz.dz.txt#L852`，锚点「黄金策以空亡为重」（《增删》转述）。

### `liuyao.profile.yiyin`（《易隐》）

- 分歧：`liuyao.oc005_grave_usegod`——取向「占坟以官鬼为亡人」，与现行覆盖层「世爻为穴」分支不同。
- 书证：`data/sources/yiin_dz.dz.txt#L1513`，锚点「鬼为亡人」。

## 五、异说分类口径

`data/rules/divergences.json` 每条分歧标注 `kind` 与 `status`，定义见该表头部：

- `school_dispute`：确有独立起法/取法/判据/吉凶方向差异；
- `version_variance`：不同底本/刻本内容不同，非流派差异；
- `source_corruption`：底本讹字/脱文/异体，非规则分歧；
- `wording_variance`：同一规则的不同表述/异名，非实质分歧；
- `unclassified`：真不确定，仅在 `status: open` 且 `needs_review: true` 时使用。

状态映射：`settled_by_source`（书证可定，引擎按书证实现）、`settled_by_engine`（引擎已定且测试钉死）、
`frozen_by_user`（owner 明确冻结/结案维持现状）、`open`（未决/待裁，不选边）。

## 六、边界与未实装说明

- 注册面只登记分歧与取向，**不新增断法、不改引擎**；未实装分支的书证缺口与框架级原因，
  逐条写在对应条目的 `decision_note` 与原裁决表 `note` 中。

### 6.1 待补书证清单（批次 813 核对，均保持 open）

下列条目现有书证只够单案或概念源，缺通则性书证；缺口按「缺哪本书/哪一节/哪种版本」逐条登记，
补到书前不机械化、不抬入候选、不写私有分支。断语字面量不进 `.py`，本清单仅为书证注记。

| 条目 ID | 现有书证覆盖面 | 缺口（待补书证） |
|---|---|---|
| `liuyao.xiangfa_duan_guiqi` | WS001 单实案：六神临身象＋出空应期归 | 缺象法断归期的多实案；《增删卜易》总论章或《卜筮正宗》/《易隐》六神临身象→应期归的通则书证 |
| `liuyao.bianyao_usegod` | WS040 单例：变出之爻作用神、日月冲世作财来 | 缺「变出之爻作用神」通则书证（《增删》总论或他源纳甲通则章）＋多实案；现变爻不作用神为既有通则 |
| `liuyao.tiantim_heri_track` | WS019 单实案：旺极晴神入墓日反应雨 | 缺「收藏日变天/旺极入墓日反雨」通则书证；通用占雨父爻轨已实现，反断轨未实现 |
| `liuyao.yuanshen_rootless` | dz L561 三锚点：用神无根、元神难生 | 缺「用神无根、元神难生」折扣幅度与条件（旺衰门/占类域限）逐字句；该案未入任何 split |
| `liuyao.shibang_block_track` | dz L747 三锚点；忌神合绊轨已计价 | 缺世用自身被合绊的减分幅度，及出行/动身题类域限通则句；世用被绊减分轨未实装 |
| `liuyao.shikao_usegod_dual` | dz L456 官鬼爻＋wikitext 两例官星持世 | 缺官星持世轨（功名/试考）通用域限通则书证；拟改试考族词典须 owner 批（伤 WS012 同族书证） |
| `liuyao.direction_usegod_dual` | dz L436 世爻轨＋wikitext L1393 应爻官星 | 缺应爻官星生世轨（出行/赴任）通则书证；改词典伤 WSD019 世爻轨同 split 书证 |
| `liuyao.douqin_zisun_track` | wikitext L3616 单案 WSD023：斗禽子孙持世 | 缺斗禽/斗蟋蟀娱乐题多实案＋子孙为我方的通则书证；与斗殴兄弟轨语义相反，不可并轨 |
| `liuyao.youshen_guan_track` | wikitext L3981 两锚点，单案 WSD027 | 缺忧象断/病象断题面识别通则，及官鬼持世忧神轨在自身/兄弟/妻之外的域限书证；觉子边界注本身即适用域限制 |
| `liuyao.sanxing_yingqi_track` | dz L831/L823/L935，单案 ZD029 | 缺三刑入应期候选的通用章书证；书内自认低频（数十年一卦），现不抬入候选阶梯 |
| `liuyao.six_break_evidence` | 京房易传 L43 概念源；卜筮正宗 L120 目录行、L122-123 对照表对子 | 缺《卜筮正宗》正文六破条目；他源《火珠林》/《易隐》/《易冒》/《京房易传》相破计价（幅度、旺衰门、久远占适用性）逐字句。得书后按书证重估幅度与条件；证伪撤除或改幅度再交 owner |

- `liuyao.oc008_cross_dup_shadow` 是**评分口径影子键**（同案跨底本重复对拍），不是断法流派；
  默认主评分仍为 `all`，主切须 owner 单独授权并声明历史读数作废。
- 本文件不引用案例库；案例名仅在引擎/评测侧备查，解读交付前不打开、不类比。
