# 报告层「算了不印」审计：28 键里 4 键交付路径零读取，命身宫存两份（636 批）

> 本批是**交付路径审计**，不涉古籍引文，故不声明底本（书证门按「非书证型文档」整篇不检视）。
> 机器断言：`bazi/tests/report_layer_audit_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，3 组）。

## 一、28 键 × 五个消费者

按字面量计数（`narrate.py`／`render.py`／`xiang.py`／`pattern.py`／`eval/evaluate.py`）：

| 键 | 计数 | 谁读 |
|---|---|---|
| `pillars` | 14 | narrate 2／render 1／xiang 1／eval 10 |
| `dayun` | 11 | narrate 6／eval 5 |
| `strength` | 8 | narrate 3／eval 5 |
| `tiaohou` | 8 | narrate 1／eval 7 |
| `shensha` | 7 | narrate 1／eval 6 |
| `chart_summary` | 6 | narrate 5／render 1 |
| `factors` | 4 | narrate 1／xiang 2／eval 1 |
| `bing_yao` | 2 | narrate 1／xiang 1 |
| 其余 16 键（`birth`／`conclusion`／`dayun_ming_yindong`／`dayun_cheng_bai`／`female_fu_zi`／`liu_yue`／`liunian_ming_yindong`／`pillar_relations`／`san_hui`／`tai_yuan`／`ten_god_combos`／`tian_ke_di_chong`／`tong_guan`／`xiang`／`xiao_yun`／`xunkong`） | 各 1 | 各 1 处（多在 narrate） |
| **`calendar_policy`** | **0** | 无 |
| **`discipline`** | **0** | 无 |
| **`question`** | **0** | 无 |
| **`ming_shen_gong`** | **0** | 无 |

**24 键有读者，4 键交付路径零读取。**

## 二、四个零读者键分两类

### ① 元数据，不印属合理

| 键 | 取值（实证盘） | 用途 |
|---|---|---|
| `calendar_policy` | `{"boundary": "day", "zi_hour": "same-day"}` | 历法口径，供层间追溯 |
| `discipline` | `"bazi"` | 学科名 |
| `question` | `"命局排盘"` | 输入回显 |

三者只为键面完整性与冒烟测试存在，没有交付读者是设计如此——但**过去从未登记**，容易被误读成"漏印"。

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

`bazi/tests/report_layer_audit_test.py` 三组：

1. **读者面**：白名单 28 键；零读者键集恰为那 4 个；`calendar_policy`／`discipline`／`question` 必须仍是零读者且仍在输出（区分"没算"与"算了不印"）；
2. **命身宫双源**：`chart_summary.命宫/身宫` 与 `ming_shen_gong.ming_gong/shen_gong` 的 `branch`／`ganzhi`／`nayin` 逐项相同；`narrate` 读的是 `chart_summary` 那份、**不得出现 `ming_shen_gong`**；
3. **变异自证**：往消费者文本注入一个读数（计数须非 0）、改 `ming_shen_gong` 分支（两处一致须破）、复查零读者集合仍含 `ming_shen_gong`——只改内存不落盘。

零行为变更：不碰 `analyze.py`、不碰 `narrate.py`；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。

## 五、登记待裁

1. **`ming_shen_gong` 与 `chart_summary.命宫/身宫` 留哪个**：留后者（不动报告）、删前者；或反向；
2. 若删顶层键，须按 §二 同步改 `layer_contract.json` 白名单与 CONTRACT.md 的键面描述；
3. 三个元数据键要不要在 `_meta`／契约注释里写明「仅供追溯、不进交付」。
