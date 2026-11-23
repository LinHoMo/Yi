# docs/evidence/ — 审计证据留存（第八百零七批）

本目录是 2026-11-20 质量审计（`docs/archive/2026-11/QUALITY-AUDIT-2026-11-20.md`）关键结论的**可复现证据**。
第八百零七批从 `scratch/audit-evidence/` 与 `scratch/` 复制而来；**原件保持不动**，本目录只做
留存与复跑入口。脚本为审计时点探针：其中引用的测试名、产物名以当时树为准，复跑前先核对现行仓库。

## 运行总口径

- 在仓根 `Yi/` 目录下运行；Python 3.13；除 pytest（变异 harness 依赖）外无新增依赖。
- 各探针默认把结果写回 `scratch/audit-evidence/`（gitignore 运行态目录）；
  `provenance_license.py` 的结果写到仓根 `data/cache/provenance_license.json`
  （`**/data/cache/` 已 gitignore，批次 816 起不再写在本目录旁）。
- 这些探针是审计复现件，不是常驻门禁；常驻断言以两科 `dev_tools/check.py` 与
  `kernel/sync_kernel.py --check`、`devkit/sync_devkit.py --check` 为准。

## 留存脚本（8 个）

| 脚本 | 一句话说明 | 如何运行 | 对应审计结论 | 依赖 / 前置 |
|---|---|---|---|---|
| `mutation_harness.py` | 变异测试有效性 harness：向临时副本注入 13 个结构变异，逐个跑回归夹具，判每条变异能否被抓住 | `python docs/evidence/mutation_harness.py` | 审计 §2.1：回归夹具对机械层变异的抓捕面；G2/G3/G4/G5 缺口的证据来源 | Windows `robocopy`；pytest；临时副本在系统 TEMP，不碰真仓；oracle 测试名以审计时点为准 |
| `property_check.py` | 确定性属性：两科 chart 重复 5 次逐字节一致；等价输入写法（datetime ≡ date+时辰）四柱一致 | `python docs/evidence/property_check.py` | 审计 §2.3：引擎确定性与等价输入一致性 | 自跑 `bazi/scripts/chart.py`、`liuyao/scripts/chart.py`；产物落 `scratch/audit-evidence/run/` |
| `contract_diff.py` | 实跑输出键集 vs `layer_contract.json` 白名单逐项比对：越界键、缺 required 键 | `python docs/evidence/contract_diff.py` | 审计 §1.4 / §4：四段契约键面与输出一致 | 前置：`scratch/audit-evidence/run/` 下四段链产物（`bazi_chart/bazi_analyze/ly_chart/ly_analyze.json`）已存在 |
| `release_verify.py` | 发布包自检：manifest ↔ 包内文件 sha256/bytes 对拍、排除面穿透扫描、zip 条目计数、LICENSE/NOTICE 存在性 | `python docs/evidence/release_verify.py --out <dist 目录> --json <输出 json>` | 审计 §5.3：发布包可复现、排除面无穿透、法律件随包 | 前置：已用 `devkit/build_release.py` 构建出 dist 目录 |
| `zip_slip_probe.py` | 解压路径穿越探针：构造含 `..` 段、盘符、绝对路径条目的 zip，验证应用层校验拒绝 | `python docs/evidence/zip_slip_probe.py` | 审计 §5.4 / §6.3：解压安全（zip-slip 拒绝） | 仅标准库 `zipfile`；结果写 `scratch/audit-evidence/zip_slip_probe.json` |
| `security_scan.py` | 命令注入 / 危险调用静态扫描：AST 扫 `subprocess.run/Popen/call`、`exec/eval/__import__`、`socket/urllib/requests` 网络出口 | `python docs/evidence/security_scan.py` | 审计 §6.3：引擎无命令注入面、无危险调用、无运行期网络出口 | 仅标准库 `ast`；结果写 `security_scan.json` |
| `pii_scan.py` | PII / 密钥 / prompt injection 扫描：手机号、身份证号、邮箱、私钥、令牌、注入特征串 | `python docs/evidence/pii_scan.py` | 审计 §6.4 / §6.5：仓内无个人信息硬编码、无注入样例残留 | 仅标准库正则；结果写 `pii_scan.json` |
| `provenance_license.py` | 书证许可对拍：两科 provenance 台账 ↔ `docs/SOURCE-LICENSES.md` 机读块 ↔ 仓内许可登记逐项核对 | `python docs/evidence/provenance_license.py` | 审计 §9.2：40 份底本许可登记自洽，declared/unknown 分类如实 | 读两科 `data/sources/*.provenance.json` 与根许可文档；结果写 `data/cache/provenance_license.json`（gitignore 生成物区） |

