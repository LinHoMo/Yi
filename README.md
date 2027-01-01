# 易（Yi）

Yi 从古籍与古史出发，分开研究八字与六爻。目标是逐步建立能解释现实、能被反例修正的数学世界模型。先问**一条规则从哪里来、为什么这样推、换个条件还成不成立**。把古籍异说还原成可以复算、可以互相竞争的解释，再用验证结果改进实际推演。能否在同一批未见结局的事件上比只看背景少犯错，是对现实预测能力的检验。

## 研究顺序

1. **研究规律。** 同时追溯原文、历法和社会环境，比较流派共有的结构与分歧，为可能的自然或社会机制设计能推翻它的实验，再用独立盲测检查现实表现。[两个研究示例](docs/INTERDISCIPLINARY.md#从规律到实际推演)说明如何区分这些证据。
2. **把经得起检验的部分做进推演。** 先让程序复算前提、分支、结果与翻转条件。每个判断写明已验证到哪一层。书证、数学自洽、实现一致和现实有效分别核查，不把其中一层的通过当成其他层的证明。
3. **并行发展应用与理论。** 在具体问答中帮助人理解处境、可选行动和代价。同时把适用范围、反例和新解释整理成可以被后人质疑、复验和修订的现代易学体系。

## 项目进度

| 工作 | 八字 | 六爻 |
|---|---|---|
| 数学定义与复算 | [强弱和格局](bazi/docs/MATH-MODEL.md)已按日界和时干分解 | [得分与改档](liuyao/docs/MATH-MODEL.md)检验单爻与多爻交互，另查[六亲的视角与先后](docs/INTERDISCIPLINARY.md#六亲的视角与先后) |
| 限期事件候选 | [90 天结课](bazi/docs/EVENT-PILOT.md)比较同一背景模型加入生扶、克泄耗前后的错判 | [七天回复](liuyao/docs/EVENT-PILOT.md)直接判断证据不足，另设仅用合格历史学习的对照 |
| 反证与边界 | 用[相同背景组合](docs/FORECAST-PROTOCOL.md#背景本身能否解释增量)检验线性对照遗漏的规律，另设[原始出生信息对照](bazi/docs/EVENT-PILOT.md#原始出生信息对照)检查结构增量是否为代理 | 用[首次回复的多期限检验](docs/EVENT-HORIZONS.md)检查窗口嵌套、失访和样本支持，并用[全背景对照](docs/FORECAST-PROTOCOL.md#改用全部登记背景后还剩多少)检查增量是否只来自被省略的字段 |
| 逐条核对执行依据 | [八字原文、限制及反例](bazi/docs/RULE-EVIDENCE.md) | [六爻原文、限制及反例](liuyao/docs/RULE-EVIDENCE.md) |
| 相对背景的增益 | 尚未证实 | 尚未证实 |

[能力声明与验收阶段](CAPABILITY.md) · [同题背景对照协议](docs/FORECAST-PROTOCOL.md) · [采样与盲核操作单](docs/CONFIRMATION-SAMPLING.md) · [子时研究与复算](docs/BOUNDARY-RESEARCH.md) · [古籍命题与跨学科检验](docs/INTERDISCIPLINARY.md)

```powershell
python -B devkit/research_status.py
python -B devkit/research/event_pilot.py --selftest --json
python -B devkit/research_status.py --replay bazi
python -B devkit/research_status.py --replay liuyao
```

默认列出研究范围与下一步。重放命令只运行本科结构实验和合成自检，不读取真实登记。当前提供本地开发版，Codex 和 DSH 共享引擎。用户输入、日志与推演记录留在本地。

## 目录与入口

从[文档导航](docs/INDEX.md)查找研究方法、书证和变更记录。改代码前先读[贡献规程](AGENTS.md)和[四段契约](CONTRACT.md)。

| 要做的事 | 从这里开始 | 边界 |
|---|---|---|
| 推演和出报告 | `bazi/scripts/`、`liuyao/engine/` 与 `liuyao/scripts/` | 两科独立。案例只供各科 `eval/` 评测 |
| 查古籍与引文 | [书库](library/README.md)、[阅读契约](CONTRACT-READING.md)、`protocol/` | 底本、阅读记录和书证审核分开保存 |
| 检验预测 | `devkit/research/`、[验证协议](docs/FORECAST-PROTOCOL.md) | 逐科比较同题背景，真实登记留在仓库外 |
| 修改内核与共用检查 | `kernel/`、`devkit/shared/` | 同步生成本科 `core/` 与 `dev_tools/` 中的共享文件 |
| 运行回归 | `scripts/ci_fast.py`、`scripts/ci_full.py` | 根目录的 pytest 入口用子进程隔离两科 |
| 构建与接入 | `bin/`、`runtime_template/`、`plugins/` | 发行 Codex 与 DSH。Magpie 复用 DSH 工具定义 |

**本地文件**　`dist/` 存构建包，`scratch/` 存临时实验。运行区 `workspace/` 同时保存引擎、配置、报告、日志和本地归档，清理构建缓存时须保留用户资料。历史设计及复现记录可从[归档索引](docs/archive/README.md)查找。代码许可与材料来源见 [LICENSE](LICENSE) 和 [NOTICE.md](NOTICE.md)。

## 使用者路径（首次成功）

**插件支持 Codex 和 DSH**。安装包分别为 `yi-codex.zip` 和 DSH 的 `.tgz`。
构建、安装和回滚见 [发行说明](devkit/RELEASE.md#离线安装和回滚)。已通过 Magpie 接入 Yi 的宿主无需再启用同名工具。

本地排盘、推演与报告导出使用 Python 3.12–3.14 标准库，可以离线运行。

**首次初始化**会按模板创建运行区、构建并安装两科技能包。

```bash
python bin/yi-init.py          # 构建新代并切换，已有本地配置和报告保留
python bin/yi-init.py --check  # 只体检，不写盘
python bin/yi-init.py --status # 当前安装代与可回滚代
```

普通使用者只走运行区入口 `workspace/bin/yi.py`，产物只落 `workspace/out/` 与
`workspace/logs/`，不回写源码树：

```bash
# 八字·公历精确时刻
python workspace/bin/yi.py bazi --datetime "1990-05-20 12:00" --gender 男
# 八字·只给日期与时辰（时辰未知按受限读法，不补占位时柱）
python workspace/bin/yi.py bazi --date "1990-05-20" --hour-branch 午
# 六爻·具体一事（手动六爻，从下往上六个爻值）
python workspace/bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "问一件具体的事"
# 六爻·出单文件网页报告（窄屏自动改用上下叠放卦盘）
python workspace/bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "问一件具体的事" --fmt html
# 两个内部样板。加 --save-run 返回记录号供后续按原盘导出。
python workspace/bin/yi.py bazi --datetime "1990-02-09 04:30" --gender 男 --question "身强还是身弱，调候和扶抑有什么分歧？" --compare-profile bazi.profile.qianli_minggao --save-run
python workspace/bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --datetime "2026-12-10 15:00" --question "货款月底前能否到账" --compare-profile liuyao.profile.yimao --save-run
# 将记录号换成上一步返回的 run_id，八字同样支持
python workspace/bin/yi.py liuyao --from-run "记录号" --fmt html
# 打印解析后的技能目录、产物与日志路径
python workspace/bin/yi.py bazi --print-paths
```

- 离线命令默认用单进程完成排盘、推演和报告，旧命令里的 `--inproc` 仍可保留。需要逐段隔离时可加 `--subprocess`。两种模式遇错都停止，不会自动换模式重排。
- 报告在 `workspace/out/<日期>/<科>_report.md`（两科加 `--fmt html` 时为 `.html`）；同目录留有盘面与推演 JSON 供复核。
- 安装走**不可变版本代**：`dist/` 校验后整体装入 `workspace/runtime/generations/<id>/`，
  `runtime/current.json` 原子指针同时选择两科与入口；升级失败时旧代不动，
  `python bin/yi-init.py --rollback` 一条命令切回上一代，`--prune KEEP` 显式清理旧代。
  三层目录映射与永不公开清单见 `docs/ARCHITECTURE-THREE-LAYERS.md`。

## 源码开发路径（贡献者）

校勘两种转录本时按登记口径折简，使用 zhconv 1.4.3。完整回归还需要 pytest 与 Node.js 22 或以上版本。新克隆先按上节运行初始化，建立待验的技能包与运行区。

改规则、契约、门禁或内核时，在仓库根与两科目录内工作；开发临时件与评测缓存落 gitignore 的
`scratch/`、`data/cache/`——这是开发路径，不是使用者运行路径。

```bash
python -m pip install pytest zhconv==1.4.3
python bazi/dev_tools/check.py --fast     # 八字质量门
python liuyao/dev_tools/check.py --fast  # 六爻质量门
python -m pytest -q                       # 全仓测试（桥接＋分科子进程隔离，见 AGENTS.md §二）
python scripts/ci_full.py --no-cache      # 完整回归，含根测试
```

六爻源码直跑须先切到 `liuyao/` 目录（本科脚本按科目根解析路径）：

```bash
cd liuyao
python scripts/chart.py --mode manual --yao "7,8,9,7,6,8" --question "问一件具体的事"
cd ..
```

可选：`python kernel/sync_kernel.py --check`、`python devkit/sync_devkit.py --check`
（验证生成物与真源逐字节一致）。评测集缓存等可重生产物按各科 `dev_tools/check.py` 与
`eval/evaluate.py` 的说明重生；缺可重生产物时门如实报缺，不冒充通过。

## 能力边界

### 当前支持

- **八字**：公历日期/时刻排四柱；另支持农历输入（1901–2099，含闰月显式标志）与显式
  真太阳时校正（须同给经度与时区偏移）；时间精度四态——精确到分钟、仅时辰（十二支）、
  大致时段（凌晨／上午／下午／晚上，只给候选时支、不产唯一盘）、完全未知（只排年月日，
  不补时柱）；性别记录用于大运顺逆；未开真太阳时校正时，经度仅作地点记录与近界提示。
- **六爻**：铜钱／时间／数字／手动四式起卦；装卦、纳甲、世应、六亲、六神、旬空、
  伏藏、动变、格局与应期窗口。
- **通用**：案例库与解读物理隔离；结论可回查机械因子与古籍引文；确定性指纹回归。

### 当前不支持 / 不声称

- **六爻农历与真太阳时**：六爻按公历时刻起卦，问题可包含农历节日期限，起卦时刻不做真太阳时校正；
  `--longitude` 仅记录、不参与推算（两科零耦合，六爻不复制八字历法模块）。
- **未登记时区的沿革反推**：`--tz` 只解析随包 tzdata 在册的 IANA 时区名；`--utc-offset` 为标准时
  偏移（不含 DST），不做历史 DST 推断；时区拿不准时按未知处理，不默认按 UTC+8 反推。
- **现实预测**　古籍对齐分仅作回归。推演得分未经现实校准，不可当作事件概率。以独立前瞻研究分科检验背景增益。
- 医疗、法律、投资等重大决策以专业意见为准；不输出"注定／一定"式终极断语。

### 历法与时区（农历／闰月／真太阳时：已实现部分与仍不做的部分）

**① 已实现（八字排四柱；离线纯机械，过历法锚点金标；口径细则见
`bazi/references/bazi_time_input.md`）**

- **农历换算**：`--calendar lunar --lunar "农历YYYY-M-D"`，闰月另给 `--leap`；离线年表
  `bazi/data/lunar/lunar_table.json` 覆盖 **农历 1901-01-01 … 2099-12-31**（表来源 MIT
  许可，见同目录 `ATTRIBUTION.md` 与 `LICENSE-cnlunar-MIT`）。六爻的 `liuyao/data/lunar/`
  为同一 MIT 年表的独立副本，只用于把春节／元宵／端午／七夕／中元／中秋／重阳／腊八／除夕
  等节日期限换算成公历日期；不参与四柱排盘。
  - 拒绝情形（一律 **rc=2、不落盘**）：月/日格式非法、年份超出 1901–2099、当日在该月不存在、
    `--leap` 标在非闰月、该年该月有闰月而未给闰月标志（歧义拒绝，不猜平月/闰月）。
- **真太阳时校正**：`--true-sun` 须与 `--longitude`（东经为正，[−180, 180]）、
  `--utc-offset`（小时，[−12, +14]，标准时偏移、东经为正）或 `--tz <IANA>` **同给**；
  标准经线 = 标准偏移×15°，经度差按每度 4 分钟折地方平时，再加 NOAA 截断式均时差（EoT）。
  - 精度：NOAA 截断公式，锚点校验最大偏差 **0.81 分钟**，门限 ±1.5 分钟；缺经度、缺时区
    偏移、经度/偏移越界、`--tz` 与 `--utc-offset` 同给一律 **rc=2** 拒绝。
  - **DST 口径**：`--tz` 经 zoneinfo 解析历史规则、扣除 DST 后归一标准时（发 `dst_normalized`）；
    `--utc-offset` 只表示标准时偏移、不含 DST，不做历史 DST 推断；中国 1986–1991 夏令时窗口内
    仍给偏移 8 只发 `dst_review_cn` 复核、不改柱。
- **交节边界**：默认按交节**瞬间**分柱（年柱立春、月柱十二月「节」，`t < instant` 取前一年/月）；
  交节落在不确定窗口内显式标 `boundary_certainty=ambiguous` 并给 before/after 两候选；
  `--boundary day`（整日切换）无古籍明文，显式选用时发 `boundary_day_no_source`。
- **未知时辰不伪造**：缺输入按受限读法标注（分钟／时辰／大致时段／完全未知四态），
  不静默补占位时柱、不塞空壳时刻。

**② 仍不做（不半接、不提供占位参数）**

- **未登记时区的沿革反推**：`--tz` 只认随包 tzdata 在册的 IANA 名；不在册或偏移存疑时按未知处理，
  不用默认值猜测填充。
- **超范围农历**：1901 年前／2099 年后的农历不外延、不猜测。
- **六爻历法换算**：六爻的农历年表只用于所问期限；时辰归属争议用 `--hour` 显式覆盖，
  子时口径用 `--zi-hour-type`／`--distinguish-zi-hour` 显式声明。
- **旧引擎入口遗留**：旧 `python -m engine` 内一版未过历法金标的经度近似折算（简化经度偏移＋
  均时差近似）仍属实验口径、不对外出结论，不视为受支持的真太阳时能力；其去留另行处置。

**③ 与「未知时间不伪造」的衔接**：时间或历法无法确定时，宁可拒绝或显式标记精度受限，不输出
假精度（与 `CAPABILITY.md`「历法与时间输入边界」同口径）。

## 口径

机械运算（起局、装卦、纳甲、世应、六亲、六神、旬空、旺衰、应期、格局）只能由代码产生，
语言模型只做解释；案例库与解读物理隔离；评分口径见 `CAPABILITY.md`，四段职责见 `CONTRACT.md`。

## 阅读流水线与书证真源

新知识须走**阅读流水线**。底本逐章登记阅读与排除理由，
逐字引证、可回指原文（契约本体见 `CONTRACT-READING.md`）。

- **书证单一真源**：底本登记册 `library/books/registry.json`（sha256/bytes/subject），
  两科 `data/sources/` 是其分发产物，由 `library/sync_library.py --check` 对账。
- **阅读五步**：定界（`library/reading/prepare.py`，稳定锚点）→ 萃取（claim 卡逐字比对）→
  合并（跨版本冲突登记 divergences）→ 分层（书证/规则/案例三层，案例与交付路径物理隔离）→
  校验（`library/reading/verify.py`，覆盖复算＋处置账对账）。
- **卡片四类**：quote（逐字引文＋行号锚点）/ rule（机械判据＋书证）/ case（候选池，隔离）/
  concept（术语对照）；每张带 provenance 与版本。
- **主张不超出引文支持范围**：`read_cited` 卡的每条主张须能指出锚点引文里哪一句支持哪一层
  主张（832 批立约）；隔离评审必须独立取证，不复用生成侧检索结果。
- **进度**：运行 `python devkit/check_reading_pipeline.py` 核查试点，按底本分别跟踪精读和复核。`python library/reading/extract.py --book-id B001 --blind` 生成隔离复核题面。完整阅读还要逐章核实正文与缺卷。
- **许可边界**：古籍原作为公有领域；维基文库转录本 CC BY-SA 4.0、殆知阁转录本授权状态
  如实登记为 unknown（逐条见 `docs/SOURCE-LICENSES.md`）；本仓只做逐字回验引用，不改写原文。
