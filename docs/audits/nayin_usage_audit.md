# 纳音使用审计报告

- 对应 OPT：**OPT-shenfeng_tongkao_dz-02**（纳音使用审计——与本书批判立场的兼容性）
- 审计脚本：`tools/audit_nayin_usage.py`（可复跑，**只读**；2026-10-08 由
  `disciplines/ming/dev_tools/` 移出——本脚本的反事实探针同时 import 六爻与命科两科模块，
  留在学科目录内即构成 ming→liuyao 反向依赖，违反 AGENTS.md §二 依赖方向单向）
- 复跑命令：`python tools/audit_nayin_usage.py`（EXIT=0 为通过）
- 审计日期：2026-10-07
- 审计前读数：liuyao tune strict 96.8%／legacy 99.7%、holdout strict 90.2%／legacy 92.9%；
  ming tune 100.0%／holdout 96.2%；meihua/zeji/xiaoliuren 均 100.0%

## 一、审计要回答的问题

《神峰通考》对纳音持**批判立场**（本书通篇以月令用神为主，纳音只作旁参甚至贬为妄说）。
本项目 `core/yishu_core/symbols.py` 收了 `NAYIN`／`NAYIN_TO_ELEMENT` 全表，
故必须证明一件事：

> **纳音在引擎中只作「排盘取值」与「叙述取象」层，不参与任何吉凶判断。**

否则即与本书立场冲突，且违反 AGENTS.md 铁律一（吉凶断语不得进结构层）。

## 二、方法：静态分类 + 动态反事实（双向证据）

### 2.1 静态分类

扫描全仓 `*.py`（排除 `.git`／`__pycache__`／`site`／`modernized`／`archive`／
`node_modules`／`scratch` 与脚本自身），凡命中 `nayin`／`NAYIN` 的行按上下文分三类：

| 类 | 判据 | 命中 |
|---|---|---|
| **A 排盘取值** | 取名、安星、渲染字段，无结论性字段同现 | 80 |
| **B 叙述层** | 与 `description`／`narrate`／`append`／`str(` 同现 | 8 |
| **C 判据层（红线）** | 与 `final_score`／`score`／`verdict`／`strength_score`／`useful`／`taboo`／`bias`／`weight` 等**结论性字段同现** | **0** |
| 注释/文档 | 行首为 `#` 或引号开头 | 30 |

**结论：判据层消费 0 处。** 逐文件消费点数（去掉注释）：

```
16  disciplines/ming/scripts/pattern.py
11  core/yishu_core/symbols.py
 9  core/yishu_core/ming_tables.py
 8  core/yishu_core/shensha.py
 8  disciplines/liuyao/scripts/classical_enhancements.py
 7  disciplines/liuyao/scripts/liuyao_step5.py
 5  disciplines/ming/scripts/analyze.py
 5  tools/core_selftest.py
 4  disciplines/liuyao/tests/smoke_test.py
 3  disciplines/liuyao/scripts/chart_tables.py
 3  disciplines/liuyao/scripts/classical_analysis.py
 1  disciplines/liuyao/scripts/engine_format_report.py
 1  disciplines/ming/scripts/chart.py
 1  disciplines/ming/scripts/render.py
 1  tests/test_shensha.py
 1  tools/check.py
```

### 2.2 动态反事实（**带负例自证**）

静态分类可能漏（纳音可能经中间变量间接进判定），故再做动态验证：
在子进程内把 `core.symbols.NAYIN` **整表替换为伪值**（每个值前置「伪」），
并重绑 `nayin_of` 到 `relations`／`shensha`／`ming_tables` 三个已 `from-import` 的模块，
然后跑完整 `tools/eval.py`，比对两科读数。

**负例自证（铁律四.5：注入必须自证生效，否则「读数不变」是假证据）**：

```json
{"gz": "甲午",
 "core_before": "沙中金",  "core_after": "伪沙中金",
 "chart_before": "沙中金", "chart_after": "伪沙中金",
 "injection_effective": true}
```

⇒ 注入**确实生效**（core 与学科层都看到伪值），不是「改了没生效所以读数不变」。

**读数对照（baseline vs 整表伪值）**：

| 科 · split | baseline | NAYIN 全表伪值 | 差异 |
|---|---|---|---|
| liuyao tune strict | 96.8% | 96.8% | 0 |
| liuyao tune legacy | 99.7% | 99.7% | 0 |
| liuyao holdout strict | 90.2% | 90.2% | 0 |
| liuyao holdout legacy | 92.9% | 92.9% | 0 |
| ming tune strict | 100.0% | 100.0% | 0 |
| ming holdout strict | 96.2% | 96.2% | 0 |
| meihua tune/holdout strict | 100.0% / 100.0% | 同 | 0 |
| zeji tune/holdout strict | 100.0% / 100.0% | 同 | 0 |
| xiaoliuren tune/holdout strict | 100.0% / 100.0% | 同 | 0 |

**十二项读数逐项相同。** 这是**比静态分类更强**的证据：纳音取值即使全错，
对齐分与一致率也**完全不动**，说明它对判定层零影响。

## 三、逐消费点定性（为什么都属 A/B 类）

