# 报告字段与读取位置

字段范围以 `bazi/data/rules/layer_contract.json` 为判据。运行 `python bazi/tests/report_layer_audit_test.py` 可核对各字段的读取位置。消费方包括叙述、渲染、取象、格局与评测模块。字面量计数只反映引用位置，不能替代对实际报告的核对。

## 一、原问题进入交付

第八百四十六批起，`question` 用于选择简答与默认报告的依据。例如只问夫妻宫时保留日柱，单问指定流年时对照相关大运。日期、干支和主格均取自结构结果。透干与会支的研究候选不进入报告。

## 二、工程元数据

`warnings`、`rule_set_version` 和 `lineage` 独立核对是否产出，不计入普通字段的读取次数。其余字段须有读取位置。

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

1. **读者面**由契约白名单扣除工程元数据，非工程字段均须有读者。
2. **profile 三视图读取（803 批）**：`profile` 必须仍被 analyze 生产；summary／audit 视图出现
   `口径：{id}（来源：{source}）`（id+source），evidence 视图出现 `口径决策：{decisions 条数} 条分歧登记`；
3. **命身宫双源**：`chart_summary.命宫/身宫` 与 `ming_shen_gong.ming_gong/shen_gong` 的 `branch`／`ganzhi`／`nayin` 逐项相同；`narrate` 读的是 `chart_summary` 那份、**不得出现 `ming_shen_gong`**；
4. **变异自证**：往消费者文本注入一个读数（计数须非 0）、改 `ming_shen_gong` 分支（两处一致须破）、复查零读者集合仍含 `ming_shen_gong`——只改内存不落盘。

零行为变更：不碰 `analyze.py`、不碰 `narrate.py`；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。

## 五、登记待裁

1. **`ming_shen_gong` 与 `chart_summary.命宫/身宫` 留哪个**：留后者（不动报告）、删前者；或反向；
2. 若删顶层键，须按 §二 同步改 `layer_contract.json` 白名单与 CONTRACT.md 的键面描述；
3. 原问题已用于报告选材，按正式输入核对。
