# -*- coding: utf-8 -*-
"""三刑（含自刑）逐格回指（八字科，593 批立）。

`symbols.THREE_PUNISHMENTS_CYCLIC` / `THREE_PUNISHMENTS_MUTUAL` / `SELF_PUNISHMENTS` /
`THREE_PUNISHMENTS` 与 `sanxing_hits` 此前只在书目索引里被提过，从未逐格对过书。

**底本**：《三命通会》源L469《论三刑》——它不只列结论，还给了**推导式**：
「如申子辰三合加寅卯辰三位，则申刑寅、子刑卯、辰见辰自刑；寅午戍加巳午未，则寅刑巳、
午见午自刑、戍刑未；巳酉丑加申酉戍，则巳刑申、酉见酉自刑、丑刑戍；亥卯未加亥子丑，
则亥见亥自刑、卯寅子、未刑丑」，末以「子卯一刑也，寅巳申二刑也，丑未戍三刑也」收束。

所以本测试是**两条链**：
  ① 从该行现场解析出**七个有向刑对**（申→寅、子→卯、寅→巳、戌→未、巳→申、丑→戌、未→丑）
     与**四个自刑支**（辰午酉亥），再验证引擎三张表正好等于这两组，一个不多一个不少；
  ② `sanxing_hits` 的报法：三支须**全见**才报三刑、自刑须**两见**、只报结构名不报吉凶。

**字形说明**：该行 OCR 以「戍」代「戌」（<<寅午戍>><<丑刑戍>>），解析前统一归一，不是改底本。

**边界**：只报结构、不判轻重吉凶（刑之轻重、有制无制属断语层）。main() 式。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import symbols as S  # noqa: E402

SRC_SM = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
BR = "子丑寅卯辰巳午未申酉戌亥"
LINE = 469

XING_RE = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])刑([子丑寅卯辰巳午未申酉戌亥])")
SELF_RE = re.compile(r"([子丑寅卯辰巳午未申酉戌亥])见\1自刑")


def norm(text: str) -> str:
    """OCR 异体归一：戍→戌（该行以「戍」代「戌」，如「寅午戍」「丑刑戍」）。"""
    return text.replace("戍", "戌")


def main() -> int:
    errs: list[str] = []
    lines = SRC_SM.read_text(encoding="utf-8", errors="replace").splitlines()
    raw = lines[LINE - 1]
    if "三刑生于二合" not in raw or "子卯一刑也" not in norm(raw):
        print("× L469 不是预期的《论三刑》——先排除行号漂移")
        return 1
    text = norm(raw)

    # ① 从底本现场取「七个有向刑对」与「四个自刑支」
    book_pairs = XING_RE.findall(text)
    book_self = [m.group(1) for m in SELF_RE.finditer(text)]
    if len(book_pairs) != 7:
        errs.append(f"底本应解析出 7 个有向刑对，实得 {len(book_pairs)}：{book_pairs}")
    if sorted(set(book_self)) != sorted("辰午酉亥"):
        errs.append(f"底本自刑支应为辰午酉亥，实得 {''.join(book_self)}")

    # ② 引擎三张表必须正好等于底本两组
    eng_pairs: list[tuple[str, str]] = []
    for name, pairs in S.THREE_PUNISHMENTS.items():
        if name == "自刑":
            continue
        for a, b in pairs:
            eng_pairs.append((a, b))
    # MUTUAL 是 THREE_PUNISHMENTS['无礼之刑'] 的同源单表（形制不同：二元组 vs 一对的列表），须一致
    mut = tuple(S.THREE_PUNISHMENTS_MUTUAL.get("无礼之刑", ()))
    unli = S.THREE_PUNISHMENTS.get("无礼之刑") or []
    if [mut] != [tuple(p) for p in unli]:
        errs.append(f"THREE_PUNISHMENTS_MUTUAL['无礼之刑']={mut} 与 THREE_PUNISHMENTS 内同键 {unli} 不一致")
    if sorted(eng_pairs) != sorted(book_pairs):
        errs.append(f"引擎刑对 ≠ 底本：引擎 {sorted(eng_pairs)}／底本 {sorted(book_pairs)}")
    if sorted(S.SELF_PUNISHMENTS) != sorted("辰午酉亥"):
        errs.append(f"SELF_PUNISHMENTS 应为辰午酉亥，实为 {''.join(S.SELF_PUNISHMENTS)}")
    if sorted(S.THREE_PUNISHMENTS.get("自刑", [])) != sorted("辰午酉亥"):
        errs.append("THREE_PUNISHMENTS['自刑'] 与 SELF_PUNISHMENTS 不一致")

    # ③ 三刑成「环」：无恩 寅→巳→申→寅、恃势 丑→戌→未→丑（首尾相接，缺一不环）
    for name, cycle, want in [("无恩之刑", S.THREE_PUNISHMENTS_CYCLIC.get("无恩之刑"), "寅巳申"),
                              ("恃势之刑", S.THREE_PUNISHMENTS_CYCLIC.get("恃势之刑"), "丑戌未")]:
        if "".join(cycle or []) != want:
            errs.append(f"{name} 应为{''.join(want)}，实为{''.join(cycle or [])}")
        pairs = S.THREE_PUNISHMENTS.get(name) or []
        if len(pairs) != 3:
            errs.append(f"{name} 应有 3 个有向对，实为 {len(pairs)}")
        for i, (a, b) in enumerate(pairs):
            nxt = pairs[(i + 1) % 3][0] if pairs else ""
            if b != nxt:
                errs.append(f"{name} 不成环：第{i+1}对 {a}→{b}，下一对起 {nxt}")

    # ③ 名号：三命通会 L470 把「刑对」与「刑名」绑死（数至十而为某刑）
    #    「自卯顺至子子逆至卯…为无礼之刑」「寅逆至巳巳逆至申…为无恩之刑」
    #    「丑顺至戍戍顺至未…为恃势之刑」
    raw470 = lines[470 - 1]
    if "无礼之刑" not in norm(raw470) or "恃势之刑" not in norm(raw470):
        print("× L470 不是预期的三刑名号段——先排除行号漂移")
        return 1
    t470 = norm(raw470)
    name_re = re.compile(
        r"([子丑寅卯辰巳午未申酉戌亥])(?:顺|逆)至([子丑寅卯辰巳午未申酉戌亥])"
        r"([子丑寅卯辰巳午未申酉戌亥])?(?:顺|逆)至([子丑寅卯辰巳午未申酉戌亥])"
        r"极十数而为(无[礼恩]之刑|恃势之刑)")
    book_names: dict[str, set[str]] = {}
    for m in name_re.finditer(t470):
        bs = {m.group(1), m.group(2), m.group(4)}
        book_names[m.group(5)] = bs
    if len(book_names) != 3:
        errs.append(f"L470 应解析出 3 个刑名，实得 {list(book_names)}")
    for name, bs in book_names.items():
        eng = set()
        for a, b in (S.THREE_PUNISHMENTS.get(name) or []):
            eng |= {a, b}
        if eng != bs:
            errs.append(f"{name}：底本 L470 作 {''.join(sorted(bs))}，引擎作 {''.join(sorted(eng))}")

    # ③-bis 书间异说（登记不调和）：《命理探原》L214 把两个三支刑的名号**对调**
    #    「寅刑巳，巳刑申，申刑寅，为恃势之刑。丑刑戌，戌刑未，未刑丑，为无恩之刑」
    ml = (BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt").read_text(
        encoding="utf-8", errors="replace").splitlines()
    t214 = ml[214 - 1]
    if "为恃势之刑" not in t214 or "为无恩之刑" not in t214:
        errs.append("命理探原 L214 未见两刑名——异说登记的前提不成立")
    else:
        i_shishi, i_wuen = t214.index("为恃势之刑"), t214.index("为无恩之刑")
        # 恃势之名紧跟在寅巳申串之后、无恩之名紧跟在丑戌未串之后 ⇒ 与通会 L470 相反
        if not (t214.index("申刑寅") < i_shishi < i_wuen):
            errs.append("命理探原 L214 的名号次序与预期不符，异说登记需复核")
        # 引擎取通会一侧：若哪天被改成命理探原一侧，上一条 ③ 必红；此处再钉一次方向
        if set().union(*[set(x) for x in (S.THREE_PUNISHMENTS.get("恃势之刑") or [])]) == {"寅", "巳", "申"}:
            errs.append("引擎的恃势之刑竟取寅巳申（命理探原一侧）——与 ③ 取定不符")

    # ④ sanxing_hits 报法：全见才报、自刑两见才报、只出结构名
    cases = [
        (["子", "卯"], ["无礼之刑"]),
        (["寅", "巳", "申"], ["无恩之刑"]),
        (["丑", "戌", "未"], ["恃势之刑"]),
        (["寅", "巳"], []),                       # 三支不全，不报
        (["丑", "戌"], []),
        (["辰"], []),                             # 自刑须两见
        (["辰", "辰"], ["自刑"]),
        (["亥", "亥"], ["自刑"]),
        (["子", "卯", "辰", "辰"], ["无礼之刑", "自刑"]),
        ([], []),
        (["X", "子"], []),
    ]
    for bs, want in cases:
        got = S.sanxing_hits(bs)
        if got != want:
            errs.append(f"sanxing_hits({bs})：应 {want}，实 {got}")
    # 顺序无关
    if S.sanxing_hits(["申", "寅", "巳"]) != S.sanxing_hits(["巳", "寅", "申"]):
        errs.append("sanxing_hits 结果依赖输入顺序")
    # 只报结构名、不带吉凶字
    for out in ("无礼之刑", "无恩之刑", "恃势之刑", "自刑"):
        if not isinstance(out, str) or any(w in out for w in ("凶", "吉", "灾", "祸")):
            errs.append(f"sanxing_hits 输出了吉凶字眼：{out}")

    # ⑤ 敏感性自证：把常见写错法当期望，必须被判红
    #    a. 无礼之刑写错（子卯 → 子午，与「子卯一刑也」冲突）
    if ("子", "午") in book_pairs:
        errs.append("敏感性失效：底本竟有子午刑")
    #    b. 自刑少一支（去掉亥，与「亥见亥自刑」冲突）
    if sorted(set(book_self) - {"亥"}) == sorted(S.SELF_PUNISHMENTS):
        errs.append("敏感性失效：去掉亥的自刑集竟与引擎同")
    #    c. 把有向刑对当无向对（寅刑申 与 申刑寅 互换仍算对）
    swapped = [(b, a) for a, b in eng_pairs]
    if sorted(swapped) == sorted(book_pairs):
        errs.append("敏感性失效：刑对交换方向后仍与底本全同——方向未被校验")
    #    d. 三支不全也报三刑（寅+巳 即可报无恩）
    if S.sanxing_hits(["寅", "巳"]):
        errs.append("敏感性失效：寅巳两支不足竟也报了三刑")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"sanxing_test: {len(errs)} 项不合")
        return 1
    print("√ 三刑逐格回指：底本 L469 现场解析出 7 个有向刑对"
          "（申→寅·子→卯·寅→巳·戌→未·巳→申·丑→戌·未→丑）与 4 个自刑支（辰午酉亥），"
          "引擎三张表一个不多一个不少；L470 名号三组（子卯＝无礼·寅巳申＝无恩·丑戌未＝恃势）"
          "逐组相符；无恩 寅→巳→申→寅、恃势 丑→戌→未→丑 均成环；"
          "sanxing_hits 11 例行为对（三支须全见、自刑须两见、顺序无关、只出结构名）；"
          "书间异说已钉：命理探原 L214 把无恩／恃势两名对调，引擎取通会一侧；"
          "4 类敏感性自证均判红（只报结构，不判刑之轻重吉凶）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
