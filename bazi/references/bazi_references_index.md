# references 文档三向对账：实存 ＝ README 索引 ＝ SKILL 索引（670 批）

> 真源三方：`bazi/references/*.md`（实存）＋ `bazi/README.md`（贡献者视角索引）＋ `bazi/SKILL.md`（调用者
> 视角索引，行里带「何时问」列）。机器断言：`bazi/tests/references_index_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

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

## 三、判据四条

1. 两张索引的 `references/*.md` 引用集**都必须等于实存集合**（三向相等）；
2. 不得有幽灵项（登记了但盘上没有）；
3. 不得有 `EXEMPT_FROM_INDEX` 之外的漏登记项（该集合当前**为空**，只为将来「确有不该公开索引的文档」留位）；
4. 计数非零（实存 ≥ 50、两表各 ≥ 50）。

## 四、一处披露（跨科，只读、不改）

AGENTS.md §一.2 把案例库写作「`*/data/cases/` 与 案例库索引文档（八字侧无此件）」。实测：六爻侧
六爻侧的案例库索引文档在盘，**八字侧没有这份文件**（`data/cases/` 内的 json 才是八字的案例库）。
这句话在两科通用的规程里等于对八字科做了不成立的陈述。本批只披露、不改规程——改 AGENTS.md 的口径属项目级
文件，需拍板（建议改成「`<科>/data/cases/`（六爻另有 案例库索引文档（八字侧无此件））」）。

## 五、负例自证（`--selftest`，只改内存）

① 从 README 删一条索引行 → 点名 README 漏登记；② 往 SKILL 塞一个不存在的 `references/__no_such__doc.md`
→ 点名幽灵；③ 从 SKILL 删一条 → 点名 SKILL 漏登记。

## 六、零行为变更

只补索引行，不碰 `references/` 正文、不碰数据、不碰代码。tune 100.0%（n=61）／holdout 100.0%（n=279）与
金标双指纹不动属预期。
