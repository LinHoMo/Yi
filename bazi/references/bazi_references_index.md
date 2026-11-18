# references 三向对账（670 批立；753 批改链式判据）：实存 ＝ README 索引 ＝ 主题索引，SKILL 指向索引

> 真源：`bazi/references/*.md`（实存）＋ `bazi/README.md`（贡献者视角索引）＋
> `bazi/references/bazi_doc_index.md`（10 簇主题索引）；`bazi/SKILL.md` 只作**入口**指向该索引。
> 机器断言：`bazi/tests/references_index_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）
> ＋ `bazi/tests/doc_topic_index_test.py`（索引自身的「每份恰好一次」门）。

## 一、为什么需要这道门

两张索引表全靠手写维护，只增不减，于是有两种静默失效：

- **新写的文档没人登记**：文档躺在 `references/` 里，而任何人翻 README／SKILL 都查不到它——写了等于没写；
- **登记的路径不存在**：死指针本该由死链门抓，但索引行是表格里的反引号串，同一行还有大量中文措辞，
  很容易被「整行病史」之类的口径带过。

本仓已经踩过同型的坑（514 批：文档钉死「现在有 N 份」的快照，减量后成假事实）。本门把它变成可执行的断言。

## 二、本批实抓到的四处漏登记（已补，纯登记）

| 文档 | 原先状态 | 处置 |
|---|---|---|
| `references/bazi_tiaohou.md` | **两处都没有**——调候读法全文写了，索引里查不到 | README／SKILL 各补一行 |
| `references/bazi_jibing_tizhi.md` | 只在 SKILL 有（调用者能找，贡献者翻 README 找不到） | README 补一行 |
| `references/bazi_liuqin_gongwei.md` | 同上 | README 补一行 |
| `references/bazi_qianshi_yanpan.md` | 同上 | README 补一行 |
| `references/api_spec.md` | 只在 README 有（四段契约是调用方要看的，SKILL 却没指过去） | SKILL 补一行 |

补完后三向相等：**实存 102 ＝ README 102 ＝ SKILL 102**，无漏登记、无幽灵项。

## 三、判据四条（753 批起为**链式**）

1. README 的 `references/*.md` 引用集必须等于实存集合；SKILL 必须点名
   `references/bazi_doc_index.md`，而该索引（补 `.md` 后的裸件名）必须覆盖实存全部
   —— 两者并集也须等于实存。**SKILL 不再承担逐份罗列 170 篇的职责**：调用者要的是
   「问什么读哪份」，不是「哪一批修过什么」；清单的单一真源移到索引，索引自己另有一道
   「每份恰好出现一次」的门。
2. 不得有幽灵项（登记了但盘上没有）；
3. 不得有 `EXEMPT_FROM_INDEX` 之外的漏登记项（该集合当前**为空**，只为将来「确有不该公开索引的文档」留位）；
4. 计数非零（实存 ≥ 50、README ≥ 50），防「扫了 0 份」式假绿。

## 四、一处披露（跨科，只读、不改）

AGENTS.md §一.2 把案例库写作「`*/data/cases/` 与 案例库索引文档（八字侧无此件）」。实测：六爻侧
六爻侧的案例库索引文档在盘，**八字侧没有这份文件**（`data/cases/` 内的 json 才是八字的案例库）。
这句话在两科通用的规程里等于对八字科做了不成立的陈述。本批只披露、不改规程——改 AGENTS.md 的口径属项目级
文件，需拍板（建议改成「`<科>/data/cases/`（六爻另有 案例库索引文档（八字侧无此件））」）。

## 五、负例自证（`--selftest`，只改内存）

① 从 README 删一条索引行 → 判红（点名「不对应」或「漏登记」）；
② 往 SKILL 塞一个不存在的 `references/__no_such__doc.md` → 点名幽灵；
③ 从 **SKILL** 删一条（索引仍在）→ **必须不判红**（链式登记生效的正面证据，改判据时不能只测红）；
④ 从 SKILL 与索引**都**删同一条 → 判红并点名漏登记。

## 六、零行为变更

只补索引行，不碰 `references/` 正文、不碰数据、不碰代码。tune 100.0%（n=61）／holdout 100.0%（n=279）与
金标双指纹不动属预期。
