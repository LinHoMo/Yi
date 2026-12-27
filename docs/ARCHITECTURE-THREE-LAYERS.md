# 三层架构与运行边界（L1 工程真源 / L2 发布面 / L3 运行区）

> 本文是第七百九十三批登记的**架构约定**。三个逻辑边界在**同一源码仓库内**，
> 以仓库子目录划分；跨科三层门禁由第七百九十六批落地。路径与层标记体例以冻结规格为准。

## 1. 三层定义与路径

| 层 | 路径（仓库内） | 放什么 | 不放什么 | 谁生成 | 谁能手改 |
|---|---|---|---|---|---|
| **L1 工程真源** | `Yi/`（仓库根；文档内不写本机绝对路径，一律以仓根为基准） | 源码、规则、书证、案例、测试、门禁、构建脚本、运行区模板 `runtime_template/` | 个人输入、真实记录、报告、日志、缓存、`scratch/`、可变运行态 | 开发提交；内核/共享门由同步脚本从 `kernel/`、`devkit/shared/` 生成 | 仅 L1 内的源码与真源文件；生成物（`core/`、各科 `dev_tools/` 共享件）不手改 |
| **L2 技能发布面** | `Yi/dist/` | 两科技能包 zip、解压目录、`manifest.json`、`VERSION`、`SHA256SUMS`、发布说明 | 案例库、真实反馈、缓存、开发门、历史台账、用户数据、第二份手改源码 | `devkit/build_release.py` 从 L1 同一 commit 构建，输出到 `dist/` | 无人手改；缺什么改 L1 源码后重建包 |
| **L3 本机运行区** | `Yi/workspace/` | 本机配置、输入、输出报告、日志、运行态、已安装技能代（`runtime/generations/` 不可变代 + `runtime/current.json` 原子指针） | 工程源码、案例/expected 基准、任何写回 L1 的产物 | 由 L1 内 `runtime_template/` 复制生成骨架，再由 `bin/yi-init.py` 事务化安装技能代 | 仅本机配置与运行产物；安装代可重生，不当真源 |

**模板源**：`Yi/runtime_template/` 属 L1、入库；它是 L3 骨架的复制来源，不是运行区本身。

**层标记**：每层根放 `LAYER.json`，形如
`{"schema":"yi-layer/1","layer":"source|dist|runtime","owner":"...","note":"..."}`。
L1 的 `LAYER.json` 入库；L2/L3 的 `LAYER.json` 只在其自身目录，不随普通源码提交。

**同仓三边界**：三层物理上都在 `Yi/` 仓库内，靠目录职责、层标记与 `.gitignore` 根锚定条目
（见 §3.2）隔离；不是三个并列的外部目录。

## 2. 目录映射表

| L1 工程真源（`Yi/`） | L2 包内（`dist/<skill>-skill/`） | 是否进包 |
|---|---|---|
| `bazi/scripts/` | `bazi-skill/scripts/` | 进包 |
| `liuyao/scripts/` | `liuyao-skill/scripts/` | 进包 |
| `bazi/data/rules/`、`bazi/data/narrative_templates` | `bazi-skill/data/`（无 cases/cache/feedback/sources） | 同步进包 |
| `liuyao/data/rules/`、模板类数据 | `liuyao-skill/data/`（同上排除面） | 同步进包 |
| 各科 `core/yishu_core/` | 包内 `core/yishu_core/`（与 `kernel/` 同源生成物） | 进包 |
| 各科 `references/` | 包内 `references/`（`case_library.md` 除外） | 进包（去案例库） |
| 根 `LICENSE`、`NOTICE.md` | 两个包内 `<科>-skill/LICENSE`、`<科>-skill/NOTICE.md`（各一份副本） | 进包 |
| `data/cases/` | — | **不进包** |
| `data/cache/` | — | **不进包**（可重生产物） |
| `data/feedback/` | — | **不进包**（真实反馈） |
| `data/sources/` | — | **不进包**（古籍底本 raw 件） |
| `eval/` | — | **不进包** |
| `dev_tools/` | — | **不进包**（开发门禁） |
| `docs/` | — | **不进包** |
| `tests/` | — | **不进包** |

- zip 内顶层目录为 `bazi-skill/` / `liuyao-skill/`，各自自足：`scripts/`、受限 `data/`、
  去案例库的 `references/`、`core/yishu_core/`、`SKILL.md`、`README.md`，以及随包法律件
  `LICENSE` / `NOTICE.md`。
- 受管安装走 `workspace/runtime/generations/<id>/`（`bin/yi.py` + 两科技能，内容哈希为代 id，
  `meta.json` 登记逐件 sha256）：`runtime/current.json` 单文件原子指针同时选择两科与启动实现；
  稳定入口 `workspace/bin/yi.py` 是引导器，只按指针加载当前代。升级与回滚都只是切指针，
  失败发生在切换前时旧代不动。旧版平铺 `workspace/skills/<科>/` 不再是受管路径，
  存量副本保留供人工核对，不随安装覆盖；`inbox/`、`out/`、`logs/`、`state/`、`config/`
  只活在本机 L3。

