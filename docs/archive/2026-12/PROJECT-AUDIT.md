# Yi 项目审计与优化交接

审计基线：`main` 提交 `50f202254778458f3f88bef842d3fd11490871bf` 的工作树（本地 `main` 领先本地记录的
`origin/main`，未联网核对远端；本轮未提交、未推送、未打标签）。环境：Windows、Python 3.14.7、
Node 24.21.0、npm 11.19.0；DSH 运行版本 `0.3.0-rc.5`。所有结论按「实跑复现／静态坐实／待验证」
区分；本文中的数字是当轮实测，当前真值以取数命令和门禁输出为准，不把快照数字当常态承诺。

## 一、结论先行

本轮修掉的是**交付与验证链路**的问题，以及两处可复现的问答语义缺陷。两科引擎、内核与门禁的
机械运算未重写；所有分数仍是古籍案例对齐分，不代表现实命中率。两科 135＋159 个 pytest 用例、
根 pytest 桥接与分科子进程、快档编排全绿。

| 领域 | 修复前（已复现） | 本轮处置 | 证据 |
|---|---|---|---|
| 已装入口不会升级 | 本机 `workspace/bin/yi.py` 与模板不同，`--help` 缺 `--year`/`--save-run`/`--from-run`；`yi-init` 对已有模板文件直接跳过，`--rebuild` 只重建 dist | 稳定引导器 + 不可变安装代；两科与入口由 `runtime/current.json` 单文件原子指针同时切换；旧代保留可回滚 | `bin/yi-init.py --selftest`；真实运行区升级后 `--help` 含三旗标，`--status` 列出两代 |
| 安装中断风险 | 旧安装先删旧目录再改名、两科依次覆盖、固定 staging 名；故障注入证实改名抛错前旧目录已进入删除路径 | 先完整校验并入代，再原子切指针；独占安装锁可回收死进程陈旧锁；失败时旧指针与旧入口不动 | 自检故障注入（指针写失败不切、旧入口与旧代完好、暂存已清）；真实 `--rollback` 后再次升级通过 |
| 发布来源不真实 | 显式 `--revision` 不解析，任意非空字符串被接受；清单不区分提交与脏工作树；旧陈旧检测漏报源文件删除和更旧 mtime 的改动 | `--revision` 用 `rev-parse --verify <rev>^{commit}` 解析并从 `git archive` 快照构建；默认本地构建显式登记 `source.kind=worktree` 与状态摘要；陈旧检测按当前源码闭包逐文件比 packed sha，删除/新增/改值均报 | `devkit/build_release.py --revision not-a-commit` 返回 1；`dist/manifest.json` 的 `source` 为 `worktree` 且带 `base_revision`；`bin/yi-init.py --selftest` 源删除负例 |
| 干净检出跑不齐 | 阅读门先验未入库的 `parents.jsonl`；插件门直接自检旧生成目录；完整档清单缺快档三项却自称超集 | 阅读门每次从底本重新定界到临时目录再验证；插件门在临时暂存包中构建自检；完整档并入快档 `FAST_STEPS` | `scripts/ci_full.py --list` 含 `ly_fast`/`bz_fast`/`reading_pipeline`/`dsh_plugin`/`holdout_vectors`；`scripts/ci_fast.py --stop-on-error` 全绿 |
| 插件归档与残留 | 构建只复制不删除旧生成件；历史 `engine/logs` 等运行残留留在安装副本；`--check` 只验存在 | 构建清单登记 `generated_files` 逐件 sha256；构建后收敛受管目录、清理历史运行残留；`npm pack --dry-run --json --ignore-scripts` 核对实际归档白名单与禁用项 | `node plugins/dsh/scripts/build.mjs` 实测清理 90 件历史残留后 `--check` 与 `--dry-run` 全绿 |
| 阅读证据完整性 | `load_prepared` 不核清单侧车；`parents.jsonl` 重复锚点后者覆盖；处置账重复章节覆盖；试算门只比计数 | 清单登记 `parents_sha256`；校验器核对清单字节摘要、父段摘要、重复锚点、锚点数与重复处置章 | `library/reading/verify.py --selftest` 十类负例全判红；`devkit/check_reading_pipeline.py` 新鲜重算两本试点全绿 |
| 六爻文书题被学业词吞 | 「孩子留学签证能办下来吗」因「留学」先命中考试学业，题类为功名、建议走考试成绩 | 文书类短语排在学业类之前；学业短语排除 `签证/护照/行李/毕业证` 等明确文书/物品词；泛问「留学申请能成功吗」仍归考试学业 | `liuyao/tests/report_mobile_test.py::test_specific_document_object_is_not_swallowed_by_study_domain` |
| 八字「大后年」被截成「后年」 | `requested_year("大后年…", None)` 得今年＋2 而非＋3 | 相对年份表与年份正则补 `大后年` 并置于 `后年` 之前，区间/比较分支同步；显式 `year` 仍可复现 | `bazi/tests/report_views_test.py::test_dahounian_is_not_read_as_hounian` |
| 运行代被推演缓存污染 | 六爻 analyze 的血缘磁盘缓存写在技能包内 `data/cache/`；L3 推演一次后安装代多出未登记文件，`yi-init --check` 判红且重建被拒 | 受管 L3 运行期把缓存重定向到 `workspace/state/lineage-cache/<科>/`；开发与插件形态路径不变 | 实跑两次 L3 六爻后 `--check` 全绿，缓存落在 `workspace/state/`，安装代无 `data/cache/` |