## 留存机读件

| 文件 | 说明 |
|---|---|
| `_migrate_report.json` | §792 三层迁移比对机读快照：迁移前后逐文件比对，371/376 文件全等、0 不符（缺口为目录结构差异，已登记）。当时比对由交互式 PowerShell 完成，**无独立复跑脚本**。该件结论已被现行发布包面取代，2026-11-23 起 gitignore 不入库，SHA256/字节/行数登记于 `docs/archive/README.md`「未入库的一次性核对快照登记」；原件留原地未删除。 |

## 留 / 不留判定表

| 类别 | 涉及文件 / 组 | 裁定 | 理由 |
|---|---|---|---|
| 核心可复现探针 | 上表 8 个 `.py` | **留** | 各自对应一条可独立复跑的审计结论；脚本在、结论可复验 |
| 迁移比对机读快照 | `_migrate_report.json` | **留原件、不入库** | 迁移结论无脚本可重生；盘上原件保留供复核，但结论已被现行包面取代，2026-11-23 起 gitignore，指纹登记 `docs/archive/README.md` |
| 一次性实跑日志 | `*.log`（基线门、case 隔离、case  pillars、契约/变异/扫描/同步等 30+ 份） | 不留 | 探针重跑即可重生；属 gitignore 运行态留痕，留存无独立复现价值 |
| 实跑产物快照 | `run/` 21 份 `*.json/*.md`；`mutation_results.json`、`abnormal_matrix.json`、`evidence_sample.json`、`help_matrix.json`、`coldstart.json`、`perf_bazi.json`、`perf_liuyao.json`、`repro_m7.json`、`negative_probe*.json`、`security_scan.json`、`pii_scan.json`、`release_verify.json`、`zip_slip_probe.json` | 不留 | 结果 JSON 由对应脚本现场重生；快照不进留存面，避免与现行树漂移（`provenance_license.json` 批次 816 起落 `data/cache/`，不在本目录） |
| 一次性抽样 / 辅助探针 | `abnormal_matrix.py`、`evidence_sample.py`、`help_matrix.py`、`coldstart.py`、`perf_runner.py`、`repro_m7.py`、`negative_probe.py`、`negative_probe_xiang.py`、`scan_arch.py`、`scan_deadcode.py`、`scan_tables.py` | 不留 | 结论已被上表 8 个核心探针覆盖，或属一次性抽样 / 环境快照；表一致性另有 `kernel/sync_kernel.py --check` 常驻门禁断言 |
| 本机克隆链脚本 | `clone_bazi_chain.ps1`、`clone_matrix.ps1` | 不留 | 绑定本机路径与一次性克隆环境，不可复用到其他机器 |
| 迁移叙事表 | `scratch/migrate-to-subdir.md` | 不留 | 含旧桌面绝对路径（Yi-Dist / Yi-Workspace）；结论已登记 `docs/ARCHITECTURE-THREE-LAYERS.md` 与 `devkit/RELEASE.md`；机读快照 `_migrate_report.json` 不入库，指纹见 `docs/archive/README.md` |

## 打包边界

`docs/` 在发布排除面内（两科 `devkit/build_release.py` 的 `EXCLUDED_PREFIXES` 含 `docs/`），
本目录不随用户发布包分发；构建后核对包内 `docs/` 0 穿透。
