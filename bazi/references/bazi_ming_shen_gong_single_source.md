# 命身宫单源化：删 `ming_shen_gong` 的 analyze 副本，正文一字不差（638 批）

> 本批是**代码改动批**（本仓 599 批以来第一件真改动），无古籍引文，故不声明底本。
> 机器断言：`bazi/tests/ming_shen_gong_single_source_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，5 组）。
> 上游依据：636 批量出该键零读者、637 批把它列为六项候选中唯一"可无争议删"的一项。

## 一、改层界四步（AGENTS §二：三者不同步即算缺陷）

| 步 | 文件 | 改动 |
|---|---|---|
| ① | `bazi/scripts/analyze.py` | `return {**result, ...}` → 先装配 `out`，再 `out.pop("ming_shen_gong", None)`；模块 docstring 的键面同步去掉该键 |
| ② | `bazi/data/rules/layer_contract.json` | `stages.analyze.allowed` **28 → 27** 键（`chart` 侧 9 键原样不动） |
| ③ | `CONTRACT.md` | §四 摘要表八字行 analyze 列 **28 → 27**；§二-bis 顺带修掉一处早已失准的键数快照 |
| ④ | `docs/CHANGELOG.md` | 638 批条目具名（含本批"改代码"而非"只登记"的说明） |

另同步的登记面（不属层界但会变假事实的）：`tests/smoke_test.py` 的 `ANALYZE_KEYS`、
`tests/kaodian_impl_map_test.py`（28→27）、`tests/report_layer_audit_test.py`
（28→27＋零读者集合 4→3＋命身宫组改反向锁）、`tests/single_source_candidates_test.py`
（纯副本 4 组→3 组＋该组改反向锁）。

## 二、为什么删得动（三条前提，逐条可验）

1. **零读者**：`narrate`／`render`／`xiang`／`pattern`／`eval/evaluate.py` 五个交付消费者，
   对 `ming_shen_gong` 的字面量引用 **0 次**（636 批实测，本批测试锁住）。
2. **内容重复且反向依赖**：`chart_summary.命宫/身宫` 与它 `branch`／`ganzhi`／`nayin` 逐项相同；
   更关键的是 `analyze.py` 第 139／140 行**正是从 `result.get("ming_shen_gong")` 取数**建 chart_summary
   ⇒ 它**不能连计算一起删**，只能"不铺进 analyze 输出"。
3. **计算必须留**：`chart.py` 第 88／108 行产出，`chart` 白名单 9 键含它在 `required`。
   ⇒ 删的是"进不进 analyze 输出"，不是"算不算"。

## 三、零行为变更的证据（本批唯一可能翻车的地方）

删一个键，风险不在键面，而在**有没有别的东西靠它**。三条独立证据：

1. **正文完全相同**（机器判）：把删掉的副本**塞回** analyze dict 再 `narrate()` 一次，两段正文
   **完全相等**——若仍有路径读它，塞回就会改变输出。实测相同。
2. **正文仍印命身宫**：`narrate` 输出仍含「命宫」节与干支串 `己酉`、「身宫」节与 `癸卯`
   （取自 `chart_summary`），交付未断。
3. **金标双指纹零漂移**：`b82a570e322ea235`／`0c42511432477ff4`，两集对齐分 tune 100.0%（n=61）／
   holdout 100.0%（n=279）不变——该键不在 `WEIGHTS` 的 8 个维度里，评分器从不读它。

## 四、顺带修掉一处早已失准的假事实

`CONTRACT.md` §二-bis 的八字行原写「`conclusion` 等 **26** 键」，而 §四 摘要表与契约 JSON
当时都是 **28**。这个数在**本批之前**就已经错了，只是没有门去对——正是 AGENTS §六.6
「现在时文案不钉会变数」点名的病。

本批把它改成「`conclusion` 等顶层键（键数不在此钉快照，现值以 §四 表与契约 JSON 为准）」，
并在测试里加了一条反向锁：§二-bis 那行**不得再出现"等 N 键"形态的数字**。

## 五、机器断言（5 组）

1. **键面三处同步**：analyze 实跑 27 键且无该键；白名单 27 键且与实跑**互为子集**；
   chart 白名单仍 9 键且仍含该键（不被牵连）；CONTRACT.md §四 有「八字 | 9 | 27」行；
   §二-bis 不得再钉键数快照；
2. **计算与交付未丢**：chart 层仍产该键；`chart_summary.命宫/身宫` 三项与 chart 层逐项一致；
3. **正文仍在**：`narrate()` 含「命宫」「身宫」与干支串；正文不含 `ming_shen_gong` 字面量；
   **塞回副本后正文一字不差**；
4. **生产代码零读者**：五个消费者对该键字面量零命中；
5. **变异自证**：塞回副本（键面检查须红）、抽掉 `chart_summary.命宫`（交付检查须红）、
   白名单注入该键（解析检查须红）——只改内存不落盘。

## 六、仍待裁（637 清单余下五项）

| # | 重复项 | 状态 |
|---|---|---|
| 1 | `ming_shen_gong` ↔ summary 命身宫 | **本批已删**（638） |
| 2 | `空亡` ↔ `xunkong` | 待裁：登记"summary 为投影" |
| 3 | `强弱` ↔ `strength.strength` | 待裁：同上 |
| 4 | `格局` 三处 | 待裁：登记 `conclusion.pattern` 为只读投影 |
| 5 | 天干十诗三副本（635） | 待裁：删 chapter 层两份 |
| 6 | `expected.dayun` ↔ `dayun_direction/start_age`（633） | 待裁：二选一，须动评分口径 |
