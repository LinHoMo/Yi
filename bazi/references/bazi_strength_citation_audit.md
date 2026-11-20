# 「零书证」与「未做改取」两条登记的现场复核（742 批）

> 底本：`bazi/data/sources/ziping_zhenquan_pingzhu_dz.dz.txt`（《子平真诠评注》dz 底本，源L 行号即该文件行号）；
> 本文件**只录行号与 token**，不照抄引文正文——引文逐字回验由 `check_source_readings.py` 管。

> 题目来源：741 批逐件跑 bridge 名单，`pattern_dingge_source_test`／`strength_weight_test`／
> `useful_gods_test` 三条判红，红点全部指向**同一个文件**：`bazi/scripts/bazi_factors/strength.py`。
> 三条红的文案都是「登记过期」——**本批只做现场复核与判据收窄，不动引擎一个字**。

## 一、红点是怎么来的

三条门写的是**全文级**断言：

- `strength_weight_test`：`if 源L in 全文 → 红`（原文「零书证」＝全文无「源L」）；
- `useful_gods_test`：`re.search(r"源L\d", src) → 红`；
- `pattern_dingge_source_test`：`透干／会支／兼格… in 全文 → 红`（原文「结案定格只有一行」）。

这三条在 616／617 批写下时是成立的：那时 `strength.py` 里确实没有这些字。
**642／643／644／649 批**陆续加了四个**登记型**核查函数，书证文案（`源L150/152/154/157` 等）
就落在它们的 docstring 与返回体里——全文级断言随即失效，红点却一直没人看（它们挂在 bridge 名单）。

## 二、现场：token 全表（逐行锚定，33 行／45 次出现）

`strength.py` 全文命中 `透干／会支／会局／司令／兼格／源L` 的**每一行**（同一行出现两次的只记一行）：
`源L` 落在 **18 行**，其余四词落在 **20 行**。

| 行 | token | 所属函数 | 性质 |
|---|---|---|---|
| 40 | 会支 | （导入区） | 行尾注释 |
| 52 | 透干 | `_tou_gan_check` | docstring |
| 55 | 源L | `_tou_gan_check` | docstring 条目 |
| 56 | 源L | `_tou_gan_check` | docstring 条目 |
| 63 | 源L | `_tou_gan_check` | docstring 条目 |
| 64 | 源L | `_tou_gan_check` | docstring 条目 |
| 105 | 源L | `_tou_gan_check` | 行尾注释 |
| 118 | 源L | `_tou_gan_check` | 返回体／书证文案 |
| 119 | 源L | `_tou_gan_check` | 返回体／书证文案 |
| 125 | 会支 | `_hui_zhi_check` | docstring |
| 127 | 源L | `_hui_zhi_check` | 返回体／书证文案 |
| 136 | 透干、会支、源L | `_hui_zhi_check` | docstring 条目 |
| 180 | 源L | `_hui_zhi_check` | 返回体／书证文案 |
| 181 | 会支 | `_hui_zhi_check` | 返回体／书证文案 |
| 182 | 透干、会支、源L | `_hui_zhi_check` | 返回体／书证文案 |
| 187 | 兼格 | `_jian_ge_check` | docstring |
| 189 | 源L | `_jian_ge_check` | 返回体／书证文案 |
| 190 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 191 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 195 | 兼格、源L | `_jian_ge_check` | docstring 条目 |
| 196 | 兼格 | `_jian_ge_check` | docstring 条目 |
| 197 | 兼格、源L | `_jian_ge_check` | docstring 条目 |
| 228 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 230 | 源L | `_jian_ge_check` | 返回体／书证文案 |
| 231 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 232 | 兼格、源L | `_jian_ge_check` | 返回体／书证文案 |
| 233 | 会支、兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 240 | 源L | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 244 | 透干、会支 | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 284 | 源L | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 441 | 透干 | `strength_and_pattern` | 行尾注释 |
| 443 | 会支 | `strength_and_pattern` | 行尾注释 |
| 445 | 兼格 | `strength_and_pattern` | 行尾注释 |

