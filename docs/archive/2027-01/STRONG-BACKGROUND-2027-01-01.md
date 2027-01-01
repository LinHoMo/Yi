# 全背景对照：改用全部登记背景后还剩多少

2027-01-01 · 第八百八十九批、第一千零三十一批

## 问题与边界

事件计划允许只选背景字段的子集。协议要求检查“改善是否只是原始变量的代理”，但此前没有工具回答另一个相邻问题：如果把背景换成该科全部登记字段后结构增量消失，那么表面增益只能归到漏选的背景字段上。`nonlinear.py` 审的是模型形式（线性漏掉非线性），不是背景字段选得够不够，两者不能互相代替。

本轮只补这一项：四臂比较、两向合成反例和预注册边界。不改引擎、案例、评分或现实结论。

## 实作

新增 [strong_background.py](../../../devkit/research/strong_background.py)。四臂为计划背景、计划背景加结构、全部登记背景、全部登记背景加结构，共用同一批历史、同一标准化与正则化、同一阈值：

| 臂 | 背景字段 | 结构列 |
|---|---|---|
| `plan` | 计划预注册的子集 | 无 |
| `plan_augmented` | 同上 | 有 |
| `full` | 本科全部登记字段 | 无 |
| `full_augmented` | 同上 | 有 |

只在两科事件学习专题使用：六爻 `reply_7d_learned` 加 `liuyao_proxy` 单列，八字 `course_90d` 加 `bazi_support`、`bazi_drain`。直接七日判向与 [birth_control.py](../../../devkit/research/birth_control.py) 的原始出生信息对照不接入。全背景口径要求每行带齐全部登记字段，缺一列即拒收；四臂的单位集合必须完全重合。

`gains` 报四臂错判人数、`plan_gain`、`full_gain`、`background_omission = plan_gain - full_gain`，以及 `absorbed`（计划有增量、全背景没有）与 `survives`（全背景仍有增量）。计划本就选齐全部登记字段时 `plan_equals_full` 为真，两臂必须完全重合、遗漏为零。

## 合成反例

每科 192 条历史与 192 条预测，四格大小不等（48／48／24／72），只用登记字段搭人造背景：

| 世界 | plan | plan+U | full | full+U | 计划增量 | 全背景增量 | 遗漏 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 结构列是计划字段与另一登记字段的函数 | 24 | 0 | 0 | 0 | 24 | 0 | 24 |
| 另有背景看不到的位，结构列含该位 | 18 | 0 | 6 | 0 | 18 | 6 | 12 |
| 计划本就选齐全部登记字段 | 6 | 0 | 6 | 0 | 6 | 6 | 0 |

第一行验“改用全背景后增量消失”，第二行验该检查不是恒判无效。自检另断言行序与字典序不得改变读数，并跑 48 条负例（专题、字段、时间、单位唯一性、缺列、附加表覆盖、结构列类型、结局表形状）。

## 登记面

- `devkit/research_status.py`：`strong_background` 进 `COMMON` 与材料归属（两科共用），`--replay` 两科均跑，两科 `next_step` 补上全背景对照。
- `scripts/ci_full.py`：`G 三级评测` 组新增 `strong_background` 步。
- `docs/FORECAST-PROTOCOL.md` 新增「改用全部登记背景后还剩多少」，`docs/INTERDISCIPLINARY.md` 新增「换个更强的背景还剩多少」，`docs/CONFIRMATION-SAMPLING.md` 的负对照条目与根 `README.md` 进度表同步；两科 `EVENT-PILOT.md` 各增一节。

## 局限与决定

1. 只报错判人数，不作区间、显著性、因果或现实增益声称。
2. 全背景臂只能用手前登记的字段，不临时加列；新字段须另立研究并重跑先导。
3. 四臂共用同一批历史；结构弃权、字段缺失与训练集选择偏差均未在此模块内处理。
4. 两向都是合成方法检验，未接收真实资料；两科仍未证实超过同题背景基线。

## 验收

```text
python -B devkit/research/strong_background.py --selftest --json
python -B devkit/research_status.py --selftest
```
