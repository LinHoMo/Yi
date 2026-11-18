# 门可见性补强：wikitext 底本可声明 ＋ 书名→底本改走 provenance ＋ 引文比对支持省略号分段（602 批）

> 核 `devkit/shared/variants/check_source_readings.bazi.py`（八字侧书证门）与其产物
> `bazi/dev_tools/check_source_readings.py`（`sync_devkit.py --write` 分发，手改产物会被 `[37]` 判红）。
> 对应机器断言：**门自带 selftest**（`bazi/dev_tools/check.py` 第 515 行直接调
> `python bazi/dev_tools/check_source_readings.py --selftest`），本批给 selftest 添了两条新自证。
> **附底本**：`data/sources/ditian_sui_chanwei_dz.dz.txt`（《滴天髓闡微》）、
> `data/sources/di-tian-sui.wikitext.txt`（《滴天髓》，861 行本）、
> `data/sources/qianli_minggao_dz.dz.txt`（《千里命稿》）、
> `data/sources/shenfeng_tongkao_dz.dz.txt`（《神峰通考》）、
> `data/sources/mingli_tanyuan_dz.dz.txt`（《命理探源》）。行号即各文件行号。

## 一、结论摘要

| 项 | 改前 | 改后 | 依据 |
|---|---:|---:|---|
| 全仓可验条数 | 491 | **500**（改门后；602 文档自身再带 4 条 ⇒ 全仓 **504**） | 门跑全量 |
| 逐字命中 | 491 | **500**（0 判红；全仓 504/504） | 同上 |
| **跨书锚点（只记不判）** | **8** | **0** | 见 §三 |
| **真欠账（从未验过该行）** | **3** | **0** | 见 §三 |
| wikitext 底本可否进「附底本」 | **否** | **是** | 见 §二 |
| 引文含「……」能否验 | **否** | **是**（分段命中） | 见 §四 |
| selftest 自证条数 | 3（负例／多底本／？） | **5**（添 wikitext 与省略号两条） | 见 §五 |

一句话：**门自己有三个洞，把「四份 wikitext 底本」「同名双底本」「省略号引文」三类书证
全挡在「只记不判」的盲区里**；补上之后，全仓 9 条锚从看不见变成真核，**判红 0**。

## 二、洞一：附底本只认 `.dz.txt`（旧写法）

门的声明抓取式（`SOURCE_DECL`）原来写死 `.dz.txt`（旧写法）：

```python
SOURCE_DECL = re.compile(r"data/sources/([\w\-\.]+\.dz\.txt)")
```

本仓 24 份底本里有 **5 份 provenance 指向 `.wikitext.txt`**（《滴天髓》《滴天髓闡微》
《穷通宝鉴》《神峰通考》《渊海子平》的 wikitext 版），它们**永远无法被声明**——
以它们为书证的段落只能落「属别书·未声明·只记不判」。这不是引文错，是门看不见那本书。

改法：按底本在盘的实际后缀收两种——旧写法只收 `.dz.txt`，现收 `.dz.txt` / `.wikitext.txt`。

**但光改正则不够**——见洞二。

## 三、洞二：书名→底本靠「改后缀」推，wikitext 一律推错

`_source_titles()` 原来这样把书名映射到底本：

```python
m[title] = pf.name.replace(".provenance.json", ".dz.txt")
```

即「provenance 文件名换个后缀就是底本名」。实测 23 份 provenance 里**有 5 份推错**：

| provenance | 书名 | 推出来（不存在） | 真实底本（provenance 的 `source_file`） |
|---|---|---|---|
| `di-tian-sui.provenance.json` | 滴天髓 | `di-tian-sui.dz.txt`（不存在） | `di-tian-sui.wikitext.txt` |
| `di-tian-sui-chan-wei.provenance.json` | 滴天髓闡微 | `di-tian-sui-chan-wei.dz.txt`（不存在） | `di-tian-sui-chan-wei.wikitext.txt` |
| `qiong-tong-bao-jian.provenance.json` | 穷通宝鉴 | `qiong-tong-bao-jian.dz.txt`（不存在） | `qiong-tong-bao-jian.wikitext.txt` |
| `shen-feng-tong-kao.provenance.json` | 神峰通考 | `shen-feng-tong-kao.dz.txt`（不存在） | `shen-feng-tong-kao.wikitext.txt` |
| `yuan-hai-zi-ping.provenance.json` | 淵海子平 | `yuan-hai-zi-ping.dz.txt`（不存在） | `yuan-hai-zi-ping.wikitext.txt` |

推出来的名字**在盘上不存在**，于是这些书名的锚点一律被判「属别书」——即便文档补了声明
也绑不上。改法：读 provenance 自带的 `source_file`；同名双底本（dz 与 wikitext 同书）时
**优先 dz**（本仓正文的行号一律按 dz 本标注），只有 wikitext 独有的书（如《滴天髓》）
才是 wikitext 独有。

**洞一＋洞二合起来才致命**：单改正则，声明了 wikitext 仍绑不上；单改映射，正则又不收
wikitext 路径。两条一起改，601 批登记的 5 条跨书锚才转成真核——

《滴天髓》源L341「如甲日主，生於四季，單遇一位己土，在月時上作合，（在年幹不是）不遇壬癸甲乙庚（印，劫，官），乃為化得真」