## 二、修改清单与接口变化

- **运行区布局（L3）**：新增 `runtime/generations/<id>/`（`workspace/bin/yi.py` 副本 + `skills/<科>` + `meta.json` 逐件 sha256，
  代 id 为文件清单内容哈希）与 `runtime/current.json`（`yi-runtime-current/1` 指针）。
  `workspace/bin/yi.py` 改为稳定引导器（模板 `runtime_template/bin/yi-bootstrap.py`），按指针加载对应代；
  代内完整启动实现从环境变量读取工作区与当前代；插件沿用的 `runtime_template/bin/yi.py` 行为不变。
  默认 `skills_dir=../skills` 时受管调用使用当前代随包技能；显式自定义 `skills_dir` 仍归用户。
- **初始化 CLI**：`bin/yi-init.py` 新增 `--status`、`--rollback [ID]`、`--prune KEEP`（保留当前代与最近
  KEEP 个旧代，KEEP≥1）；`--selftest` 扩展为代身份/升级/回滚/故障注入/用户数据保留/篡改检测。
  旧版平铺 `workspace/skills/` 不再被覆盖，也不被删除。
- **发布清单**：`devkit/build_release.py` 的 manifest 增加 `source`（`kind`、`base_revision`、`dirty`、
  `status_sha256` 或 `snapshot`）；`--revision` 校验并走快照构建；旧清单仍可被 `_stale_by_manifest` 读取。
- **CI**：`scripts/ci_full.py` 以 `list(FAST_STEPS)` 为前缀；`scripts/ci_common.py` 缓存键加入 UTC 日期与
  Node 版本；`.github/workflows/ci.yml` 发布标签同时匹配 `skill-v*` 与 `v*`。
- **插件构建**：`plugins/dsh/scripts/build.mjs` 记录 `generated_files`、收敛受管生成目录、清理历史
  `engine/logs`、`engine/out`；`--stage-selftest` 在临时包中构建自检并核对 npm 实际归档清单；
  `selftest.mjs` 支持 `YI_DSH_PACKAGE_ROOT`。
- **阅读**：`library/reading/prepare.py` 把 `parents_sha256` 写进清单并先写父段；`verify.py` 校验清单侧车、
  父段摘要、重复锚点/处置；`devkit/check_reading_pipeline.py` 不再读取磁盘上的 `parents.jsonl`；
  `library/reading/pilot/B001`、`B002` 的清单、侧车与资产 `source_manifest_sha256` 按新格式重算
  （主张与处置内容未改）。
- **问法规则**：`liuyao/data/rules/domain/question_classes.json` 调整文书/学业短语顺序与排除词；
  `bazi/scripts/input_normalize.py` 增加 `大后年`。两处均补原生 pytest 回归。
- **文档**：`README.md`、`docs/ARCHITECTURE-THREE-LAYERS.md`、`runtime_template/README.md` 同步新安装与回滚口径。

## 三、验证记录（当轮实跑）

