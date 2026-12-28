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

第八百六十八批逐行核对登记型核查。第八百七十批另记从儿取用的两处「透干」，重核定格键与四个核查的位置。

## 二、现场：token 全表（逐行锚定，35 行／47 次出现）

`strength.py` 全文命中 `透干／会支／会局／司令／兼格／源L` 的**每一行**（同一行出现两次的只记一行）：
`源L` 落在 **18 行**，其余词落在 **22 行**。按行去重后，透干 7、会支 8、兼格 11，会局与司令均为 0。

| 行 | token | 所属函数 | 性质 |
|---|---|---|---|
| 43 | 会支 | （导入区） | 行尾注释 |
| 55 | 透干 | `_tou_gan_check` | docstring |
| 58 | 源L | `_tou_gan_check` | docstring 条目 |
| 59 | 源L | `_tou_gan_check` | docstring 条目 |
| 66 | 源L | `_tou_gan_check` | docstring 条目 |
| 67 | 源L | `_tou_gan_check` | docstring 条目 |
| 108 | 源L | `_tou_gan_check` | 行尾注释 |
| 121 | 源L | `_tou_gan_check` | 返回体／书证文案 |
| 122 | 源L | `_tou_gan_check` | 返回体／书证文案 |
| 128 | 会支 | `_hui_zhi_check` | docstring |
| 130 | 源L | `_hui_zhi_check` | 返回体／书证文案 |
| 139 | 透干、会支、源L | `_hui_zhi_check` | docstring 条目 |
| 183 | 源L | `_hui_zhi_check` | 返回体／书证文案 |
| 184 | 会支 | `_hui_zhi_check` | 返回体／书证文案 |
| 185 | 透干、会支、源L | `_hui_zhi_check` | 返回体／书证文案 |
| 190 | 兼格 | `_jian_ge_check` | docstring |
| 192 | 源L | `_jian_ge_check` | 返回体／书证文案 |
| 193 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 194 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 198 | 兼格、源L | `_jian_ge_check` | docstring 条目 |
| 199 | 兼格 | `_jian_ge_check` | docstring 条目 |
| 200 | 兼格、源L | `_jian_ge_check` | docstring 条目 |
| 231 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 233 | 源L | `_jian_ge_check` | 返回体／书证文案 |
| 234 | 兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 235 | 兼格、源L | `_jian_ge_check` | 返回体／书证文案 |
| 236 | 会支、兼格 | `_jian_ge_check` | 返回体／书证文案 |
| 243 | 源L | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 247 | 透干、会支 | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 287 | 源L | `_yin_cai_tui_wei_check` | 返回体／书证文案 |
| 448 | 透干 | `strength_and_pattern` | 从儿取用说明 |
| 457 | 透干 | `strength_and_pattern` | 印或官杀透干时登记缺项 |
| 481 | 透干 | `strength_and_pattern` | 行尾注释 |
| 483 | 会支 | `strength_and_pattern` | 行尾注释 |
| 485 | 兼格 | `strength_and_pattern` | 行尾注释 |

合计 **35 行／47 次出现**（去重后 44 个「行·token」锚点）。743 批在这几行的登记文案里补了裁定指针，本表随之重生成——锚点由 38 增至 42；783 批在 `strength_and_pattern` 调用处新增 `from_type` 传参一行，第 439 行之后的锚点整体下移一行，锚点数不变。

## 三、结构证据：登记型 = 不覆盖 `pattern`

`strength_and_pattern()` 的返回体（479–488 行）给出**顺序与键位**两重证据：

```
479        "pattern": pattern,
481        # 642 批：月令透干核查（登记型，不覆盖 pattern；…）
482        "pattern_tou_gan": _tou_gan_check(chart_json, month_main_god, pattern),
483        # 643 批：会支改格核查（登记型，不覆盖 pattern；…）
484        "pattern_hui_zhi": _hui_zhi_check(chart_json, month_main_god, pattern),
485        # 644 批：兼格核查（登记型，不覆盖 pattern；…）
486        "pattern_jian_ge": _jian_ge_check(chart_json, month_main_god, pattern),
487        # 649 批：印逢财退位核查（登记型，不覆盖 pattern；…）
488        "pattern_yin_cai": _yin_cai_tui_wei_check(chart_json, month_main_god, pattern),
```

- `pattern` 是**独立键**、在四个核查之前赋值（第 479 行 < 482/484/486/488 行）；
- 四个核查各自写**另一个键**（`pattern_tou_gan`／`pattern_hui_zhi`／`pattern_jian_ge`／`pattern_yin_cai`），
  只能读 `pattern` 做入参，没有任何一个回写 `pattern`。

第 407 行按月令本气十神查格名。第 447 行开始的真从儿分支另查取用条件。若印或官杀透干，第 457 行记录缺项，随后暂缓给出喜忌。该分支没有写回 `pattern`，616 批登记的定格范围仍适用。

## 四、「零书证」错在哪：它被写成了全文级

`源L` 18 行**全部**落在四个 `*_check` 函数的 docstring 与返回体里；
`LAYER_WEIGHT` 那一套强弱打分（`strength_and_pattern` 里的分数计算）**一行都没有**。

所以准确口径是：**「强弱打分零书证」成立，「`strength.py` 全文零书证」不成立**。
617 批把范围写宽了，宽到 642 批一加书证文案就自相矛盾——这是**断言范围过大**，不是引擎有问题。

## 五、处置（判据收窄，不是放宽）

三条门的判据从「全文出现即红」改为**位置判据**：

> 每个锚点须有下列位置依据。
> ① 落在四个登记型核查函数（`_tou_gan_check`／`_hui_zhi_check`／`_jian_ge_check`／`_yin_cai_tui_wei_check`）体内；
> ② 落在 `#` 注释内，且该注释含「核查」或「登记型」。
> ③ 真从儿取用分支中的两行固定文字。语法树须确认分支范围和没有重新赋值 `pattern`。
>
> 另外保留两条结构断言：`pattern` 的赋值行必须早于四个核查调用；四个核查结果必须各写自己的键。

判定「放宽了」还是「更严了」：旧判据只能抓「字出现在哪都算」——它抓不到「真把 pattern 改成透干取格」这种
**在注释区之外**的改动吗？抓得到，但同样会把书证文案误报。新判据**同时**能抓：token 出现在打分代码、
出现在裸注释、`pattern` 被后置覆盖、核查结果被写成 `pattern`。**新增了两条结构断言，前一条误报取消。**

## 六、边界

- 本批**不动** `strength.py` 一个字符（零行为变更）；实测对齐分不动属预期（改的是判据与登记，不是引擎）；
- 「会支与透干同时发生谁先」「正格与兼格是否合并格名」仍是 616／626 批的**待裁**项，本批不裁；
- `strength_citation_anchor_test.py --selftest` 核对行号漂移、裸词、格名后置、幽灵行、从儿回写格名与新增改取文字六种负例。语法树只用于从儿分支的定位和赋值检查，登记型核查内的文字仍需人工核语义。