**从哪个子目录产出什么（一句话对照）**：

- **构建**：`Yi/` 根 → `Yi/dist/`（`build_release.py --out dist` 打包）；
- **初始化**：`Yi/runtime_template/` → `Yi/workspace/`（复制骨架）；
- **安装**：`Yi/dist/` → `Yi/workspace/runtime/generations/<id>/`（`bin/yi-init.py` 校验
  发布清单逐件 sha256 后整体入代，再原子切指针）。

## 3. GitHub 区分方案（结论与理由）

### 3.1 源码：仓库主干只收 L1 工程真源

工程源码、规则、书证、案例、测试、门禁与 `runtime_template/` 模板全部在 `Yi/` 仓库主干；
公开仓库仅作源码备份与留档，不放任何运行产物或个人数据。

### 3.2 发布面与运行区：同仓子目录，不作为普通源码提交

- `dist/` 与 `workspace/` 在根 `.gitignore` 用**根锚定精确条目** `/dist/`、`/workspace/`
  （前导斜杠锚定仓库根，不是 `dist/` 这类通配）；只忽略这两个子目录，不影响源码、书证与案例。
- **`dist/` 只经 Release/Tag 资产或显式导出发布**：标签格式 `skill-v<YYYY.MM.DD>-<rev12>`
  （`<rev12>` 为来源 commit 短码）；Release 资产 = 两科 zip + `manifest.json` + `SHA256SUMS`，
  由 `python devkit/build_release.py --out dist --revision <tag 对应 sha> --source-date <tag 日期>`
  从同一 commit 复现构建；同 revision 重复构建字节级一致。
- **`workspace/` 默认私有、永不公开**；若确需版本化，只建**私有仓库**且只收模板
  （`runtime_template/`），不得包含 `config/local.json`、`inbox/`、`out/`、`logs/`、
  `state/`、`skills/`。
- **不建第二仓库**，理由三条：
  1. 第二仓库若手改源码，就成了**第三份真源**，违反单一真源纪律，两处改动必然失同步；
  2. 第二仓库若只做镜像，双向同步没有门禁守着，**必然漂移**；
  3. Release 资产是**同一 commit 的不可变产物**：revision 写进 manifest、哈希可校验，
     既能复现构建，又不需要一份独立维护的源码副本。

### 3.3 永不公开清单

- 本机盘路径与任何出生信息；
- `workspace/inbox/**`（用户输入）；
- `workspace/out/**`（报告产物）；
- `workspace/logs/**`（运行日志）；
- `workspace/state/**`（运行态）；
- `workspace/config/local.json`（本机配置与个人偏好）；
- `workspace/skills/`（安装副本，可由 L2 重生）；
- `data/feedback/**`（真实反馈记录）；
- 任何 expected / 评分基准；
- token / 密钥 / `.env`。

## 4. 迁移与升级关系

| 动作 | 方向 | 性质 | 既有文件处理 |
|---|---|---|---|
| 构建发布 | L1 `Yi/` → L2 `Yi/dist/` | 复制（`build_release.py --out dist` 打包） | 不删除、不移动 L1 既有文件 |
| 初始化运行区 | `Yi/runtime_template/` → L3 `Yi/workspace/` | 复制骨架 | 不删除、不移动既有文件 |
| 安装技能 | L2 `Yi/dist/` → L3 `workspace/runtime/generations/<id>/` | 校验后整体入代 | 新增一代；不动旧代、`out/`、`config/` |
| 升级 | 新 tag → 新包 → L3 | 建新代 → 原子切 `current.json` → 换稳定入口 | `out/`、`config/` 保留不动；旧代保留可回滚 |
| 回滚 | `python bin/yi-init.py --rollback` | 切回上一完整代（或指定代 id） | 不改本机数据 |
| 清理旧代 | `python bin/yi-init.py --prune KEEP` | 显式清理；保留当前代与最近 KEEP 个旧代（≥1） | 只删受管代目录 |

- 迁移一律是**非破坏复制**：不删除、不移动既有文件；升级只换技能副本，不碰本机产物与配置。
- **旧桌面同级目录口径已弃用**：早期方案的仓库兄弟目录不再使用，发布面与运行区统一为
  仓库内子目录 `dist/`、`workspace/`；既有内容按非破坏方式迁入子目录，本文不再保留旧路径。

## 5. 边界纪律

- 运行产物一律落 `Yi/workspace/`；**L1 不做日常运行目录**（开发/门禁之外的报告、日志、
  缓存不写进源码树）。
- **`dist/` 是生成物、不可手改**：发现包内缺东西或有问题，改 L1 源码后重建，不在解压目录里补丁。
- 任何层不得嵌进另一层：L3 不内置工程源码，L2 不夹带运行态，L1 不承载个人记录。
- L3 唯一入口 `workspace/bin/yi.py`：解析配置 → 调用技能包 → 产物只落 `workspace/`；
  **绝不把任何文件写进 L1 工程真源**；找不到技能包时明确报错（rc=2），不回落源码树。