| 检查 | 结果 |
|---|---|
| `python bin/yi-init.py --selftest` | 通过（代身份、升级、回滚、故障注入、用户数据保留、篡改检测） |
| `python bin/yi-init.py` → `--check` → `--status` → `--rollback` → 再 `yi-init` | 均 rc=0；真实工作区建两代，回滚后体检全绿，再升级切回最新代 |
| `workspace/bin/yi.py bazi --help` | 含 `--year`、`--save-run`、`--from-run` |
| `workspace/bin/yi.py bazi … --question "大后年财运如何" --year 2030` | rc=0，报告含「2030 流年（立春起）：庚戌」 |
| `workspace/bin/yi.py liuyao … --question "孩子留学签证能办下来吗"` | rc=0，报告按「文书进度」判断，不再给成绩建议 |
| `python -m pytest bazi -q` | 135 passed |
| `python -m pytest liuyao -q` | 159 passed |
| `python -m pytest -q`（根桥接＋分科子进程） | 全绿（根收集 170 桥接＋2 分科 runner；新用例由分科 runner 执行） |
| `python scripts/ci_fast.py --stop-on-error`（lineage 重定向后复跑） | 6 步全绿（ly_fast、bz_fast、root_docs_fast、reading_pipeline、dsh_plugin、holdout_vectors） |
| lineage 缓存重定向后两科分科测试面 | bazi 135 passed、liuyao 159 passed |
| `python devkit/check_reading_pipeline.py` 与 `verify.py --selftest` | 全绿，十类负例全判红 |
| `python devkit/build_release.py --selftest` | 全绿，两次构建 sha256 相同 |
| `node plugins/dsh/scripts/build.mjs` → `--check` → `--dry-run` | 全绿；实际 npm 归档清单核对通过，清理历史残留 |
| `python bin/yi-init.py --check` | 体检全绿（稳定入口、配置、层标记、当前代、两科包、dist 一致） |

未在本轮执行：完整档 `scripts/ci_full.py` 全量（含 tune/holdout 对齐分下限、读数账台、候选池、三级评测等，
耗时较长）；因此本轮不声称两科对齐分基线被重新复跑。引擎规则改动仅涉及问法归类与年份解析，
未改计分方式、期望值或古籍表。

## 四、已知边界与后续建议

1. **对齐分基线需在合并前复跑完整档**：`python scripts/ci_full.py --stop-on-error --no-cache`；
   若任一门因问法归类调整导致分数变化，按 `AGENTS.md §四` 分列 tune/holdout 并逐项解释，不回落期望值凑分。
2. **脏工作树构建**：本轮改动未提交，`dist/manifest.json` 的 `source.kind` 如实为 `worktree`；
   打 tag 前须提交后再用 `--revision` 从提交快照构建，才能得到 `kind=commit` 的发布物。
3. **`--print-paths` 的既有行为**：`workspace/bin/yi.py bazi --print-paths` 不带日期输入仍会走到 chart 并以 rc=2
   报「需要 --datetime/--date」，同时已落盘日志与输出目录——这是既有入口语义，本轮未改，不属于安装代问题。
4. **多机/非 Windows 验证**：CI 工作流为 `windows-latest`；本轮在本地 Windows 实跑，Linux/macOS 未验证。
5. **未采纳的外部建议**：公开面向 GitHub 的发行树、外部基线差分、ai-eval 小集、支持性语义硬门等仍为
   `docs/GITHUB-BENCHMARK-2026-12-14.md` 中登记的待办或观察项，不在本轮范围。

## 五、复跑入口

```bash
python bin/yi-init.py --selftest
python bin/yi-init.py && python bin/yi-init.py --check
python bin/yi-init.py --status
python devkit/build_release.py --selftest
python devkit/check_reading_pipeline.py
python library/reading/verify.py --selftest
node plugins/dsh/scripts/build.mjs --check
python scripts/ci_fast.py --stop-on-error
python -m pytest -q
```

## 六、后续扩样与古籍精读推进（第九百八十六批）

- **阅读试点扩面**：`library/reading/pilot/B001` 从六神章扩读到用神分类定例章、元神忌神仇神章，新增 7 条逐字主张（用神五类定例、三神定义、重父母取旺与合住冲开应期实案）；`B002` 从十八论前四论扩到飞神正论、伏神正传，新增 3 条主张（飞神六类、伏神定义与取法）。两试点合计由 18 条主张增至 28 条，引用章节由 5 章增至 9 章；`verify.py` 与 `devkit/check_reading_pipeline.py` 实跑全绿。
- **单点应期候选池注记**：`BYQ016` 的 `note` 原为结果句，不含占问语义，重放时取用神错误；按底本同行书证回注“问行人·妇占夫到”后，现场重放取官鬼酉伏神、书载应期支酉成为候选首位。开卷历史记录（`open_result`、`result_sha`、`enroll_status`）不改，复验器与开卷器 `--verify` 全绿；构建器 `--write` 重建时保留既有开卷留痕。
- **后续可继续做**：从《易冒》《易林補遺》剩余行号建立新的未开卷候选池（本次仅完成已开卷池的注记修复与阅读扩面，未新增评分集、未改任何对齐分）。