合计 **33 行／45 次出现**（去重后 42 个「行·token」锚点）。743 批在这几行的登记文案里补了裁定指针，本表随之重生成——锚点由 38 增至 42；783 批在 `strength_and_pattern` 调用处新增 `from_type` 传参一行，第 439 行之后的锚点整体下移一行，锚点数不变。

## 三、结构证据：登记型 = 不覆盖 `pattern`

`strength_and_pattern()` 的返回体（439–448 行）给出**顺序与键位**两重证据：

```
439        "pattern": pattern,
441        # 642 批：月令透干核查（登记型，不覆盖 pattern；…）
442        "pattern_tou_gan": _tou_gan_check(chart_json, month_main_god, pattern),
443        # 643 批：会支改格核查（登记型，不覆盖 pattern；…）
444        "pattern_hui_zhi": _hui_zhi_check(chart_json, month_main_god, pattern),
445        # 644 批：兼格核查（登记型，不覆盖 pattern；…）
446        "pattern_jian_ge": _jian_ge_check(chart_json, month_main_god, pattern),
447        # 649 批：印逢财退位核查（登记型，不覆盖 pattern；…）
448        "pattern_yin_cai": _yin_cai_tui_wei_check(chart_json, month_main_god, pattern),
```

- `pattern` 是**独立键**、在四个核查之前赋值（第 439 行 < 442/444/446/448 行）；
- 四个核查各自写**另一个键**（`pattern_tou_gan`／`pattern_hui_zhi`／`pattern_jian_ge`／`pattern_yin_cai`），
  只能读 `pattern` 做入参，没有任何一个回写 `pattern`。

所以 616 批那条「引擎定格只有一行、未做透干/会支改取」**仍然成立**——出现这些字是**登记型核查的文案**，
不是取格逻辑变了。三条红的文案（「引擎已做改取，616 登记须撤销」）**与现场不符**。

## 四、「零书证」错在哪：它被写成了全文级

`源L` 16 行**全部**落在四个 `*_check` 函数的 docstring 与返回体里；
`LAYER_WEIGHT` 那一套强弱打分（`strength_and_pattern` 里的分数计算）**一行都没有**。

所以准确口径是：**「强弱打分零书证」成立，「`strength.py` 全文零书证」不成立**。
617 批把范围写宽了，宽到 642 批一加书证文案就自相矛盾——这是**断言范围过大**，不是引擎有问题。

## 五、处置（判据收窄，不是放宽）

三条门的判据从「全文出现即红」改为**位置判据**：

> 任一 token 的每次出现，必须满足二者之一：
> ① 落在四个登记型核查函数（`_tou_gan_check`／`_hui_zhi_check`／`_jian_ge_check`／`_yin_cai_tui_wei_check`）体内；
> ② 落在 `#` 注释行，且该行同时含「核查」或「登记型」。
>
> 另外保留两条结构断言：`pattern` 的赋值行必须早于四个核查调用；四个核查结果必须各写自己的键。

判定「放宽了」还是「更严了」：旧判据只能抓「字出现在哪都算」——它抓不到「真把 pattern 改成透干取格」这种
**在注释区之外**的改动吗？抓得到，但同样会把书证文案误报。新判据**同时**能抓：token 出现在打分代码、
出现在裸注释、`pattern` 被后置覆盖、核查结果被写成 `pattern`。**新增了两条结构断言，前一条误报取消。**

## 六、边界

- 本批**不动** `strength.py` 一个字符（零行为变更）；实测对齐分不动属预期（改的是判据与登记，不是引擎）；
- 「会支与透干同时发生谁先」「正格与兼格是否合并格名」仍是 616／626 批的**待裁**项，本批不裁；
- 判据是**文本＋行位置**级，不解释语法树：把 token 写进字符串常量并塞进核查函数体内，本判据看不出——
  但它同时也不会判红，这是**已知盲区**（记在这里，不假装覆盖）。
