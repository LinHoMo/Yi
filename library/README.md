# library/ — 书证与阅读流水线真源（R1 移动批已落地）

> 本目录是 L1 工程真源内的**第 4 个真源区**（与 `kernel/`、`devkit/` 并列）。
> **R1 移动批已执行**：真源上收 `library/books/<科>/`，两科 `data/sources/` 降为
> **生成物**（由 `sync_library.py --write` 分发、`--check` 字节比对）。
> 两科运行时零耦合铁律不破：共享靠真源＋同步分发。

## 目录

| 路径 | 内容 | 批次 |
|---|---|---|
| `books/registry.json` | 书证登记册：sha256/bytes/subject/kind/truth_path；真源在 `books/<科>/` | R1 |
| `books/<科>/` | **真源**：dz 校订底本＋provenance＋wikitext 参照链＋edition_register | R1 移动 |
| `sync_library.py` | 同步器：--write 分发真源→产物；--check 字节比对；--selftest 负例 | R1 |
| `reading/` | 阅读引擎五步（定界/萃取/合并/分层/校验） | R2 |
| `cards/` | 四类卡片（quote/rule/case/concept） | R2 |
| `dispositions/` | 章节处置实例 | R2 |

## 登记册口径

- `schema: yi-library-books/1`；`books[]` 每条 `{subject, file, path, bytes, sha256, kind}`；
- `kind`：`base`（dz 校订底本，真源）／`reference-chain`（wikitext 参照链）；
- `cross_subject_duplicates`：同名跨科件登记（实测 `yiin_dz.dz.txt` / `yimao_dz.dz.txt`
  两科各一份、字节一致）；
- 真源仍在各科 `data/sources/`；本册是**对账登记面**，不是第二份真源。

## 同步器

```bash
python library/sync_library.py --check     # 真源↔产物字节比对（81 件）
python library/sync_library.py --write     # 重生成两科 data/sources 在册件
python library/sync_library.py --selftest  # 负例自证（手改产物/缺件/空集）
```

**改书证改真源**：改 `library/books/<科>/` 后跑 `--write`；直接改 `data/sources/` 会被
`--check` 判红（同 kernel [35] 口径）。data/sources/ 里的 gitignore 抓取件（非在册 wikitext、
meta.json、collation/）不在同步器视野内——它们是原始抓取产物，不是真源分发件。

## 与既有真源的关系

- `kernel/`：计算内核真源（天干地支/卦表/历法）→ 两科 `core/yishu_core/`（生成物）。
- `devkit/`：门禁内核真源 → 两科 `dev_tools/` 共享门（生成物）。
- `library/`：书证真源 → 两科 `data/sources/`（**生成物**，sync_library 分发）。
- 三者同范式：单一真源＋同步生成＋字节比对门。手改生成物即被判红。

## 明确不做：tzdata 跨科去重

`bazi/data/runtime_tz/` 与 `liuyao/data/runtime_tz/` 各存一份 tzdata（实测 639/637 件、
各 0.56MB、逐字节一致）。**刻意不去重**：

- `kernel/sync_kernel.py` 的 `STANDALONE_DATA_DIRS` 把 `runtime_tz` 列为**独立导出必带**——
  两科要能各自拷走单独运行（零耦合铁律：不 import 对方、不读对方目录）；
- 缺 `runtime_tz` 时 `scripts/time_tz.py` 会**静默降级**到系统时区库（`sync_kernel` 注释明写），
  去重成共享目录等于让独立导出静默退化；
- 0.56MB×2 的代价换来「两科各自可跑」，符合设计 §九「不合并两科」。

书证（`data/sources/`）不同：它是**静态数据**、不参与运行时 import，故可上收 library 共享。