## 七、多智能体边界优化·第一轮（第九百八十七批）

三条互不重叠的实作线并行完成，主线程统一审阅、重录金标准并登记：

| 线 | 边界变化 | 实测结果 |
|---|---|---|
| 六爻应期排序 | 打破静态固定阶序，新增按题类、动静、旺衰、独发与书证机制的动态层（R1–R5），只重排既有候选、不扩池、不按案例分支；总闸与单规则开关可完整回退 | tune 97.2→97.4、holdout 持平 93.6、wikisource 79.9→80.1、zengshan_dz 88.3→88.9、bushi_zhengzong 85.6→85.8；应期 top-1 27.3→29.5，基准应支平均位次 2.28→2.19；金标准有证书证重录，六爻 170 项测试全绿 |
| 八字证据面 | 打破候选池只覆盖两本底本的限制，新增《千里命稿》行首四柱＋断语行的机械提取面 | 入池 74 案、阻塞 29 项，无 expected/verdict/用神，`open_result=null`；提取器 13 类、复验器 18 类负例全红，八字 136 项测试全绿，未改既有读数 |
| 古籍精读 | 阅读试点由 2 本扩到 3 本，真实精读《易林补遗》疾病占断八章 | 143 章/1790 段定界，24 条原文主张、8 章 cited；三本合计 52 条主张、319 章处置，阅读门与书证同步门全绿 |

审阅中接管并修正：八字线子代理中途额度失败，但产物完整，主线程补跑负例自证与分科测试并统一批次号为 859；六爻线因排序层必然导致金标准指纹漂移，按有证书证流程重录并同步 `profile_selection_test.py`。未提交、未推送，CAPABILITY.md 与两科 CHANGELOG 已按实测回挂。

## 八、多智能体边界优化·第一轮落档（第九百八十七批）

- **六爻应期动态排序已默认开启**：`liuyao/scripts/timing.py` 的 `_dynamic_yingqi_order` 五条规则按题类、动静、旺衰、独发与书证机制重排既有候选；总闸 `YI_YINGQI_DYN=0` 可回退旧序。实测 tune 97.2→97.4、wikisource 79.9→80.1、zengshan_dz 88.3→88.9、bushi_zhengzong 85.6→85.8、yiin 85.6→85.8；wikisource 应期 top-1 27.3→29.5、平均位次 2.28→2.19。排序层开启后的读数与旧阶序**新旧不可比**。金标准机械/措辞指纹已按 288 例重录为 `065a201e590c86d1`/`230aa6282daa83ec`，`golden.py verify` 全绿；六爻 170 项 pytest 全绿。
- **八字证据面**：新增《千里命稿》未开卷候选池（859 批）74 案、阻塞 29 项、零重叠；提取器 13 类负例、复验器 18 类负例、专项 pytest 全绿；入 CURATED 治理表后 bazi 治理计数 68→70，账台已回挂；八字 136 项 pytest 与 `check.py --fast` 全绿。未入评分、未改既有读数。
- **古籍真实精读**：新增 B003《易林补遗》试点（143 章/1790 段，疾病占断八章 24 条主张），四类产物与三本合计 52 条主张、319 章处置全部通过 `verify.py` 与阅读门。
- **集成修复**：六爻 CHANGELOG 滑窗超限 17→15（971/972 批滚入历史索引）；书证回验抓到两处引文/行号错误并修正（《易冒》L437 原文无「于」字、《增删卜易》L957 与 L962 分开）；账台 tune/zengshan_dz/bushi_zhengzong/yiin/golden/capability/governance/prose/wikisource 期望值按实测回挂，快速账台 `bad=0`。终检实跑：`check_source_readings`、六爻/八字 `check.py --fast`、根文档门、阅读门自证、三本阅读试点、`scripts/ci_fast.py --stop-on-error` 全部 rc=0；并发下 `check_doc_refs --selftest` 曾因 60s 帽误判，按 817 批口径放宽到 120s，判据未变。

## 九、多智能体边界优化·第二轮（第九百八十八批／第八百六十批）

第二轮原派 `reading-structure`／`eval-cache`／`qianli-open` 三条子任务，三者均因额度失败未留改动；主线程全部接管并统一登记，三条线均已验收。