| 消费点 | 实际用途 | 类 |
|---|---|---|
| `core/symbols.py:541-577` `NAYIN_COUPLETS`／`NAYIN`／`NAYIN_TO_ELEMENT`／`nayin_of` | **表定义本身**（六十甲子纳音名＋五行），只做查表 | A |
| `core/shensha.py:303-306`（表在 `:170`） `TONGZI_NAYIN_TARGETS` | 童子煞按**纳音五行**取候选落点——神煞安星是机械步骤（AGENTS.md 铁律一：吉凶解读不在安星层） | A |
| `core/ming_tables.py:192-193` `ming_gong`／`shen_gong` 的 `nayin` 字段 | 命宫/身宫**排盘字段展示** | A |
| `core/ming_tables.py:367`（函数 `:426`） `NAYIN_XIANGGE`／`nayin_xiangge_matched` | 《兰台妙选》纳音取象格**粗筛「体」**，注释明写「**更不产出任何吉凶**」（AGENTS.md 铁律一） | A |
| ~~core/ziwei_tables.py:193-200~~ | 已移除 | A |
| `ming/scripts/chart.py:51` `"nayin": nayin_of(gz)` | 四柱排盘**字段** | A |
| `ming/scripts/render.py:28` | 排盘**表格渲染列** | A |
| `disciplines/ming/scripts/pattern.py` — **查无 `nayin_quxiang`**（2026-10-08 复核：`grep -n nayin_quxiang pattern.py analyze.py` 零命中） | 《五行精纪》**性质名**数据已建（`disciplines/ming/data/nayin_quxiang.json`，56 柱，命定吉凶词在建表阶段整条弃用），但**接线未落地**；本行 2026-10-08 前写作「pattern.py:1300 已接」，属对代码的不实记载，已订正 | C（待接线） |
| `disciplines/ming/scripts/analyze.py` — **查无纳音 verdicts 条目**（`:109-111` 实为十神组合/通关/病药） | 上一条的挂载点同样未落地；若接，按 AGENTS.md §判据分层只作**旁证展示、不计格不评分** | C（待接线） |
| `disciplines/liuyao/scripts/classical_enhancements.py:104` `analyze_nayin` | 四柱纳音 + 日柱纳音五行，返回 `description` 字符串 | B |
| `disciplines/liuyao/scripts/classical_analysis.py:149` | 把上条挂进 `advanced_analysis["nayin"]`（**只挂结构事实，不打分**） | B |
| `disciplines/liuyao/scripts/liuyao_step5.py:270-275, 384, 1462` | 取 `nayin["description"]` → `nayin_desc` → 拼进**叙述文本尾巴** | B |
| `tools/core_selftest.py:68-70` | 断言「甲午纳音＝沙中金」——**表值自检**，非判据 | A |
| `tools/check.py:79` | 唯一真值源门的**扫描模式**（防学科复制 NAYIN） | A |

## 四、结论

1. **纳音在本项目中只承担「排盘取值」与「叙述取象」两种角色**，
   静态判据层消费 **0 处**（A 80／B 6／C 2），与《神峰通考》的批判立场**不冲突**。
   ⚠️ 2026-10-08 订正：原记 B 8 中有两行（命科 `nayin_quxiang` 的 pattern/analyze 接线）
   系**对代码的不实记载**——`grep` 复核两处函数与 verdicts 条目均不存在，已改列 C（待接线），
   数据文件本身确实已入库。计数随之 B 8→6、C 0→2；结论 1 的「静态判据层消费 0 处」不受影响。
2. **动态反事实证明**：把纳音全表替换成伪值后，**十二项读数逐项不变**，
   且注入已自证生效。这是「纳音不影响任何判定」的最强证据形式。
3. **与本书立场的表述关系**（须写明，避免误读）：本项目**并未采纳**《神峰通考》
   「纳音为妄说」的**断语**，只是**不使用**纳音作判据——这是两件事：
   - 「不用纳音判吉凶」＝ 引擎的**取舍**（本审计证明的）；
   - 「纳音是妄说」＝ 古籍的**价值判断**（本项目不引用、不改写、不据此删表）。
   `symbols.NAYIN` 作为**排盘取象资料**保留，与本书立场并行不悖。
4. **不采取的动作**（明确边界）：
   - **不删** `NAYIN` 表——它是紫微五行局、童子煞、纳音取象格三处的必需底层；
   - **不把**纳音接进任何评分/格局/用神路径；
   - **不因**本书批判立场而修改任何纳音取值。

## 五、留底与复跑

- 审计脚本落在仓库级 `tools/audit_nayin_usage.py`（2026-10-08 自命科 `dev_tools/` 移出：
  探针同时 import 两科模块，属跨科审计，不应让学科层互相依赖），只读、可复跑。
- ⚠️ 2026-10-08 复跑时发现本脚本**从未真跑过**：四处 `subprocess.run(..., text=True)`
  未带 `encoding="utf-8"`，在 GBK 控制台下子进程读线程 `UnicodeDecodeError` →
  `r.stdout` 变 `None` → `AttributeError` 崩在 `negative_proof()`。
  已补 `encoding="utf-8", errors="replace"`；现注入自证 `injection_effective: true`、
  十二项读数逐项不变。**留痕意义**：一个"自带负例自证"的脚本如果没人跑过，
  它的自证与"文档里写了测试"一样是空头支票（AGENTS.md §四.8 同一病灶）。
- 脚本自带**负例自证**，若将来有人改了 `nayin_of` 的绑定方式导致注入失效，
  脚本会打印 `injection_effective: false` 并 **EXIT=1**，不会给出假通过。
- 本轮**未改动任何引擎表值**；审计前后 liuyao/ming 读数完全一致（见 §2.2 表）。
