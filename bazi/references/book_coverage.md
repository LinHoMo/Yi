# 八字书源引用覆盖度台账（可复算）

> **定位**：本科在盘底本的「被回指到多少行」实测台账（份数以 `book_coverage.py`
> 现场取数为准；其中含一份无 provenance 的四库本 raw，台账已显式标注）。562 批曾手算过一次
> 覆盖度，但没有常设台账、也没有门守，数字会随引文增删悄悄过期（AGENTS.md §六.6）。
> 本表**由 `bazi/dev_tools/book_coverage.py` 现场生成**，`--reconcile` 逐格对账守着，
> **不要手改表内任何数字**；改口径改工具，改完跑 `--write` 再 `--reconcile`。
>
> **这不是能力声称**：覆盖只说明「原文被回指到多少行」，**不等于判据完备度**，
> 更不等于对齐分或现实命中率（SKILL.md 铁律三）。一部书被引 0 行，可能是它讲的东西
> 引擎本来就不实现；被引很多行，也可能全是最机械的定义表。

## 一、三口径（互不冒充）

1. **指针被引行**：全仓源码／文档／数据文件（Python、Markdown、JSON 三类；排除 `data/cache/`、`scratch/`、`data/sources/`）
   里 `《书名》源L<n>`、`data/sources/<底本>:L<n>`、以及**单底本声明文档**里的裸
   `源L<n>`／`L<n>`，归一化去重后的行号数；越界行号一律剔除。
2. **精确／书名引**：前者是带底本文件名的指针（可照录回验到该文件）；后者只有书名，
   同一书若有 dz／wikitext 双底本则**各记一行**，不冒充精确回指。两者并集为「指针被引行」。
3. **案例归属数**：`data/cases/*.json` 的 `book` 字段按 [41] 门 `BOOK_SOURCES` 的
   **主底本**归组的条数（含未开卷候选池）。书源不在库或路由未登记者单列、不摊进任何底本。
   「案例归属」与「指针被引行」是两个独立量：36 例《子平真诠评注》案例的
   `location` 只写章名、不带行号，故该书案例数不为 0 而指针数曾经几乎为 0。

**覆盖**＝指针被引行／非空行。非空行按在盘底本现场数，不抄 provenance 快照。

## 二、逐本实测表

<!-- COVERAGE-TABLE-START -->

| 底本文件 | 书名 | 非空行 | 指针被引行 | 精确/书名引 | 覆盖 | 案例归属 | 主要引用方 |
|---|---|---:|---:|---:|---:|---:|---|
| `sanming_zhimi_fu_dz.dz.txt` | 三命指迷赋 | 42 | 2 | 0/2 | 4.76% | 0 | — |
| `sanming_tonghui_dz.dz.txt` | 三命通会 | 6561 | 65 | 25/62 | 0.99% | 0 | references/bazi_tonghui_gebiao.md(12), references/bazi_tonghui_guanhua.md(12) |
| `sanming_tonghui_siku.dz.txt` | 三命通会（四库全书本） | 6715 | 1 | 0/1 | 0.01% | 0 | — |
| `sanming_tonghui_siku.wikitext.txt` | 三命通會（四庫全書本·維基文庫轉錄） | 6604 | 0 | 0/0 | 0.00% | 0 | — |
| `wuxing_dayi_dz.dz.txt` | 五行大义 | 135 | 4 | 3/4 | 2.96% | 0 | tests/wuxing_dayi_test.py(3) |
| `wuxing_jingji_dz.dz.txt` | 五行精纪 | 4294 | 73 | 65/17 | 1.70% | 0 | core/yishu_core/ming_tables.py(67), data/nayin_quxiang.json(66) |
| `lantai_miaoxuan_dz.dz.txt` | 兰台妙选 | 444 | 2 | 1/2 | 0.45% | 0 | tests/lantai_guan_test.py(4) |
| `qianli_minggao_dz.dz.txt` | 千里命稿 | 3970 | 68 | 53/31 | 1.71% | 26 | data/liushen_image.json(40), references/bazi_weici.md(34) |
| `mingli_tanyuan_dz.dz.txt` | 命理探源 | 713 | 122 | 103/19 | 17.11% | 0 | references/bazi_nayin_shiyi.md(72), references/bazi_yue_shi_ge.md(43) |
| `ziping_zhenquan_pingzhu_dz.dz.txt` | 子平真诠评注 | 411 | 81 | 73/37 | 19.71% | 48 | references/bazi_ziping_zhenquan.md(79), references/bazi_pattern_ji_layer.md(43) |
| `yimao_dz.dz.txt` | 易冒 | 1627 | 3 | 0/3 | 0.18% | 0 | — |
| `yiin_dz.dz.txt` | 易隐 | 2245 | 4 | 0/4 | 0.18% | 0 | — |
| `lixuzhong_mingshu_dz.dz.txt` | 李虚中命书 | 385 | 1 | 0/1 | 0.26% | 0 | — |
| `yuan-hai-zi-ping.wikitext.txt` | 淵海子平 | 2489 | 16 | 0/16 | 0.64% | 5 | — |
| `yuanhai_ziping_dz.dz.txt` | 渊海子平 | 2467 | 16 | 1/16 | 0.65% | 0 | tests/canggan_song_test.py(2) |
| `di-tian-sui.wikitext.txt` | 滴天髓 | 592 | 27 | 27/4 | 4.56% | 0 | scripts/bazi_factors/dayun.py(22), data/ditian_sui.json(9) |
| `di-tian-sui-chan-wei.wikitext.txt` | 滴天髓闡微 | 5751 | 70 | 22/49 | 1.22% | 88 | data/cases/bingyao_cross_source.json(17), scripts/analyze.py(11) |
| `ditian_sui_chanwei_dz.dz.txt` | 滴天髓闡微 | 5815 | 79 | 42/49 | 1.36% | 0 | data/cases/bazi_cong_er_cases.json(20), references/bazi_tiangan_texi.md(16) |
| `yuzhao_dingzhen_dz.dz.txt` | 玉照定真经 | 9 | 1 | 0/1 | 11.11% | 0 | — |
| `huangji_jingshi_shu_dz.dz.txt` | 皇极经世书 | 5358 | 1 | 0/1 | 0.02% | 0 | — |
| `shen-feng-tong-kao.wikitext.txt` | 神峰通考 | 3026 | 43 | 11/33 | 1.42% | 16 | references/bazi_case_shenfeng_ge.md(10), references/bazi_bc011_shortlist.md(3) |
| `shenfeng_tongkao_dz.dz.txt` | 神峰通考 | 3024 | 35 | 12/33 | 1.16% | 0 | references/bazi_bingyao_sibing.md(24), references/bazi_cheng_bai_level_boundary.md(4) |
| `qiong-tong-bao-jian.wikitext.txt` | 穷通宝鉴 | 1296 | 25 | 5/20 | 1.93% | 293 | dev_tools/build_tiaohou.py(5) |
| `qiong_tong_bao_jian_dz.dz.txt` | 穷通宝鉴 | 1143 | 29 | 17/20 | 2.54% | 0 | references/bazi_tiaohou_gaps.md(37), eval/evaluate.py(1) |

