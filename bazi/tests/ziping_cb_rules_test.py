# -*- coding: utf-8 -*-
"""《子平真诠评注》八格成败救应 ↔ 引擎 `PATTERN_CB_RULES` 结构对账（578 批立）。

`references/bazi_ziping_zhenquan.md` §四 的人工对账表容易被悄悄改掉而无人察觉。
本测试把其中**可机械判的部分**钉住：

  1. 底本 L136（何谓成）／L140（何谓败）／L146（何谓救应）的三组关键短句
     必须逐字出现在各自那一行（现场读底本，零手抄）；
  2. `bazi/scripts/bazi_factors/_common.py` 的 `PATTERN_CB_RULES` 用 **AST 静态解析**
     取字面量（不 import 引擎，避免副作用与跨科串包），断言：
     · 键集合恰为登记的 10 格；
     · 每格都有非空的 `cheng`/`ji`/`jiu` 三元组；
     · 元组元素全在合法角色集内；
     · 书里八格（官/财/印/食/煞/伤官/阳刃/建禄月劫）都能映射到引擎格。

**不钉规则表的具体值**：书给的是「具体条件句」、引擎给的是「透干角色组」，
量纲不同（570 批可比性矩阵），复制一份值进测试只会制造第二份真值源。
本测试守的是**结构完整性 + 书证逐字**，不声称两边判准相同，也不构成预测能力证据。

负例自证：改底本一句／删一个引擎格／清空一个元组，对账必须判红。夹具只走内存。

main() 式，由根 `bridge_test.py` 以独立子进程运行。
"""
from __future__ import annotations

import ast
import copy
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
SRC = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
RULES_FILE = BAZI / "scripts" / "bazi_factors" / "_common.py"

# 书格 → 引擎格（§四 人工对账表的映射，逐字回指见该文档）
BOOK_TO_ENGINE = {
    "官": ("正官格",), "财": ("正财格", "偏财格"),
    "印": ("正印格", "偏印格"), "食": ("食神格",),
    "煞": ("偏官格",), "伤官": ("伤官格",),
    "阳刃": ("月刃格",), "建禄月劫": ("建禄格",),
}
EXPECTED_KEYS = {g for group in BOOK_TO_ENGINE.values() for g in group}
LEGAL_ROLES = {"财", "印", "食伤", "官杀", "比劫", "正官", "七杀", "食神", "伤官", "比肩", "劫财"}

# 逐字短句：键 = 底本行号，值 = 该行必须含的连续子串
VERSE = {
    136: ("官逢财印，又无刑冲破害，官格成也", "财生官旺", "印轻逢煞",
          "食神生财", "身强七煞逢制", "伤官生财", "阳刃透官煞而露财印", "建禄月劫，透官而逢财印"),
    140: ("官逢伤克刑冲，官格败也", "财轻比重，财透七煞，财格败也",
          "印轻逢财", "食神逢枭", "七煞逢财无制", "阳刃无官煞"),
    146: ("官逢伤而透印以解之", "财逢劫而透食以化之",
          "印逢财而劫财以解之", "煞逢食制，印来护煞", "阳刃用官煞带伤食，而重印以护之"),
}
DROP = re.compile(r"[\s\W_]+")


def norm(s: str) -> str:
    return DROP.sub("", s)


def load_rules() -> dict:
    tree = ast.parse(RULES_FILE.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "PATTERN_CB_RULES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError("未在 _common.py 找到 PATTERN_CB_RULES 赋值")


def check_verses(L: list[str]) -> list[str]:
    errs = []
    for n, quotes in VERSE.items():
        line = norm(L[n - 1]) if n <= len(L) else ""
        for q in quotes:
            if norm(q) not in line:
                errs.append(f"底本 L{n} 缺逐字短句「{q[:20]}」")
    return errs


def check_rules(rules: dict) -> list[str]:
    errs = []
    if set(rules) != EXPECTED_KEYS:
        errs.append(f"引擎格集合不符：多 {sorted(set(rules)-EXPECTED_KEYS)}／少 {sorted(EXPECTED_KEYS-set(rules))}")
    for key, rule in rules.items():
        for field in ("cheng", "ji", "jiu"):
            vals = rule.get(field) if isinstance(rule, dict) else None
            if not isinstance(vals, (tuple, list)) or not vals:
                errs.append(f"{key}.{field} 缺失或为空")
                continue
            bad = [v for v in vals if v not in LEGAL_ROLES]
            if bad:
                errs.append(f"{key}.{field} 含未登记角色 {bad}")
    return errs


def main() -> int:
    L = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(L) < max(VERSE):
        print("× 底本行数不足（0 结果不冒充通过）")
        return 1
    rules = load_rules()

    # 负例自证：改底本一句 / 删一个引擎格 / 清空一个元组
    bad_L = list(L)
    bad_L[135] = bad_L[135].replace("官逢财印", "官逢财印焉", 1)
    bad_rules = copy.deepcopy(rules)
    bad_rules.pop("正官格", None)
    bad_rules2 = copy.deepcopy(rules)
    bad_rules2["伤官格"]["ji"] = ()
    if not (check_verses(bad_L) and check_rules(bad_rules) and check_rules(bad_rules2)):
        print("× 负例自证失效：改书句／删格／清元组竟未判红，本测试无牙")
        return 1

    errs = check_verses(L) + check_rules(rules)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"ziping_cb_rules_test: {len(errs)} 项不合")
        return 1
    n_verse = sum(len(v) for v in VERSE.values())
    print(f"√ 子平真诠对账：L136/L140/L146 共 {n_verse} 条书句逐字命中；"
          f"PATTERN_CB_RULES {len(rules)} 格结构完整、八格映射齐备"
          "（负例自证 3 类均判红；只守结构+书证，不声称两边判准相同）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
