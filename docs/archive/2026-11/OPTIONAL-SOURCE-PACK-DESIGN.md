# 可选书证离线包设计（OPTIONAL SOURCE PACK · 仅设计，本批不改构建器）

> 批次 5（2026-11-21）产出：本文只做形态、体积、许可与闭包对齐的**设计说明**；
> 构建器改动、打包实现与最终重建统一留批次 7。本文件不改动 `devkit/build_release.py`、
> `devkit/check_release_closure.py` 与现行发布闭包口径。
>
> 体积读数为本工作树快照（测量命令见 §六 探针）；实现时须以构建当次实读为准，
> 不把本文数字抄成常驻基准。

## 一、背景与问题定义

现行核心发布包按依赖闭包默认排除 `data/sources/`（见 `docs/RELEASE-CLOSURE.md`
§二、§五；排除理由登记在 `devkit/build_release.py` 的 `EXCLUDED_PREFIXES`）：

- 运行链（chart/analyze/narrate/render）不直接读取底本原始件，包内可离线跑通；
- 包内 references 的书证引文（`源Lxxxx` 定位）**无法在包内回链原文**，需回 L1 真源核对；
- 29 份殆知阁转录本许可状态为 `unknown`，本就不随包分发（`docs/SOURCE-LICENSES.md`）。

本文回答：若用户要**离线回链书证**，可选包应含什么、体积多大、许可上能否分发、
默认是否附带、如何与现有 `excluded_by_design` 口径对齐。

## 二、现行闭包对齐口径（设计前提，不改）

1. 核心包 `manifest.files` 只含运行链必要件；`data/sources/` 整目录在排除面内，
   闭包门 `devkit/check_release_closure.py --check` 对其按 `excluded_by_design`  collapsed 列账。
2. 可选书证包若落地，必须是**独立第二层产物**：单独 zip / 单独 manifest、单独许可页，
   不并入核心包 `manifest.files`，不改变核心包现有排除面理由与计数。
3. 案例库（`data/cases/`）、反馈（`data/feedback/`）、评测（`eval/`）、测试（`tests/`）
   等排除面**不进入**书证包范围；书证包只讨论 `data/sources/` 及其 provenance。

## 三、可选包形态（四档，按可分发性递进）

### 档位 A · 全量书证离线包（内部/审计用途，不可对外分发）

- **内容**：两科全部在册转录本（39 份）+ 对应 `*.provenance.json`（含 url / fetched /
  sha256 / 统计）+ 现存 `*.meta.json`。
- **用途**：L1 审计、书证回验、离线复跑门禁探针；不面向终端用户分发。
- **可分发性**：**否**。内含 29 份 `unknown` 转录本与 1 份未单列登记的变体
  （见 §四.3），上游授权未核定前不得随对外包流转。

### 档位 B · declared 子集包（CC BY-SA 4.0，可在署名＋相同方式共享义务下分发）

- **内容**：仅 `license_status=declared` 的 10 份维基文库转录本及其 provenance。
- **可分发性**：**有条件可分发**。站点标注 CC BY-SA 4.0，随包须：
  1. 附带 CC BY-SA 4.0 许可证文本与署名（维基文库编纂者/来源页 URL，取自 provenance）；
  2. 标明转录本为逐字复制、本仓未改写原文；
  3. 若对文本做了改编/校点，衍生部分按相同方式共享（SA）开源；
  4. 保留 provenance 的 sha256 与抓取时刻，供逐字回验。
- **边界**：古籍原作本体公有领域，**转录/校点贡献不等于公有领域**；义务只针对转录层。

### 档位 C · 被引章节切片包（只取定位命中的行段）

- **内容**：按 references 中 `源Lxxxx` 定位反查，只抽取被引章节/行段及其上下必要上下文，
  而非整书；每份切片附来源文件、行号区间、provenance sha256。
- **可分发性**：**逐份按许可状态判定**——declared 来源切片随档位 B 义务；
  unknown 来源切片在授权核定前同样不得对外分发。
- **实现风险**：定位格式（`源Lxxxx`）与行号区间需先有稳定解析器；切片边界、
  上下文余量（前后各几行）与去重口径需在批次 7 定设计；本批不估算切片后精确体积。

### 档位 D · 纯索引 / 元数据包（无可分发文本，体积最小）

- **内容**：provenance 元数据 + 书证引文定位映射表（引文 locator → 来源文件 / 行号 /
  sha256 / 上游 URL），**不含转录本正文**。
- **用途**：离线时也能知道每条引文出自哪份底本、哪一行；需核对原文时按 URL 回上游取。
- **可分发性**：**可分发**（元数据不含受版权保护的转录文本；署名义务按档位 B 第 1 条保留）。

## 四、体积估算（2026-11-21 本工作树实测）

### 4.1 在册转录本按许可分组

| 分组 | 转录本数 | 转录本体积 | provenance 体积 | 小计 |
|---|---:|---:|---:|---:|
| declared（维基文库 CC BY-SA 4.0） | 10 | 2,998.3 KB | 14.9 KB | ≈ 3.0 MB |
| unknown（殆知阁，上游无许可文本） | 29 | 8,479.4 KB | 33.1 KB | ≈ 8.28 MB |
| **在册合计** | **39** | **≈ 11.15 MB** | **48.0 KB** | **≈ 11.2 MB** |

