# `scripts/` 的兼容 shim 已删（521 批）：不许"它还在"的说法复活（696 批）

> 真源：`bazi/scripts/evaluate.py`（应不存在）、`bazi/eval/evaluate.py`（实现面）＋非历史文档里的
> shim 叙述。机器断言：`bazi/tests/shim_face_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、事实链

- 359 批：八字评测实现从 `scripts/` **搬进** `bazi/eval/`，原位置留一份兼容 shim（`from eval... import *`）。
- 521 批：那份 shim **删除**（shim 反向 import 评测层，违反 AGENTS §二 的依赖方向：`<科>/scripts → 引擎/core`，不得反向 import `eval/`）。
- 696 批实测：`scripts/evaluate.py` 不在盘 ✓、`eval/evaluate.py` 在 ✓；
  但 **`docs/EVAL-PLAN.md` 仍写着"`scripts/` 同名文件为兼容 shim"** —— 现在时的假事实（照它去找的人会扑空），
  `check.py` 的缺件提示也还在暗示"那里还有一份"。

按 §六.3（文档说的和代码做的事不一致，本身就是已知问题），这不是注释措辞问题，是缺陷。本批改了两处口径：
`docs/EVAL-PLAN.md` 改写为"已于 521 批删除，故 `scripts/` 里不应再有评测实现"；
`check.py` 的缺件提示删掉"只是兼容 shim"的暗示。

## 二、四条判据

1. `scripts/evaluate.py` **必须不存在**（有人加回来＝"反向 import eval"复活，交付路径的层界就破了）；
2. `eval/evaluate.py` 必须存在（实现面在那边；shim 已删，不能指望旧位置）；
3. **入口类文档**（README／SKILL／`docs/EVAL-PLAN.md`／`docs/GOVERNANCE-MAP.json`）
   里凡提到 shim 的行，必须同时写明"已删／删除／不再／已于"之类，或写成判据性的"不应／不得／不许"；
   **CHANGELOG 族**（`CHANGELOG.md`、`CHANGELOG-HISTORY-INDEX.md`）豁免——历史记录不改口径；
   `references/*.md` 也不在此列：那是解释性长文，讲清一件事必然要引用旧说法，判它红等于不许解释历史。
4. 扫描面非零：现为 **2** 份文档（README、`docs/EVAL-PLAN.md`），再少一份即说明文档面或扫描面破了。

## 三、为什么单独为"一句话"立门

本仓反复清掉的是**假事实**：注释还写"未实现"、台账还写"待修"、文档还写"有 shim"。
死链门判得出"路径不存在"，判不出"这句话在描述一个已删的东西"——后者永远是绿的。
第 3 条判据就是这条线：**否定的历史陈述可以留着，肯定的现在陈述必须删掉**。

## 四、判据边界

- 只判"shim"这一族（`scripts/` + shim 同行）；别的"已删文件"若也在文档里被现在时提及，需各自立判据
  （没做统一扫描：文件名的否定判断太多会误伤，宁可一条一条来）。
- 只判 bazi 侧；六爻侧的 shim 情况不同（`liuyao/scripts/` 仍有同名文件），不并判。
- 历史文件豁免是刻意的：CHANGELOG 记的是"当时怎么做"，回头改它等于篡改历史。

## 五、负例自证（`--selftest`，只改内存）

① 塞一份"`scripts/` 同名文件为兼容 shim"的新文档行 → 点名"仍在现在时说 shim 还在"；
② 让 `scripts/evaluate.py`"存在" → 点名"兼容 shim 复活"；③ 扫描面压到 0 → 点名"0 结果 ≠ 通过"。