| 线 | 边界变化 | 实测 |
|---|---|---|
| 六爻评测缓存 | 打破缓存键只看 git 状态与 ids／verbose 的边界，把环境里全部 `YI_*` 行为开关按名排序拼入 sha256 内容寻址键 | 新增 `liuyao/tests/eval_cache_env_test.py` 10 项全过；同一工作树默认 tune strict 97.4%／top-1 70.6%／位次 1.47，`YI_YINGQI_DYN=0` 为 97.2%／64.7%／1.53；wikisource 默认 80.1%／29.5%／2.19，关闸 79.9%／27.3%／2.28；两态分别复现 |
| 八字证据面 | 把《千里命稿》候选池纳入 `open_candidate_pools.py`，显式日主强弱标签机械映射为书载档（相对强弱档最强／中强／次强→偏旺，最弱／中弱／次弱→偏弱；化木／化水等形态词不映射），按预注册一次性开卷 | 74 案可判 25（命中 17／未命中 8）／不适用 49；n<30 故 `aggregate=null`，只报逐例红绿；`result_sha=c1107e39374ff6a1`；开卷器 5 类负例、复验器 22 类负例、提取器 13 类与专项 pytest 全绿 |
| 古籍真实精读·结构解锁 | 给 `library/reading/prepare.py` 加序号＋顿号小节锚，仅当正文区无既有章标题时 fallback；新增 B004《卜筮全书》试点 | 原 0 章 → 86 章/6987 段（conf high）；精读用神机要七章，12 条原文主张、17 条逐字引文；四本合计 405 章、64 条主张；prepare selftest 7 条与阅读门全绿 |

- **缓存键**：`_engine_git_key` 现按 `\0名字=值` 拼入所有 `YI_*` 变量，无关环境变量不改键，恢复开关恢复原键；未改引擎输出、案例、expected 与金标准指纹。
- **候选池开卷**：`verify_qianli_candidates.py` 改为未开卷 null／已开卷合法留痕双态，复算 `result_sha`、核对冻结指标与候选案状态一致；`qianli_candidates_test.py` 双态断言；未入评分分片、未改任何既有对齐分。
- **阅读结构解锁**：新标题判据只在正文区没有任何 A–F 章标题时启用，B001–B003 定界清单重跑逐字段一致；标题与冒号说明排除句读标点，`prepare.py --selftest` 7 条正负例确认「一、动爻可以生克动爻；」这类正文序号句不切章。B004 的 J02-C002 仍为 1947 段大章（约 27.9%），已在试点 README 如实标注，未宣称逐章理想切分。
- **测试登记同步与遗留**：859 扩池后补齐 `case_carry_audit_test`／`case_anchor_census_test`（741 例、候选 258）、`devtools_edges_test`（4 条 qianli 边）、`write_sites_test`（mine_qianli 写点）、`selftest_face_test`（97）、`flag_registration_test`（动态行号 1080）、`bridge_untracked_ledger_test`（3 份待入库原生 pytest）。根 pytest 171 passed／1 failed：唯一红为 `data_tracking_test`，如实指出 `bazi/data/cases/qianli_candidates.json` 尚未 git 入库；为守「不 commit、不 stage」未绕过该门，待用户提交时自然转绿。

## 十、多智能体边界优化·第三轮（第九百八十九批）

- **修复类目章段数累计缺陷**：`library/reading/prepare.py` 的 `is_cat` 分支开新章漏清 `para_idx`，令 `cat_mode` 底本每章 `paragraph_count` 累加。《断易天机》旧读数 7/32/39…末章 1383/1383 为假性「吞全文」、置信度 low；补 `para_idx = 0` 后 104 章 / 1383 段，逐章段数与 parents 实际一致、conf high，B001–B003 定界重跑不变。
- **修复 G 模式被 D 过滤误杀（独立审计发现）**：`prepare.py` 的「后随散文」验证原条件 `chap[2] >= 3` 把 G 模式（序号＋顿号，索引 8）一并套进去，下一行是「1、父母：」「（一）」等短行的 16 个真小节标题被丢弃。改为只用于 D/E/F（索引 3–7）后，B004《卜筮全书》从 86 章 / 6987 段恢复为 **102 章 / 6971 段**，真实精读扩到用神机要八章（新增「七、六亲取用」），**13 条主张 / 22 条引文**；B001–B003 定界清单不变。
- **校验门补强**：`verify.py::load_prepared` 增逐章 `paragraph_count` 与 parents 归属一致、各章之和等于总段数、parents 不得含 manifest 未列章节；新增 `check_citation_coverage` 复算覆盖计数与 uncited 清单；`check_schema_skeleton` 拒绝 schema 未知键。selftest 增负例⑪（累加计数）、⑫（覆盖计数陈旧）、⑬（schema 未知键），共 **十三类**全过。同步清理 B001 陈旧覆盖计数（129 章 / cited 3 / uncited 126）、B002 schema 外字段（scope_note／book_line／note 归并至 notes 或删冗余）、B005 uncited 只列有正文章（94 项）；`check_reading_pipeline.py --fast` 的 `reprepare=False` 语义修复（此前仍重跑定界）。
- **第五本真实精读试点 B005**：`library/reading/pilot/B005` 用《断易天机》占天时晴雨主题，精读 J00-C094–C098 五章，13 条原文主张、15 条逐字引文；C093 背景、5 个空章 empty、93 章 not_read。五本合计 **525 章、78 条主张**，`verify.py` 与 `check_reading_pipeline.py`（含 `--fast`）全绿；独立只读审计子代理 `reading-auditor` 复核并指出上述问题，均已整改。
- **边界与诚实**：本轮未改引擎判据、案例 expected、计分口径或金标准指纹；新增证据只扩大阅读覆盖，不构成现实预测命中率声称。