### 4.2 分科 `data/sources/` 目录全量（含未单列登记变体与 meta）

| 科目 | 文件数 | 目录体积 |
|---|---:|---:|
| bazi/data/sources/ | 48 | 9,134.4 KB |
| liuyao/data/sources/ | 32 | 3,827.7 KB |

### 4.3 被 references 实际引用的转录本（闭包表口径的被引面）

| 科目 | 被引文件数 | declared | unknown | 未单列登记 |
|---|---:|---:|---:|---:|
| bazi | 23 | 5 份 / 2,378.5 KB | 17 份 / 5,122.9 KB | 1 份 / 1,432.8 KB |
| liuyao | 5 | 1 份 / 2.7 KB | 4 份 / 1,216.9 KB | 0 |

- 可对外分发的「被引 declared 整书」等价面：≈ 2.33 MB（bazi 2,378.5 KB + liuyao 2.7 KB）。
- 被引 unknown 整书等价面：≈ 6.18 MB，授权核定前不得进对外包。
- **未单列登记变体**：`bazi/data/sources/sanming_tonghui_siku.wikitext.txt`
  （1,432.8 KB）与在册 `sanming_tonghui_siku.dz.txt` 共用同一份 provenance，
  登记表无独立行。任何书证包实现前，须先决定：补登记行，或在包清单中显式排除该变体。

### 4.4 各档位体积粗估

| 档位 | 内容 | 粗估体积 | 对外可分发 |
|---|---|---:|---|
| A 全量 | 39 转录本 + provenance + meta | ≈ 12.7 MB（两科目录全量） | 否 |
| B declared 子集 | 10 declared 转录本 + provenance | ≈ 3.0 MB | 是（CC BY-SA 4.0 义务） |
| C 章节切片 | 仅被引行段（declared 部分） | 小于档位 B；精确值待切片器实现后实测 | 切片逐份判定 |
| D 纯索引元数据 | provenance + 定位映射表 | ＜ 100 KB 量级 | 是 |

> 对照：现行核心包 `dist/bazi-skill.zip` ≈ 855.4 KB、`dist/liuyao-skill.zip`
> ≈ 1,005.9 KB；档位 B 约为单个核心包体积的 3 倍，档位 A 约为 12 倍。

## 五、许可可分发性结论

1. **declared 10 份**：CC BY-SA 4.0；可分发，前提是署名、附许可证文本、保留逐字复制
   与 sha256 回验信息、衍生部分相同方式共享。
2. **unknown 29 份**：上游 GitHub API `/license` 404、根目录无 LICENSE/COPYING/NOTICE、
   README 未声明条款（判定依据见 `docs/SOURCE-LICENSES.md` 各行 note）；在 U6
   （联网核对上游授权）核定前，**任何对外包不得收录**，也不得在清单/说明里写成合规。
3. **未单列登记变体**：补登记前不得进任何对外包。
4. 核心包现不含任何书证正文（排除面穿透 0，见闭包门读数）；可选包是在核心包之外
   **追加**第二层产物，不改变核心包的无书证状态声明。

## 六、默认是否附带与分发形态（建议口径，待 owner 拍板）

- **默认不附带**：核心包维持现状，`data/sources/` 继续在排除面内；书证包作为
  按需单独下载的可选 artifact，不与核心包同包发布。
- **独立清单**：可选包自带 manifest（逐文件 license_status、sha256、bytes、来源 URL），
  由闭包门或新门 attest「对外包内 0 个 unknown / 未登记件」；核心包 manifest 不混入这些件。
- **分档发布建议**：对外只发布档位 B（或 D）；档位 A 留 L1 内部审计；档位 C 待切片
  设计落地后再定。
- **与 `excluded_by_design` 对齐**：核心包闭包表对 `data/sources/` 的排除理由保持不变；
  可选包在闭包表中另立一类「可选第二层产物」登记，不把 sources 从排除面移除。

## 七、批次 7 实现前置条件（本批不实现）

1. 构建器增可选档参数（如 `--with-sources {none, declared, index, cited-slice}`），
   默认 `none`；本批不改 `devkit/build_release.py`。
2. 可选包 manifest 逐文件带 `license_status`；新门或闭包门扩展断言对外档不含
   unknown / 未登记件。
3. 先处理 §四.3 未登记变体：补 provenance/登记行，或显式排除。
4. 档位 C 切片器：定位解析、行段边界、上下文余量、去重与 sha256 回验口径。
5. 署名文本与 CC BY-SA 4.0 许可证文本随包落地；NOTICE 增可选包一节说明。

## 八、待 owner 决策点

- 是否产出档位 B 对外 declared 子集包；
- 档位 C 切片是否立项，切片粒度与上下文余量；
- 档位 D 索引包是否值得随核心包附带（体积最小、不含正文）；
- unknown 29 份的对外分发以 U6 上游授权核定为前置，不在本设计内预设结论。

## 九、测量探针（本批只读，产物在 gitignored `scratch/`）

- `scratch/probe815_sources_size.py`：在册转录本/provenance 分组体积、分科目录体积、
  被引文件匹配、未登记变体盘点。
- `scratch/probe815_cited_split.py`：被引转录本按 declared/unknown/未登记分组体积与
  现行核心包 zip 体积对照。