《滴天髓》源L353「日主孤弱，而遇合神，不能不化，但有暗扶日主，如合神虛弱，則化不真」

这两条在 601 批之前是「跨书锚点·只记不判」，本批起逐字回验。

## 四、洞三：引文含「……」永远比不出来

归一化 `_DROP` **保留省略号**，而比对用的是 `nq in window`（整串包含）。于是文档里
「长句只取两头、中间用「……」省略」的常规写法，**永远匹配不上**——不是引文错，是比不了。
文档里这类引文此前只能落「该行无同行引文」的盲区（真欠账）。

改法：与**代码门 `_seg_hit` 同口径**按省略号分段，段段都要在邻域里：

```python
segs = [s for s in nq.split("…") if s]
return all(s in window for s in segs)
```

改后，下面这条 600 字文档里**从未被验过**的引文第一次被真核（8 对／4 对两句，中间省略）：

《千里命稿》源L2465「若亥卯、卯未、已酉、酉丑、寅午、午戌、申子、子辰，虽只两支相合，因有旺支，其力非轻……若亥未、已丑、寅戌、申辰、亦两支相合，因无旺支，其力最弱，几无合意也」

## 五、门改必须自带变异自证（改门的纪律）

门是裁判，改裁判就得让「改回去会不会被发现」有答案。本批给 selftest 添两条自证，
并逐条实测**改回去必红**：

| 变异 | 自证报红内容 | 实测 |
|---|---|---|
| `_quote_hit` 退回 `nq in window` | 「省略号分段自证失效：两段都真的省略号引文没被回验命中（可验 2／命中 0）」 | ✅ 红 1 |
| `SOURCE_DECL` 退回只收 `.dz.txt`（旧写法） | 「wikitext 自证失效：《滴天髓》的逐字引文没被回验命中（可验 0／命中 0）」＋「声明了 di-tian-sui.wikitext.txt 仍被判『属别书』」 | ✅ 红 2+ |
| `_source_titles` 退回「改后缀」 | 同上两条（书名绑不上，两条自证同时报红） | ✅ 红 2+ |

新增的两条自证各带**正反两面**：wikitext 自证要求「声明后必须真核、不得仍判属别书」；
省略号自证要求「两段都真 ⇒ 命中；只一段真 ⇒ 判红」（后者用
「……此串绝无可能出现在任何古籍里」当假引文）。

## 六、文档侧四处连带改动（门一改，显形的旧欠账跟着清）

| 文档 | 旧状况 | 本批处置 | 结果 |
|---|---|---|---|
| `bazi_congge_huage.md` | 只声明四本，裸锚（如 L4908 等）随主底本走 | **主底本改成 dz 在前**（裸锚指的都是 dz 行） | 7 条真欠账 → 0 |
| `bazi_ditian_sui.md` | §九《神峰通考》L40 落「属别书」；正文写《滴天髓》L1437／L1451，而该行属**滴天髓闡微 dz** | 补声明《神峰通考》；书名改正为《滴天髓闡微》 | 跨书 2 → 0 |
| `bazi_shishen_terminology.md` | 表内《命理探源》L437 落「属别书」；引文只有「偏官」二字，**短于门的最短可验长度** | 补声明《命理探源》；引文加长为逐字句 | 跨书 1 → 0，真欠账 → 0 |
| `bazi_banhe_gonghe.md` | 《千里命稿》L2465 的引文**折行**，锚行上没有闭合引文 | 引文合并到一行 | 真欠账 → 0（首验） |

最后一条是本批的意外收获：那 8 对／4 对的逐对明文是 596 批的**核心产出**，却因为排版折行
**从未被门验过**；本批把它并回一行后第一次真核通过——

《千里命稿》源L2465「若亥卯、卯未、已酉、酉丑、寅午、午戌、申子、子辰，虽只两支相合，因有旺支，其力非轻……若亥未、已丑、寅戌、申辰、亦两支相合，因无旺支，其力最弱，几无合意也」

## 七、边界与纪律

- **只改八字侧变体**：`devkit/shared/variants/check_source_readings.bazi.py`（分发给 `bazi/dev_tools/`）。
  六爻侧是**另一套实现**（`check_source_readings.liuyao.py` 里根本没有 `SOURCE_DECL`），
  **未动**——八字与六爻零耦合照旧（AGENTS §二）。
- **改门不改判据**：本批**零行为变更**——不动引擎判据、不动表值、不动 basis、不动读数，
  改的只是「门怎么核对书证」与四份参考文档的声明／排版。
- **共享件真源纪律**：改的是 `devkit/shared/variants/` 里的真源，再 `sync_devkit.py --write`
  重生成产物；`--check` 逐字节一致（`[37]` 绿）。**不手改产物**。
- **不放宽底线**：省略号分段只放宽「匹配」，不放宽「逐字」——段段都必须在底本邻域里；
  假引文自证证明「只对一半」仍判红。
- **门不能替人读书**：改门只让「本来就在底本里、只是比不出来」的引文被验，
  不改任何一条引文的字句；本批的文档侧改动都是**声明补全**与**折行合并**，
  引文字句一个字未改（唯一改字的是十神术语表里把「偏官」扩成逐字句，是**加**不是改）。