**现场小结（本工具生成，勿手改）**：扫描 539 份源码/数据文件、底本 24 份；零引 1 份：sanming_tonghui_siku.wikitext.txt。低引（≤15 行）9 份：sanming_zhimi_fu_dz.dz.txt(2)、sanming_tonghui_siku.dz.txt(1)、wuxing_dayi_dz.dz.txt(4)、lantai_miaoxuan_dz.dz.txt(2)、yimao_dz.dz.txt(3)、yiin_dz.dz.txt(4)、lixuzhong_mingshu_dz.dz.txt(1)、yuzhao_dingzhen_dz.dz.txt(1)、huangji_jingshi_shu_dz.dz.txt(1)。未归属书名指针 190 处（神峰通考·损益生长四药说类、滴天髓·從化論、滴天髓·從化論－真、滴天髓·從化論－假）；未路由案例书 7 例。

<!-- COVERAGE-TABLE-END -->

## 三、读法与边界

- **与同轮六爻侧覆盖度报表口径不同**：卜科按 provenance 题名把同名双底本**合并**计数，本科按**文件**分列（同一书 dz／wikitext 行号互不通用）。两科数字**不可直接比较**，也不可拿一边的覆盖率去评另一边的挖掘进度。
- **dz 本与 wikitext 本按文件分列**：两本是同源不同转录（529 批实测《三命通会》
  765 章 42.9% 全文一致、57% 局部差异），行号互不通用，合并会虚报覆盖。
- **零引不等于该挖**：《皇极经世书》主论象数、《易隐》《易冒》实为六爻书，
  与八字推演层不相干；《兰台妙选》多奇格异局，本科按体例明确不实现。
  可挖面要按「书里有可机械对账的定义／起例表」来选，不按未覆盖行数排序硬挖。
- **低引不等于没接线**：案例集的 `book` 字段、照录断语、意图路由语料都未必带
  `源L` 指针。案例归属列就是为此分列，避免把「没写行号」误读成「没引用」。
- **本表只管口径漂移**，不管书证真假：引文照录性由 [41] 案例引文门、
  `check_source_readings.py`（references 层）与 `check_verdict_text.py`（data 层）分头守。

## 四、复现

```bash
python bazi/dev_tools/book_coverage.py               # 打印现场实测
python bazi/dev_tools/book_coverage.py --write       # 按现场实测重写第二节表格
python bazi/dev_tools/book_coverage.py --reconcile   # 台账 ↔ 现场逐格对账（CI 常驻）
python bazi/dev_tools/book_coverage.py --selftest    # 5 类负例自证
```

## 五、相关文档

- `references/sanming_tonghui.md`：《三命通会》55 条条目导览（567 批）
- `references/bazi_ditian_sui.md`：《滴天髓闡微》要义补遗（562/566 批）
- `references/bazi_ziping_zhenquan.md`：《子平真诠评注》格局判据照录对账（578 批）
- `references/judge_comparability.md`：书载判准 ↔ 引擎字段可比性矩阵（570 批）
