# 六爻 · 多久能收到首次人工回复

**研究工具，仅用合成数据验算。** 在同一渠道内，按事前通用方向细分历史样本，能否降低后续首答概率的误差？[多期限程序](../devkit/research/horizon.py)沿用[六爻先导](../liuyao/docs/EVENT-PILOT.md)的 `reply_7d_learned` 问法和结构筛查，单独处理右删失。原[研究协议](../docs/FORECAST-PROTOCOL.md)的完整七天二元训练和正式方向弃权规则不变。

每人只取自然发出的第一条合格私信，封存时尚未获答，一事一卦。起点为 `sealed_at`，在其后 168 小时内只认指定朋友在原会话的首次人工文字答复。自动消息、表情反应、跨渠道联系均排除。所有期限共用同一份七天分析，禁止重起、按结局挑选期限或将吉凶分换算为概率。

## 先封存，再盲核

使用两份 UTF-8 JSON。分组字段为 `subject="liuyao"`、`topic="reply_7d_learned"` 和事前固定的 `version`。观察字段为 `first_reply_at`、`followed_until`、`observed_at`。各层只填表内字段。

| 位置 | 字段 |
|---|---|
| 计划顶层 | 分组字段及 `train_end, registered_at, validation_start, validation_end, analysis_at, horizons_hours, history, predict`，可选 `features` |
| `predict` 每行 | `unit_id, sealed_at, x, analysis` |
| `history` 每行 | 同预测行，另加三个观察字段 |
| 盲核表顶层 | 相同分组字段及 `results` |
| `results` 每行 | `unit_id` 及三个观察字段，与预测名单一一对应 |

- `horizons_hours` 填 1 至 168 的非空整数数组。允许乱序，重复时长的结果须相同。匿名 `unit_id` 在历史与预测中不得重复或交叉。外部核实同意、独立性和首件资格，原文、姓名和联系方式不入表。
- `features` 省略时沿用 `["channel_flag"]`，也可事前指定 `["channel_flag","prior_contacts"]`。`x` 恰含所选字段。渠道取整数 0 或 1，既往联系次数取非负整数，统计范围须事前固定且截止于封存。按所选值精确分层，不因样本少而事后合并。
- `analysis` 用封存时的脱敏结构。`check_analysis` 递归拒绝嵌入的核验或结局字段。具名 `lineage` 的引擎、规则、书源版本须齐全且全组一致，不能与无版本投影混用。历史须全部通过 `liuyao_direction.research_feature`。预测缺失填 `null`，缺失或未通过方向筛查时增强臂弃权。
- 时间均为带时区的 ISO 时间，按实际经过时长比较。要求 `train_end ≤ registered_at < validation_start ≤ 预测封存时刻 < 预测窗末 ≤ validation_end ≤ analysis_at`。窗末为各自封存后 168 小时。独立核定时间 `observed_at` 不早于各自窗末，历史不晚于 `train_end`，盲核不晚于 `analysis_at`。提前收到回复也要等满七天再核定。
- `followed_until` 是从封存起有连续证据的最后时刻，须晚于封存且不晚于窗末。`first_reply_at` 落在 `(sealed_at, followed_until]`，未见则填 `null`。例如只跟踪 24 小时未见首答，24 小时记 0，48 小时未知。

**滚动入组按 `sealed_at` 的 UTC 时刻分批。** 每批只将本批人员写入 `predict`，其余计划内容完全相同。各批在结局揭晓前单独运行 `--input`，由独立保管人留存计划与 `sealed_sha256`。盲核者不看预测。复核时合并预测名单，使用覆盖全员的盲核表。每批原摘要各传一次，顺序不限，跨批只交一个合并摘要会被拒绝。

```powershell
python -B devkit/research/horizon.py --input "$combined" --outcomes "$facts" --sealed-sha256 $sealA --sealed-sha256 $sealB --json
```

摘要绑定计划和分析代码，只能核对内容一致性，无法证明登记时点、凭据真实性或没有泄漏。

## 如何读数

