# 案例的 `book` 字段：41 例「有指针、没书名」，以及「书 / 指针 / 底本」三者同源（658 批）

> 数据：`data/cases/*.json`（648 例）、`data/sources/*`（在盘合计 24 份：`data/sources/*.dz.txt` 18 份 ＋ `data/sources/*.wikitext.txt` 6 份，各带 provenance）。
> 机器断言：`bazi/tests/case_book_pointer_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 本批是**元数据补全 ＋ 新增不变量**型：不改引文、不改期望、不改判读读数。

## 一、缺口

657 批发现 225 例没有 `book` 字段。按「指针已经写明书写错了什么」这一条过筛，其中 **41 例**其实有底本指针：

| 文件 | 例数 | 指针底本 | 补入的 book |
|---|---|---|---|
| `bazi_cong_er_cases.json` | 9（CE001–CE009） | `ditian_sui_chanwei_dz.dz.txt` | 滴天髓阐微 |
| `bazi_hua_cases.json` | 10（HU001–HU010）＋12（QH 系列） | 同上／`qianli_minggao_dz.dz.txt` | 滴天髓阐微／千里命稿 |
| `bazi_zhuan_wang_cases.json` | 10（QW 系列） | `qianli_minggao_dz.dz.txt` | 千里命稿 |

补值取自 `data/sources/*.provenance.json` 的 `title`（书源登记），**并写成 `check_case_quotes.py` 的登记键**——
这一步踩过坑：provenance 的 title 是繁体「滴天髓闡微」，而 `BOOK_SOURCES` 的键是简体「滴天髓阐微」，
先照 title 原样写进去，等于没写（路由仍落到旧路，字段白补）。字形差是**真陷阱**，文档里必须写明。

## 二、补完之后的读数：不变——而这属预期

`[41]` 仍是「引文 648 条（回验比对 **445**，豁免 12，书源不在库披露 **191**）」。原因是这 41 例的引文**早就被验过**：
`resolve_sources()` 在 `book` 不在登记表时会回落到 `provenance.file`，而 CE/HU/QH/QW 都带 `provenance.file`。
所以本批补的是**元数据完整性**（给人读、给统计、给交叉校验用），不是「把漏验的补上」。

按 §四.7 的口径明确写出：**此处读数不动属预期**，不拿持平当成果。

## 三、新增的不变量：三者同源

本批新增 `case_book_pointer_test.py`，把「`book` ↔ `location` 里的底本名 ↔ 该书已登记的底本集合」钉成断言：

1. **覆盖**：带底本指针的案例恰 **57 例**，且这 57 例**全部**写了 `book`（空一个就红）；
2. **同源**：`book` 所指的底本集合（按 provenance 的 `title` 聚合，同书的 dz 与 wikitext 都算）必须**包含**该指针文件名；
3. **繁简归一**：比对前对书名做繁→简折叠（只收 `闡/淵/錄/傳` 这几个实际出现过的字形差），免得好书被字形差打成假红；
4. **反向**：把 CE001 的 `book` 改成《子平真诠评注》（另一本书），判据必须判红。

这条断言的用处：将来谁把某个案例挂到错书上（`book` 写一本、指针指另一本），机器立刻抓到——此前这种错标没有任何门管。

## 四、仍空着的 184 例

`dts_candidates.json` 等**候选池**里的 184 例既无指针也无 `book`：它们本来就是「书源待定」的候选，
`[41]` 按「书源不在库」逐条披露（191 条里的主体）。本批不动它们——**给候选池编书源等于造数据**。