## 十一、多智能体边界优化·第四轮（第九百九十批／八字第八百六十一批）

- **真实缺陷（案例时刻还原）**：`find_solar_date` 旧实现固定取交节日 12:00，且 `resolve_case_time` 按 `boundary="day"` 还原；2026-11-24 起引擎主口径为 instant，交节日正午仍属旧月——ZS003（2022-11-07 甲子日，立冬 18:45）被还原成戌月，派生 `use_god_wangshuai=休`、`use_god_muku=入月墓`，与书载「死／不入墓」不符；ZS011（2024-02-04 戊戌日，立春 16:26）被还原成丑月，派生「旺」与书载「死」不符。
- **通用修复**：`kernel/yishu_core/common/ganzhi_calendar.py::find_solar_date` 新增 `boundary` 参数（默认 day 不变）；instant 时只在交节当天依次试 12/18/20/8/6/0 时并只取新月令时点，非交节日 12:00 不变，避免把命中提前到 0 时的假最优候选。`liuyao/eval/case_runner.py::resolve_case_time` 改走 instant 并保留交节安全时点；经 `sync_kernel.py --write` 分发两科。全库扫描：初版把多时点用于所有日曾影响 42 例（其中 26 例为 0 时假候选），收紧后仅 16 个交节日案例改变（ZS003/011/027/028、BZ0492、WS024/046/048、WSD011、ZDP046/069/147/025/096/180/038），其余案例两口径同日期。
- **实测读数（新旧不可比）**：tune 97.4→**98.1%**（`use_god_wangshuai` 14/16→16/16、`use_god_muku` 15/16→16/16）；holdout 93.6% 持平；wikisource 80.1→**80.4%**、top-1 29.5→**31.8%**、平均位次 2.19→**2.15**、top-3 61.4→**63.6%**；prose_holdout 70.3→**70.6%**、direction 70.5% 持平；zengshan_dz 88.9、bushi 85.8、yiin 85.8、yilin 91.2、bushi_quanshu 96.0、suigui 44.5、yingqi 90.5 均持平。账台四项期望（tune／wikisource／wiki top1/top3／prose）按实测重挂，`readout_ledger.py --quick` bad=0。
- **边界与诚实**：未改案例 expected 或计分口径；288 例金标准双指纹 `065a201e590c86d1`／`230aa6282daa83ec` 零漂移；两科 pytest、两科 `check.py --fast`、`golden.py verify` 全绿。ZS003/ZS011 等 6 例在 `check.py` 仍按既有 `CALIBER_PENDING` 只提示不判红——本批只让引擎的月令派生与书载档一致，不把 instant 口径强加给书侧两说。上述分数仍是古籍案例对齐分，不代表现实预测命中率。

## 十二、多智能体边界优化·第五轮（第九百九十一批）

- **H 模式解锁《文王金钱课》**：`library/reading/prepare.py` 新增 `HEXAGRAM_RE`／`_match_hexagram_heading`，识别「卦名＋四字吉凶象」课辞条目；仅在正文区既无 A–F 章标题也无 G 序号小节时启用，B001–B005 定界不变。四字吉凶象收尾排除「混天甲子（地支从下往上装）」等前编说明；正文起点取第一个 G/H 标题（L49），前编 L1–L48 不入章枚举。
- **实测**：原 0 章 / 0 段的《文王金钱课》→ **26 章 / 156 段**、`structure_confidence=high`；底本只含 26 个卦课条目（非完整六十四卦），已如实标注。`prepare.py --selftest` 扩为 10 条正负例（卦名标题收、前编说明不收）。
- **第六本试点 B006**：`library/reading/pilot/B006` 精读乾为天至火天大有八课（J00-C001–C008），8 条原文主张、17 条逐字引文；其余 18 课 `not_read`。六本合计 **551 章、86 条主张**，`verify.py`（schema/覆盖/逐章段数/引文/处置四门）与 `check_reading_pipeline.py` 全绿。
- **边界与诚实**：未改引擎判据、案例 expected、计分口径与金标准指纹；新增证据只扩阅读覆盖，不构成现实预测命中率声称。

