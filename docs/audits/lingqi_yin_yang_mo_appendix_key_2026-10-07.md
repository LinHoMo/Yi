# 阴阳㝃组附录独立 key 核查登记（OPT-lingqijing_dz-02）

| 字段 | 值 |
|---|---|
| OPT ID | OPT-lingqijing_dz-02 |
| 优先级 | P2 |
| 核查日期 | 2026-10-07 |
| 核查人 | 妙手 (CatPaw) |
| 裁定 | **已独立，登记即可，无需代码改动** |

## 一、目标

确认 `disciplines/lingqi/data/ketables.json` 中 124 纯组合与附录阴阳㝃是否已分离为独立 key。

## 二、核查结果

### 2.1 顶层结构

ketables.json 顶层 keys：
```
schema, _comment, problems, gongs, courses, appendix
```

### 2.2 courses — 124 纯组合

| 验证项 | 结果 |
|---|---|
| 课程数量 | 124 |
| key 格式 | `上-中-下` 各部面数 `0..4`（如 `4-4-4`） |
| 是否含附录 | ❌ courses 内无阴阳㝃条目 |

### 2.3 appendix — 阴阳㝃独立 key

| 验证项 | 结果 |
|---|---|
| 独立 key | ✅ `"appendix"` 数组 |
| 条目数 | 1 |
| 内容 | `純陰饅` → `陰饅卦`（无形之象） |
| 是否含 notes | ✅ 象曰 + 诗曰（完整原文） |
| 是否参与查表 | ❌ `_comment` 与条目 `note` 均注明 "不成课，不参与查表" |

### 2.4 文档与注释

`_comment` 数组 L6 明确记载：
> "appendix = 书源内非课标题章节（全陰不成课），存档不参与查表。"

appendix 条目自身的 `note` 字段也注明：
> "书源非课标题章节，按原文存档；不成课（三部皆无面），不参与查表"

## 三、结论

ketables.json 已满足以下契约：
1. ✅ `courses` 为 124 纯组合（不含阴阳㝃）
2. ✅ `appendix` 独立 key，不与 courses 混合
3. ✅ `check.py` 门（如 `[1c]` 结构门）不会把 appendix 当 courses 报错

**无需代码改动，仅登记核查结论。**

## 四、验收

- [x] ketables.json 124 纯组合 + appendix 单独 key
- [x] 核查报告落档：`docs/audits/lingqi_yin_yang_mo_appendix_key_2026-10-07.md`