先核对背景字段 `background_features` 与封存批次 `batches`。两臂使用相同历史，增强臂在背景层内再按 `liuyao_proxy` 细分。每层 n 人，在时刻 t 前仍未回复且随访覆盖 t 的有 R(t) 人，其中 d(t) 人恰好首答。Kaplan–Meier 累积估计为 `F(h) = 1 − ∏[1 − d(t)/R(t)]`，乘积取所有 `0 < t ≤ h` 的首答时刻。同刻先计事件，再移除事件与删失。若 n 小于 8 或 R(h) 小于 3，该层该期限弃权，风险集耗尽后不外推。

设截至 h 已见首答 e 人，严格早于 h 删失且未见首答 u 人。历史发生比例的极端界为 `[e/n, (e+u)/n]`。例如合成层有 8 人，第 1 小时 2 人回复、2 人删失，第 2 小时 1 人回复，其余 3 人随访到第 3 小时。第 2 小时估计为 `1 − (6/8) × (3/4) = 7/16`，界为 `[3/8, 5/8]`，第 4 小时弃权。

`horizons` 按输入顺序列出全部历史中该期限未知人数 `history_unknown`、各臂可答人数 `background_n, augmented_n`、共同可答人数 `joint` 和弃权原因计数 `abstentions`。即使未列出第 1 小时，也按该时点确定参照人数 `reference_n`。`same_cohort` 标明共同可答者与第 1 小时是否相同。只有相同且非空才按这些人平均各层的 `probability, lower, upper`，避免换人导致累计曲线倒退。

盲核后的 `audit` 按当期 `joint` 统计核验数 `verified`、首答数 `events` 和未知数 `unknown`。共同可答之外另列总数、首答数、未知数 `excluded_n, excluded_events, excluded_unknown`。

- 已核验的共同可答者按概率与 0/1 结局之差的平方均值计算 Brier 分数。`brier_difference` 取背景减增强，正值有利于增强。
- 共同可答者中，每个未知者的两臂代入同一结局 0、1，分别取配对差的最小与最大值，加上已知差值总和后除以 `joint`，得 `difference_bounds`。两端严格同号时 `sign_robust` 为真，区间含零或恰有一端为零时为假，无共同可答者时为 `null`。
- `enrolled_bounds` 是全体敏感性界。对每个非共同可答者另允许差值从 −1 至 1，将极端值加入上述差值总和，再除以入组人数。共同可答者的差值方向可能无法保持到全体。

从风险集人数的连乘到平方损失及配对差求和，全程按分数计算，判号后再转成 JSON 数字。显示的两臂分数可能经过舍入，请直接读 `brier_difference`。合成自检中，背景组 21 人有 7 人首答，增强子组 9 人有 6 人首答，均在第 1 小时发生且无提前删失。验证组两人中有 0、1、2 人首答时，第 1 和第 168 小时的差值依次为 −1/3、0、+1/3。恰有一人首答时，两臂均为 5/18，同分不能认定方向稳健。

这些界不衡量抽样误差。点估计依赖层内独立删失和跨时段可比性。仍可能遗漏等待时长等因素，单个有利期限不能证明现实增益。

## 合成复现

仓根 PowerShell 中先运行自检，再用独立临时目录演示两次调用。

```powershell
python -B devkit/research/horizon.py --selftest --json
$dir = @'
from devkit.research.horizon import fixture
from pathlib import Path
import json, tempfile
plan, outcomes = fixture()
d = Path(tempfile.mkdtemp())
for name, data in [('plan', plan), ('outcomes', outcomes)]:
    (d / (name + '.json')).write_text(json.dumps(data), encoding='utf-8')
print(d)
'@ | python -B -
$first = python -B devkit/research/horizon.py --input "$dir/plan.json" --json | ConvertFrom-Json
python -B devkit/research/horizon.py --input "$dir/plan.json" --outcomes "$dir/outcomes.json" --sealed-sha256 $first.sealed_sha256 --json
```

这组合成数据在第 1 小时共同可答 3 人，背景估计为 7/16，增强估计为 1/4。自检把盲核结局从全未答改成全部恰在第 1 小时首答，要求 `brier_difference` 由正转负，事前概率与摘要不变。再将上条命令中的摘要改为 `('0' * 64)`，程序应非零退出。

本轮合成反例见本地归档 `workspace/archive/2026-12-31/falsification/horizon/`。仅按渠道时差值为 +0.015625，控制既往联系后归零（`background_probe.py`）。失访可使差值界跨零（`censor_probe.py`）。共同可答者从 8 人缩至 2 人就能让差值反向（`selection_probe.py`）。
