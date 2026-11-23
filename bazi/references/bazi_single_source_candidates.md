# 「同值多存」清单：四组纯副本＋四组投影，唯一可无争议删除的是 `ming_shen_gong`（637 批）

> 本批是**结构清单批**，只做清点与处置判断，不改代码、不引古籍，故不声明底本。
> 机器断言：`bazi/tests/single_source_candidates_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，4 组）。
> 逐项证据来源：633（`dayun` 键名断链）、635（天干十诗三副本）、636（命身宫两副本）。

## 一、`chart_summary` 九个子项全部是顶层键的副本或投影

实证盘：壬子／壬辰／丁酉／甲辰，男。

### 纯副本（同形同值，可直接判等）

| chart_summary | 原键 | 值 | 读者 |
|---|---|---|---|
| `空亡` | `xunkong` | `["辰","巳"]`（同一 list） | summary 9／xunkong 2 |
| `强弱` | `strength.strength` | `"偏弱"` | summary 9／strength 11 |
| `格局` | `strength.pattern` ＝ `conclusion.pattern` | `"伤官格"`（**三处同值**） | summary 9／strength 11／conclusion 5 |
| `命宫`／`身宫` | `ming_shen_gong.{ming_gong,shen_gong}` | 三分支 dict 逐项相同 | summary 9／**ming_shen_gong 0** |

### 投影（异形同源，须经映射）

| chart_summary | 源 | 映射 | 可逆性 |
|---|---|---|---|
| `四柱` | `pillars[i].ganzhi` | dict → `"壬子/壬辰/丁酉/甲辰"` | 可逆（干支串为原子） |
| `日主` | `pillars.day.stem` | → `"丁"` | 可逆 |
| `喜用` | `conclusion.useful_gods` | `["印","比劫"]` → `"印、比劫"`（顿号拼接） | **不可逆**：神名若含顿号则无法还原 |
| `胎元` | `tai_yuan.ganzhi` | 结构体 → `"癸未"`（**丢掉 basis 与书证**） | 部分丢失 |

## 二、处置判断（三种归并、两种保留）

### 可无争议删除：`ming_shen_gong`（本批唯一）

零读者，且内容与 `chart_summary.命宫/身宫` 逐项相同。删除后：narrate 不受影响（它读 summary）、评分不受影响（该键不在 WEIGHTS）、仅 `analyze` 键面与 `layer_contract.json` 白名单需同步。

### 需要定"谁是唯一真源"：`空亡`／`强弱`／`格局`

三组**两处都有读者**（summary 供报告、顶层供评分），删任一份都会打断一条路径。可行做法只有一种：**保留顶层为真源，summary 改为"由顶层派生"并注明是投影**——这本来就是它的实际状态，缺的只是**登记**。若不加登记，改顶层不改 summary 即静默漂移（今天恰好一致）。

### 建议保留原样：`格局` 的三处

`strength.pattern` 与 `conclusion.pattern` 同值，是"引擎判据值"与"叙述结论值"的分层设计（一层管算、一层管说）。两处并存有语义理由，但应在契约里写明 `conclusion.pattern` 是 `strength.pattern` 的**只读投影**，不得独立赋值。

### 建议保留原样：四组投影

`四柱`／`日主`／`喜用`／`胎元` 的 dict→str 转换是**报告直印需要**。若改成报告层读顶层再映射，等于把现在藏在 `analyze` 的投影逻辑搬到 `narrate`，分层反而更差。

但 `喜用` 的顿号拼接是**有损**的：只要有一个神名含顿号就无法还原。修法不是改存储，而是把 summary 的 `喜用` 改成 list（与 `useful_gods` 同形），由报告层自己拼——这条最小、收益明确。

## 三、清单汇总（六项候选）

| # | 重复项 | 份数 | 类型 | 处置 | 影响面 |
|---|---|---|---|---|---|
| 1 | `ming_shen_gong` ↔ `chart_summary.命宫/身宫` | 2 | 纯副本 | **删顶层**（唯一零读者） | analyze 键面＋白名单 |
| 2 | `空亡` ↔ `xunkong` | 2 | 纯副本 | 登记"summary 为投影" | 无（仅登记） |
| 3 | `强弱` ↔ `strength.strength` | 2 | 纯副本 | 同上 | 无 |
| 4 | `格局` ↔ `strength.pattern` ↔ `conclusion.pattern` | 3 | 纯副本 | 登记"conclusion 为只读投影" | 无 |
| 5 | 天干十诗三副本（635） | 3 | 纯副本 | **删 chapter 层两份**（零读者） | `_DTS` 结构 |
| 6 | `expected.dayun` ↔ 评分器 `dayun_direction/start_age`（633） | 2 套键名 | **断链** | 二选一：拆案例键或删死分支 | 评分面（须声明新旧读数不可比） |

**前五项是"同样的东西存了几份"，第 6 项是"两边键名对不上"**——性质不同，处置也不同：前者删多余副本、后者必须二选一并动评分口径。

## 四、本批不改代码

1／5 项删除零读者副本，仍要动 `analyze` 键面与 `layer_contract.json` 白名单（§二：改层界须同批改 CONTRACT.md＋JSON＋CHANGELOG）；
2／3／4 项只需登记即可生效，但位置在契约文件里，同样属于"改文档即改判据"的范畴；
6 项动评分面，按 §四.4 须声明新旧读数不可比。

四类都要先裁。

## 五、机器断言

`bazi/tests/single_source_candidates_test.py` 四组：

1. **纯副本**：`chart_summary` 恰九子项；`空亡`＝`xunkong`、`强弱`＝`strength.strength`、`格局` 三处齐一、`命宫/身宫` 与 `ming_shen_gong` 三分支逐项相同；
2. **投影**：`四柱`＝各柱 `ganzhi`、`日主`＝`pillars.day.stem`、`喜用` 为字符串且＝`"、".join(useful_gods)`（同时锁住"有损"这一形态）、`胎元`＝`tai_yuan.ganzhi`；
3. **读者面**（门内实跑计数，决定"能不能简单删"）：`chart_summary` 9／`strength` 11／`xunkong` 2／`ming_shen_gong` 0／`conclusion` 5／`tai_yuan` 2／`pillars` 16；
4. **变异自证**：改 `chart_summary.空亡`（应与 `xunkong` 不等）、改 `conclusion.pattern`（三处应不齐）、注入 `ming_shen_gong` 读数（计数应非 0）——只改内存不落盘。

零行为变更：不碰 `analyze.py`、不碰 `narrate.py`、不碰数据；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。

## 六、登记待裁（六项处置）

1. `ming_shen_gong` 删不删（本批结论：唯一可无争议删）；
2. `空亡`／`强弱` 是否在契约里写明"summary 为投影"；
3. `conclusion.pattern` 是否登记为 `strength.pattern` 的只读投影；
4. 天干十诗 chapter 层两份删不删；
5. `喜用` 是否改成 list（修有损投影）；
6. `dayun` 双端断链按 633 的四种方案之一收口。

## 七、638 批执行追记

清单第 1 项已落地：`ming_shen_gong` 从 `analyze` 顶层删除（键面 28 → 27、白名单与 CONTRACT §四
表同步、chart 层计算保留、正文一字不差）。详见 `references/bazi_ming_shen_gong_single_source.md`。
上表第 2–6 项仍待裁。