## 十三、多智能体边界优化·第六轮（第八百六十二批）

- **修 G 模式目录跳过**：`library/reading/prepare.py` 在正文无 A–F 章结构、回退到「序号＋顿号」小节时，旧回退把正文前的目录整切成 0 段空章。《滴天髓阐微》原 124 章 / 5688 段（含 62 个目录空章）改为按「下一非空行是长散文」定位正文起 L69 → **62 章 / 5687 段**，`structure_confidence=high`，无 0 段空章；B001–B006 定界清单逐字段不变。
- **第一本八字类阅读试点 B007**：`library/reading/pilot/B007` 真实精读《滴天髓阐微》体用、精神、月令、生时、中和五章（J00-C013–C016、C018），**10 条原文主张、13 条逐字引文**，其余 57 章 `not_read`；七本合计 **613 章、96 条主张**，`verify.py` 与 `check_reading_pipeline.py` 全绿。
- **边界与诚实**：未改推演判据、案例 expected、计分口径与金标准指纹；本批只修阅读定界与新增真实精读试点。底本为八字类，突破此前六本全为六爻类底本的证据面限制。

## 十四、多智能体边界优化·第八轮（第八百六十三批）

- **真实缺陷（八字调候案例反查口径）**：`bazi/dev_tools/build_tiaohou_cases.py` 的 `find_datetimes()` 用内核默认 `day` 边界扫描 1984–2003 的公历时刻，而引擎 `chart` 用 **instant** 边界。八例调候案例的 `pillars.datetime` 落在交节当天 10:00，在 instant 口径下仍属上月，`tiaohou` 表取错月令——tune 掉 MT455/464/474 三例、holdout 掉 MT034/035/045 三例。
- **修复与同步**：构建器改走 `ganzhi_of(..., boundary="instant")`；新增 `sync_existing_datetimes` 与 `--sync-only`（只同步存量 datetime、不新增案例）；同步 **8 例** `bazi/data/cases/bazi_classical_cases.json` 的 datetime。不改 `expected`、`source_quote`、`content_key`，不反推 expected。
- **实测读数（第八百六十三批，新旧不可比）**：八字 tune strict **95.1% → 100.0%**（n=61，tiaohou 60/60）；holdout **98.9% → 99.5%**（n=298，tiaohou 51/51，pattern 53/53，pillars 227/232、ten_gods/hidden_stems 208/213）。账台 `bazi.holdout` 与 `bazi.holdout 分维` 按实测重挂，`readout_ledger.py --quick` **bad=0**。
- **边界与诚实**：未改引擎判据与案例书载真值；旧 95.1／98.9 归档，与 863 后不可比；上述分数仍是古籍案例对齐分，不代表现实预测命中率。

## 十六、多智能体边界优化·第十轮（第八百六十五批）

- **真实缺陷（阅读定界器对《》章标题失明）**：`library/reading/prepare.py` 的标题模式此前覆盖 A–F（章第X、论…第X、辟辨…之谬、问答体等）与回退 G 序号小节、H 卦名四字象；《渊海子平》正文用《》圈起章名，旧跑 **0 章 / 0 段、conf low**，整本书无法进入阅读流水线。
- **通用修复**：新增 I 模式 `BOOK_TITLE_RE`，只认「整行 `《…》` 圈起的 2–30 字章名（可含全角空格）＋紧随 ≤12 字且不含 ★ 的短说明」，兼容《论　五　行　生　剋　制　化》各有所喜所害例、《干　支　体　象》天　干、《宝法》第　一／第　二；**排除《诗诀》★…、《甲》★…**这类「短标题＋★＋歌诀正文」行。模式只在正文区既无 A–F 章、也无 G 序号小节、也无 H 卦名条目时启用，B001–B007 定界逐字段不变。`--selftest` 扩到 16 条，新增 I 正例 3 条、诗诀与单字《甲》负例 3 条。
- **第二本八字类阅读试点 B008**：`library/reading/pilot/B008` 真实精读《渊海子平》五行生剋制化（J00-C003）、日为主（J00-C004）、月令（J00-C005）、大运（J00-C008）、弃命从杀论（J00-C071）五章，**10 条原文主张、13 条逐字引文**，其余 72 章逐章 `not_read`。定界 **77 章 / 2366 段、正文起 L27、conf high**，无 0 段章；八本试点合计 **690 章、106 条主张**。
- **验证与边界**：`prepare.py --selftest` 16 条、`verify.py --selftest` 十三类、`check_reading_pipeline.py --selftest` 三类通过；`verify.py --asset …/B008/asset.json --prepared …/B008` 全绿；`devkit/check_reading_pipeline.py` 全绿（8 本、690 章、106 条主张，定界器重跑与登记一致）；quick 账台 bad=0（41/47、跳 6）；`scripts/ci_fast.py --stop-on-error` 6 步全过（首次并发组内 dsh_plugin 偶发竞态红，单独复跑与二次 CI 均 rc=0）；根 pytest 171 passed／1 failed，唯一红仍为既知未入库 qianli 候选池。未改推演判据、案例 expected、计分口径与金标准指纹；B008 只确认定界与选章可复现，`reader_status=engineering`，不宣称已精读全书。

