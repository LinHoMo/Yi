# 调候与扶抑、从儿喜忌的对照

> 同一份 `conclusion` 并列三套「用神」口径，只有一处仲裁；621 批查出它名实不符，
> 780 批补齐佐神参比。870 批按分析层的实际取法标明扶抑或从儿。
> 机器断言：`bazi/tests/yongshen_arbitration_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，5 组）。
> **附底本**：`data/sources/ziping_zhenquan_pingzhu_dz.dz.txt`（《子平真诠评注》dz）、
> `data/sources/qiong_tong_bao_jian_dz.dz.txt`（《穷通宝鉴》dz）。行号即各自文件行号。

## 一、三套口径（书里的位置）

| 口径 | 字段 | 书里怎么说 |
|---|---|---|
| 格局（月令） | `pattern`／`pattern_cheng_bai`／`ji` 表 | 《子平真诠评注》源L121「八字用神，专求月令，以日干配月令地支，而生克不同，格局分焉」 |
| 同上（本末） | — | 《子平真诠评注》源L347「八字用神专凭月令，月无用神，徐寻格局」；同句「月令，本也；外格，末也」 |
| 扶抑 | `useful_gods`／`taboo_gods` | 书里**不在「用神」位**——620 批：骨架句有据、限缩与否定未实现 |
| 调候 | `tiaohou`（主神／佐神） | 见 §一之末（调候书源） |

调候口径的书源：《穷通宝鉴》源L11「所以贵在折衷，归於中道」——只给折衷，**不给排序**。

书的用神主线只有一条：**专求月令**（见 §一前两行）。扶抑与调候都是辅助口径，谁先谁后书里没有给。

## 二、仲裁层的名与实（780 后）

真源 `kernel/yishu_core/common/conflict_resolution.py`：

```python
def resolve_tiaohou_vs_fuyi(strength_result, day_stem, tiaohou_result=None):
    useful = strength_result.get("useful_gods")
    taboo = strength_result.get("taboo_gods")
    follows_child = strength_result.get("from_kind") == "从儿" and strength_result.get("from_type") == "真从"
    method = "从儿" if follows_child else "扶抑"
    fuyi_desc = f"{method}口径：强弱=…，喜用=…，忌=…"
