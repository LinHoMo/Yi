# 起卦与导出

在 DSH 里用 `yi_liuyao`。保留工具返回的 `run_id` 和原答复。要文件时给出已有路径，或调用 `yi_report` 并传入 `discipline=liuyao`、原 `run_id` 及 `format=md` 或 `html`。缺少记录时先核对编号，禁止重摇。

在其他环境进入六爻目录，创建本次独立运行目录并将路径赋给 `RUN`。原问题写入 `--question`。有原卦时只选手动方式，用真实爻值、原时刻和原时区。下例是固定测试输入。

```bash
python scripts/chart.py --mode manual --yao "7,8,9,7,6,8" --datetime "2026-12-10 15:00" --question "下周能收到面试录用通知吗" -o "$RUN/chart.json"
python scripts/analyze.py "$RUN/chart.json" -o "$RUN/analyze.json"
python scripts/render.py "$RUN/analyze.json" --print-brief -o "$RUN/report.md"
```

`render` 已调用叙述层。需要单文件网页时，在原分析上运行 `python scripts/render.py "$RUN/analyze.json" --fmt html -o "$RUN/report.html"`。只需正文时可运行 `scripts/narrate.py` 读取同一个分析文件。

| 起卦方式 | 传给 chart 的专用参数 |
|---|---|
| 已有六爻 | `--mode manual --yao "7,8,9,7,6,8"`。从初爻向上，6 老阴、7 少阳、8 少阴、9 老阳 |
| 用户报数 | `--mode number --numbers "3,5,8"`。三个正整数 |
| 按时起卦 | `--mode time`。按公历时刻起卦 |
| 铜钱法 | `--mode coin`。仅在明确需要复现时加 `--seed` |

各模式均可指定公历起卦时刻。若当地实行夏令时，用 `--tz` 按历史时区还原标准时。固定标准时偏移用 `--utc-offset`，单位为分钟，二者选一。未给时区时按上海标准时解释。经度仅记录，不做真太阳时或农历换算。交节、子时口径见 `references/api_spec.md`。

每一步成功后再使用产物。失败时只重试失败步骤一次，仍异常则报告排盘异常。禁止手算替代。补充同一问题的关系信息时保留原始六爻、时刻、时区及历法口径，不能把随机起卦再执行一遍。

取用看 `thinking_chain.step2_use_god_identification` 的类别、爻位、依据与限制。引文照录，保留原书名。词典推断、现代类比和无逐字引文的消歧规则都要说明是推断。取用未明时只追问影响判断的对象或关系，不把默认取世爻写成确定答案。
