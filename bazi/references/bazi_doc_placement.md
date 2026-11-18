# `docs/` 与 `references/` 的分工：流程记录 vs 读法说明（687 批）

> 真源：AGENTS §三 表（"需要留存样例的进 `docs/`"）＋ 670 批起的读法文档区口径（`references/` 每份须在
> README 与 SKILL 各登记一次，三向对账门在管）。机器断言：`bazi/tests/doc_placement_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、两区各放什么

两个目录都能放 Markdown，边界一直靠习惯。686 批钉住了 `docs/` 的"必须入库"，本批钉**归属**：

| 目录 | 放什么 | 判据 |
|---|---|---|
| `docs/` | **流程／记录**：CHANGELOG、历史索引、评测方案、校对报告 | 已入库、非 md 件登记、有标题 |
| `references/` | **读法／机制**：每份都要在 README 与 SKILL 登记 | `bazi_` 前缀或登记例外 |

实测：`references/` **113 份**——**109 份带 `bazi_` 前缀**，4 份专题名（登记在门的 `REF_OK`）：`api_spec.md`
（对外 API 合同）、`book_coverage.md`（底本覆盖台账，脚本现场重写）、`judge_comparability.md`（新旧读数可比性）、
`sanming_tonghui.md`（《三命通会》专题读法）。`docs/` **4 份** Markdown＋1 部机器件（见 686 批档案）。

## 二、四条判据

1. `references/` 的新文档名要么以 `bazi_` 开头，要么登记在 `REF_OK`（附理由）——防"机制文档随便起个名"。
2. `docs/` 下的 Markdown **不得**以 `bazi_` 开头——`bazi_` 是读法文档的标记，出现在流程记录区就是串门。
3. `docs/` 下每份 Markdown 首行必须是 H1 或 H2（`# `／`## `）——留存样例也得有标题（CHANGELOG 族起 `##`，
   因为它们的条目本身是一批一条）。
4. 两个目录**不得有同名文件**——同名会让人分不清哪个是真源。

## 三、为什么"例外"要登记而不是改名

`api_spec.md`、`book_coverage.md`、`judge_comparability.md`、`sanming_tonghui.md` 都是**历史命名**，
全仓（README／SKILL／门／CHANGELOG 历史条目）已有引用。改名会同时打断三向对账、死链门与 100+ 处引用，
收益只是"名字整齐"——按 §六.5「实证证明不可改进的不强改」，登记在 `REF_OK` 并写清理由，比改名诚实。
**新文档不再进例外名单**：这一条给的是"存量豁免"，不是"以后随便起名"。

## 四、判据的边界

- 只判 `*.md`。`docs/GOVERNANCE-MAP.json` 这类机器件由 686 批的 `REGISTERED` 管。
- 不判"内容归属"（比如一份带 `bazi_` 前缀的文档写得像流程记录）——那要读语义，机械门只能判名字与首屏。
- 不判 `liuyao/references`：跨科写需 owner 点头（684 批同一处理方式）。

## 五、负例自证（`--selftest`）

① 往 `references` 塞一个未登记的非 `bazi_` 名 → 点名"没登记在 `REF_OK`"；② 往 `docs` 塞一个 `bazi_` 名 →
点名"流程记录区不放读法文档"；③ 让 `docs` 某份 md 首行没有标题 → 点名"留存样例也得有标题"。
（负例③真建一份临时文件再删，跑完核对 `Test-Path` 为 `False`。）