```

- 函数名：`resolve_tiaohou_vs_fuyi`；旧名 `resolve_tiaohou_vs_pattern` 只留 import 别名，不再作语义声明。
- 输出字段：`tiaohou_fuyi_conflict`／`fuyi_perspective`／`scope="tiaohou_vs_fuyi"`。
- **格局层仍不进场**：`PATTERN_CB_RULES`、`pattern_cheng_bai`、`ji` 均不读。格局与扶抑的直接冲突
  （如建禄格 `ji=("印",)` 而扶抑 `useful_gods` 含印）**不在本层裁决**，作为已知边界登记；
  若要升三方仲裁，须另批并先定「专求月令」与扶抑的先后。

己巳／己巳／乙酉／丙戌的分析结果为真从儿。调候主癸为印，从儿取食伤、财，忌印、官杀。对照结果标为「调候与从儿分歧」，`fuyi_perspective` 以「从儿口径」开头。该字段及 `scope` 供旧记录读取。真从儿取用条件的适用范围见 P1.133。

## 三、扶抑盘的佐神参比

| 分支 | 主神 | 佐神 | 标签 |
|---|---|---|---|
| 主神落扶抑喜 | 一致 | 佐神也落喜 | `一致` |
| 主神落扶抑喜 | 一致 | 佐神落忌 | `主神一致·佐神分歧` |
| 主神落扶抑忌 | 分歧 | 佐神也落忌 | `主神与佐神皆分歧` |
| 主神落扶抑忌 | 分歧 | 佐神落喜 | `主神分歧·佐神一致` |
| 主神落扶抑忌 | 分歧 | 佐神未匹配 | `主神分歧·佐神未匹配` |
| 主神落扶抑忌 | 分歧 | 无佐神 | `调候与扶抑分歧` |

## 四、实证：同一个「印」，三处三种说法

盘：**壬午／戊寅／甲申／庚午**（甲日寅月＝建禄格；偏弱 −2.3）

| 层 | 对「印」的说法 | 出处 |
|---|---|---|
| 格局 | **忌**——`ji=("印",)`，basis 写「忌神透:印」 | `PATTERN_CB_RULES["建禄格"]` |
| 扶抑 | **喜**——`useful_gods=["印","比劫"]` | `strength.py` |
| 调候 | **佐神**——主丙（食伤）、佐癸（印） | `tiaohou` |
| 仲裁 | 主神丙（食伤）落扶抑忌、佐神癸（印）落扶抑喜 →「**主神分歧·佐神一致**」 | `tiaohou_fuyi_conflict` |

780 后，仲裁不再把这场三方关系压成「调候 vs 格局」一件；它明确只裁调候与扶抑，
并把佐神那一路写进 detail。格局忌印／扶抑喜印的直接冲突仍留在格局层与扶抑层，
不冒充已被仲裁处理。

## 五、族谱位置

| 批 | 层 | 形态 |
|---|---|---|
| 619 | 忌神表 | 书同一句两角色，单值集合表达不了 |
| 620 | 扶抑用神 | 书有骨架、限缩未实现 ＋ 与从格层方向相反（779 已对齐从旺／从强） |
| **621** | **仲裁层** | **口径三套只有一套半进场；名实不符；佐神在分歧分支缺席** |
| **780** | **仲裁层** | **改名实为「调候 vs 扶抑」；佐神两分支对称；格局 ji 仍不进场** |

## 六、780 改判：做了什么、没做什么

**做了**：

1. 函数／标签／字段改称扶抑，消除「名为调候 vs 格局、实比调候 vs 扶抑」的名实不符。
2. 「主神落忌」分支补佐神参比，与「主神一致」分支对称；新增三种差异标签。
3. `conclusion` 键由 `tiaohou_pattern_conflict` 改为 `tiaohou_fuyi_conflict`；
   `pattern_perspective` 改为 `fuyi_perspective`；新增 `scope`。
4. 契约 JSON、测试、CAPABILITY、金标同批同步。

**没做**：

1. 不升三方仲裁（格局 `ji` 不进本层）；格局与扶抑谁优先，书只给「专求月令」，未给与扶抑的排序。
2. 不把扶抑从 `conclusion.useful_gods` 降格为「取运参考」——那是另一项（BC006 ③）。
3. 不改任何分数；改的是文案与字段名。

## 七、机器断言

`bazi/tests/yongshen_arbitration_test.py` 五组：

1. 三处书证逐字在位（专求月令、专凭月令、贵在折衷）；
2. 名实：函数名为 `resolve_tiaohou_vs_fuyi`、结果含 `scope=tiaohou_vs_fuyi`／`fuyi_perspective`、
   源码无 `PATTERN_CB_RULES`／`pattern_cheng_bai`／`"ji"`；产物与 kernel 真源同源；
3. 佐神两分支对称：一致分支有 `assist_role`，落忌分支有 `assist_role` 且三种标签齐全；
4. 实证盘：建禄格 `ji` 含印、`useful_gods` 含印、basis 含「忌神透:印」、仲裁
   `conflict=True`／`label=主神分歧·佐神一致`／detail 二次提到佐神；旧字段 `pattern_perspective` 不存；
   另核从儿盘的取用名称、分歧标签、详情和兼容键。
5. 六种变异分别改书句、塞入格局表、换偏财格、合并佐神标签、固定取法和固定前缀。

## 八、读数与金标

- 第八百七十批的默认古籍案例对齐均分按一位小数计。调参集 61 例 100.0，内部保留集 298 例 100.0。
- 文案与字段名变更会动 40 例金标指纹，780 批已 `golden.py capture` 并在 `digest.json` 记
  from／to／reason；`CAPABILITY.md` T1 与账台同步。