## 十五、多智能体边界优化·第九轮（第八百六十四批）

- **真实缺陷（《穷通宝鉴》命例反查口径）**：`bazi/dev_tools/build_bazili_cases.py` 旧用 `boundary="day"`，午时按年／月／日三柱筛日后再直接取时支代表中点；引擎 `chart` 已是 **instant**。5 例 MP 命例的 `pillars.datetime` 在交节当天但时支早于交节时刻，月柱（MP118 还含年柱）被算成旧月／旧年：MP100/118/176/178/374，四柱之外的月柱十神与月支藏干一并失真。
- **通用修复**：新增 `candidate_clock_times()`（时支内取 `:30` 中点锚与 `:05`／`:55` 首尾安全边；子时含 00/23 两段）、`build_datetime_options()`（年柱每 60 年筛候选年→日柱筛日→命中日才用完整 `ganzhi_of(instant)` 复核四柱）、`sync_existing_datetimes()` 与 `--sync-only`；合法存量保留，不合法者取日历日差最小、再钟点差最小的合法锚点。新增正常增行的 `(book, source_quote)` 判重与 argparse `--help`。只改 `pillars.datetime`，不改 expected／source_quote／note／id／计分口径／golden。
- **同步 5 例**：MP100 2072-11-06 00:30→23:30；MP118 2060-02-04 03:30→2000-02-19 03:30；MP176 2003-03-06 07:30→08:30；MP178 2003-03-06 00:30→23:30；MP374 2046-04-04 03:30→1986-04-19 03:30。独立核验 `ganzhi_of(..., boundary="instant")` 对 `expected.pillars` **174/174** MP 命例全等；全库 359 例未增删；`--sync-only` 二次复跑同步 0 例。
- **实测读数（第八百六十四批，新旧不可比）**：tune **100.0%**（n=61）持平；holdout **99.5%→100.0%**（一位小数，n=298），pillars **227/232→232/232**、ten_gods／hidden_stems **208/213→213/213**、tiaohou 51/51、pattern 53/53、cong_ge 19/20、shensha 5/5；满分例数 **292→297/298**，仅 ZC014 98.1%（从格真假），故 100.0 是四舍五入而非满分饱和。上述均为古籍案例对齐分，不代表现实预测命中率。
- **基线与登记**：`check.py` BASELINE.holdout 99.5→100.0、DIM_HITS holdout pillars/ten_gods/hidden_stems 上抬、FULL_CASES 292→297；`check_floors.snapshot.json` batch `2026-12-27-mp-instant`；README／EVAL-PLAN／CAPABILITY／readout_ledger 同步。账台修复 `QUICK_SKIP` 分维标签陈旧未匹配（此前名义跳过 5 实跑 43），并处理全量账台抓到的 863 批遗留常量基线项（tiaohou94.1／b39 → 100.0／b42），全量 **47/47 一致（bad=0）**、quick **41/47 跳过 6（bad=0）**。`write_sites_test.py` 写点指纹补两条。
- **验证与边界**：`floor_ratchet_test`、`write_sites_test`、`entry_docs_test`、`chlog_window_test` 全过；八字全量 `check.py` rc=0；`ci_fast.py` 6 步全过；根 pytest **171 passed／1 failed**，唯一红为既知未入库 `bazi/data/cases/qianli_candidates.json`（`data_tracking_test`，未 commit/stage 绕过）。未改引擎判据与金标准指纹；工作树仍未提交。