- 向后兼容：L1 既有 `python bazi/scripts/chart.py ...` 等入口与旗标不变；L3 启动器是新增层，
  不替换旧入口。

## 6. 验证命令

在 L1 源码树根目录（`Yi/`）运行：

```bash
python devkit/check_three_layers.py --full        # 三层边界门（5 判据）；--selftest 跑 8 类负例
python devkit/check_divergence_registry.py       # 流派/异说注册面门（9 判据）；--selftest 跑 10 类负例
python devkit/check_root_docs_refs.py            # 根 docs 活引用门；--fast 只扫 docs/*.md；--selftest 跑引用与本机路径负例
python devkit/build_school_index.py --check     # 两科分类索引与注册面真源逐字节对账
python devkit/build_release.py --selftest       # 发布包可复现构建 + 排除面负例自证
python bazi/dev_tools/check.py --fast            # 八字科质量门
python liuyao/dev_tools/check.py --fast          # 六爻科质量门
```

- **三层边界门** `python devkit/check_three_layers.py --full`：L1 无入库运行态目录；`dist/`／`workspace/`
  未跟踪且被根锚定规则忽略；三层 `LAYER.json` 标记互斥一致；L3 反向写入面干净；manifest 与包内文件一致。
  实测 rc=0（796 批落地；800 批 sweep 复核）；`--selftest` rc=0，8 类负例（运行态目录入库、目录被跟踪、
  层标记错配、反向写 L1、manifest 与包内不一致等）全部判红。
- **注册面门** `python devkit/check_divergence_registry.py`：ID 唯一、别名可解析、书证可回验、kind 合法、
  默认口径唯一、profile 不混用、无跨科误用、字段在契约白名单内、文档/测试四方一致。实测 rc=0；
  `--selftest` rc=0，10 类负例判红。
- **根 docs 活引用门** `python devkit/check_root_docs_refs.py`：扫 `docs/*.md` 与根 `README.md`／
  `NOTICE.md`／`LICENSE`，反引号路径、命令脚本、markdown 相对链接逐项落盘核对；`__` 假路径、
  占位符、运行时产物、外部仓描述、外链按口径豁免；另禁根文档出现本机家目录绝对路径与登记用户名
  片段（`__` 假段/占位符豁免）。实测 rc=0（807 批落地）；`--selftest` rc=0，负例判红：死文档、
  死脚本、死链接、命令指向死脚本、Windows 家目录路径、POSIX 家目录路径；`__fake_user` 假家目录
  与占位符不误伤。
- **分类索引对账** `python devkit/build_school_index.py --check`：根 `docs/SCHOOL-INDEX.bazi.md`、
  `docs/SCHOOL-INDEX.liuyao.md` 与注册面真源逐字节一致；篡改任一即判红。
- **从 Yi 根一条命令构建**：`python devkit/build_release.py --subject both` 从 L1 同一 revision 打包到 `dist/`
  （入包文件数与排除面条目以 `dist/manifest.json` 的 `files`／`excluded` 为真值源，不钉快照数；
  两次构建两 zip sha256 逐字节一致）。
- **初始化运行区**：由根 `bin/yi-init.py` 执行——把 L1 的 `runtime_template/` 复制到 `workspace/`
  作骨架（配置等既有文件不覆盖），校验发布清单后把两科与配套入口收进不可变安装代并原子切指针；
  `inbox/`／`out/`／`logs/`／`state/` 由入口脚本首跑自动生成。并发初始化由独占安装锁串行化。

## 八、L1 根已知旧态与归属（不自动清理）

下列 L1 根下条目属历史运行残留／旧构建快照，**本仓门禁与脚本不删除、不迁移**；
是否清理由 owner 决定。登记于此是为避免把它们误判为"该随门禁清扫"的脏文件：

- `outputs/release/`：旧一次构建的发布快照三件（两科 `.zip` 各一 + 一份 `manifest.json`；
  文件名内嵌构建 revision，以目录实读为准）。现行发布面真源在 `dist/`（§三 L2），
  本目录不参与打包与门禁断言。**2026-11-22 已按 owner 批次委托可逆归档**：三件移至
  `workspace/archive/2026-11-22/release/`，字节/SHA256/重生命令与复原演练见
  `scratch/batch-stray-archive-2026-11.md`；归档后根 `outputs/` 已不存在，需要时由构建器重建。
- `scratch_root_pytest.log`：一次根目录 pytest 运行的留痕日志（非两科 `scratch/` 生成物）。
  **2026-11-22 同批归档**至 `workspace/archive/2026-11-22/scratch_root_pytest.log`。
- `.pytest_cache/`：pytest 本地缓存目录（`v/`、`CACHEDIR.TAG` 等），可由 pytest 现场重生；
  本轮未动，仍按原口径留根。

处置纪律：要清理时由 owner 手动删除上述条目；不得在脚本／门禁里加"自动清扫根目录旧态"逻辑，
以免误删用户既有文件（AGENTS §六.5：归属未定的留痕先登记，不代 owner 处置）。
归档只做可逆移动（移动＋清单＋SHA），不直接删除；归档件的复原命令见批次交付单。
