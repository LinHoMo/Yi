# 报告层「算了不印」审计：analyze 33 键中 29 键进读者面，question 零读取（636 批；790／803／808／816／817 批同步）

> 本批是**交付路径审计**，不涉古籍引文，故不声明底本（书证门按「非书证型文档」整篇不检视）。
> 机器断言：`bazi/tests/report_layer_audit_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，4 组）。
> **键数与读者数以 `python bazi/tests/report_layer_audit_test.py` 门内实跑为准**（§六.6：不拄快照）；
> 下文表格是 636 批那张表的**读者面快照**（当时 analyze 29 键），后续批次只改判据与键面、未重排该表。
> 现行键面真源是 `CONTRACT.md` §四 与 `bazi/data/rules/layer_contract.json`。
> 817 批同步：816 批新增 `time_input` 后 analyze 33 键中 **29 键有交付读者、1 键零读取（question）、
> 3 键工程元数据（warnings／rule_set_version／lineage）不进读者面**——这才是现行口径，旧标题「29 键里 1 键零读取」
> 把「总量」与「读者面」混成一个数，已按实跑改正。

## 一、读者面 29 键 × 五个消费者

按字面量计数（`narrate.py`／`render.py`／`xiang.py`／`pattern.py`／`eval/evaluate.py`），实跑：

| 键 | 计数 | 谁读（narrate／render／xiang／pattern／eval） |
|---|---|---|
| `pillars` | 16 | 2／3／1／0／10 |
| `dayun` | 14 | 6／3／0／0／5 |
| `strength` | 11 | 3／3／0／0／5 |
| `tiaohou` | 10 | 1／2／0／0／7 |
| `shensha` | 9 | 1／2／0／0／6 |
| `chart_summary` | 9 | 6／3／0／0／0 |
| `input_status` | 6 | 2／4／0／0／0（789 批新增三态输入警告键） |
| `factors` | 6 | 1／2／2／0／1 |
| `conclusion` | 5 | 1／4／0／0／0 |
| `bing_yao` | 3 | 1／1／1／0／0 |
| 其余 14 键（`dayun_ming_yindong`／`dayun_cheng_bai`／`female_fu_zi`／`liu_yue`／`liunian_ming_yindong`／`pillar_relations`／`san_hui`／`tai_yuan`／`ten_god_combos`／`tian_ke_di_chong`／`tong_guan`／`xiang`／`xiao_yun`／`xunkong`） | 各 2 | 多为 narrate 1／render 1 |
| `birth` | 1 | 0／0／1／0／0 |
| `calendar_policy` | 1 | 0／1／0／0／0（790 批审计视图读入版本信息段） |
| `discipline` | 1 | 0／1／0／0／0（790 批审计视图读入版本信息段） |
| `profile` | 2 | 0／2／0／0／0（803 批三视图读入：summary／audit 印 id+source，evidence 印 decisions 计数） |
| **`question`** | **0** | 无 |

**28 键有读者，1 键交付路径零读取。**

## 二、零读者键的性质

### ① 元数据，不印属合理（现行只剩 `question`）

| 键 | 取值（实证盘） | 用途 |
|---|---|---|
| `question` | `"命局排盘"` | 输入回显 |

只为键面完整性与冒烟测试存在，没有交付读者是设计如此。

> **790 批追记**：`calendar_policy`（`{"boundary": "day", "zi_hour": "same-day"}`，历法口径）与
> `discipline`（`"bazi"`，学科名）原属本组零读者；790 批报告审计视图起由 `render.py` 读入版本信息段，
> 不再是零读者。
>
> **803 批追记**：`profile`（`{"id", "source", "implemented", "decisions"}`，口径选择元数据块）
> 原列本组零读者元键；803 批起 `render.py` 读入三视图——`render_summary`／`render_audit` 经
> `_profile_brief` 印 `口径：{id}（来源：{source}）`，`render_evidence` 经
> `_profile_decisions_count` 印 `口径决策：{n} 条分歧登记`，转为有读者键，不再列零读者元键。

### ② `ming_shen_gong` 是第二份副本（本批发现的真问题；**638 批已处置删除**）

> **638 批追记**：本批（636）诊断出的第二份副本已于 638 批删除——`analyze` 顶层不再输出该键
> （键面 28 → 27、白名单同步、CONTRACT §四 表同步），chart 层仍产、`chart_summary` 命身宫仍印，
> 正文一字不差。以下四条结论保留为**当时读数**；现行状态见
> `references/bazi_ming_shen_gong_single_source.md`。

`analyze` 同时输出两份命身宫：

```
chart_summary["命宫"] = {"branch": "酉", "ganzhi": "己酉", "nayin": "大驿土"}
chart_summary["身宫"] = {"branch": "卯", "ganzhi": "癸卯", "nayin": "金箔金"}

ming_shen_gong["ming_gong"] = {"branch": "酉", "ganzhi": "己酉", "nayin": "大驿土"}
ming_shen_gong["shen_gong"] = {"branch": "卯", "ganzhi": "癸卯", "nayin": "金箔金"}
```

**逐项相同**。而 `narrate.py` 印的是 `chart_summary` 那份（`_gong_text(s.get('命宫'))`，`s`＝`chart_summary`）。

所以命身宫的状态是：**算了、也印了，但同一信息存两次、只有一处进报告**。这与 635 批天干十诗三副本是**同一类病**（重复存储、单一读者），只是出现在报告层而不是数据层。

风险同理：改 `ming_shen_gong` 不改 `chart_summary` 即静默漂移，而报告只反映后者。

## 三、本批不改代码

- 收掉 `ming_shen_gong`：动 `analyze` 输出键面＋CONTRACT／`layer_contract.json` 白名单（AGENTS §二：改层界须同批改 CONTRACT.md＋JSON＋CHANGELOG）；
- 或让报告改读 `ming_shen_gong`：动 narrate 取数路径。

两者都跨层，须先裁。本批只把读者面量准、锁进测试。

## 四、机器断言

`bazi/tests/report_layer_audit_test.py` 四组：

1. **读者面**：读者面白名单 29 键（analyze 33 键 − 3 个工程元数据 − `question`）；零读者键集恰为 `{question}`；`question` 必须仍是零读者且仍在输出（区分"没算"与"算了不印"）；
2. **profile 三视图读取（803 批）**：`profile` 必须仍被 analyze 生产；summary／audit 视图出现
   `口径：{id}（来源：{source}）`（id+source），evidence 视图出现 `口径决策：{decisions 条数} 条分歧登记`；
3. **命身宫双源**：`chart_summary.命宫/身宫` 与 `ming_shen_gong.ming_gong/shen_gong` 的 `branch`／`ganzhi`／`nayin` 逐项相同；`narrate` 读的是 `chart_summary` 那份、**不得出现 `ming_shen_gong`**；
4. **变异自证**：往消费者文本注入一个读数（计数须非 0）、改 `ming_shen_gong` 分支（两处一致须破）、复查零读者集合仍含 `ming_shen_gong`——只改内存不落盘。

零行为变更：不碰 `analyze.py`、不碰 `narrate.py`；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。

## 五、登记待裁

1. **`ming_shen_gong` 与 `chart_summary.命宫/身宫` 留哪个**：留后者（不动报告）、删前者；或反向；
2. 若删顶层键，须按 §二 同步改 `layer_contract.json` 白名单与 CONTRACT.md 的键面描述；
3. `question` 这个元数据键要不要在 `_meta`／契约注释里写明「仅供追溯、不进交付」。
