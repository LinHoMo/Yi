# -*- coding: utf-8 -*-
"""杂项神煞：天喜 TIAN_XI + 天医 TIAN_YI_YUE ↔ 《易隐》《神峰通考》逐格对账（八字科，585 批立）。

把 584 批做的日系神煞（红艳/阴差阳错）再补全——**年支/月支衍生、未在 580-584 批次覆盖的两位杂项神煞**
（天喜/天医），与 580-584 批共同覆盖内核 `shensha.py` 的全部神煞起法表：

  · 天喜 `TIAN_XI`：年支/日支取，《易隐》L415「天喜 酉申未午巳辰卯寅丑子亥戌」12 支与内核逐字全同；
    派生口径：天喜＝红鸾之冲（六冲），红鸾＝卯起逆数（《神峰通考》L1242「卯起红鸾逆数通，欲知天喜是相冲」），
    由 `CHONG_PAIRS` 机械推出，两支柱独立佐证（直接值＋派生）。
  · 天医 `TIAN_YI_YUE`：月支前一位（逆一位），内核取通行起例；**在库无匹配的 classical 子平底本**——
    《易隐》L512 同名字表作「卯辰巳午未申酉戌亥子丑寅」（月支＋3，卜筮/星命系统）与内核（月支前一位）异，
    《神峰通考》L22 更斥天医/福德/游魂/归魂为吕才合婚「其谬甚矣」、子平不取；
    内核维持月支前一位（verified=false），属异说并存，测试把「不得按 L512 改内核」钉死，按 L512 异文改即判红。

**边界**：引擎只安星不批吉凶；本测试只证起法表同源/自洽，不证任何断语或预测能力。
负例自证全在内存，真盘零写入。main() 式，由根 `bridge_test.py` 隔离子进程运行。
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

from yishu_core import shensha as K  # noqa: E402
from yishu_core.symbols import CHONG_PAIRS  # noqa: E402

SRC = BAZI / "data" / "sources"
YIIN = SRC / "yiin_dz.dz.txt"        # 天喜主底本（直值）＋ 天医异系统（月支+3）
SHENFENG = SRC / "shenfeng_tongkao_dz.dz.txt"  # 天喜派生锚（红鸾六冲）＋ 天医合婚斥语

BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
CHONG = {}
for _a, _b in CHONG_PAIRS:
    CHONG[_a] = _b
    CHONG[_b] = _a


def idx(b: str) -> int:
    return BRANCHES.index(b)


def prev(b: str) -> str:
    return BRANCHES[(idx(b) - 1) % 12]


def plus3(b: str) -> str:
    return BRANCHES[(idx(b) + 3) % 12]


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (YIIN, SHENFENG)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def parse_tianxi(line: str) -> dict[str, str]:
    """从《易隐》L415「天喜 酉申未午巳辰卯寅丑子亥戌 …」解析 12 支→落点（按子..亥顺序）。"""
    parts = re.split(r"[\t\s]+", line.strip())
    seq = ""
    for p in parts:
        if len(p) == 12 and all(c in BRANCHES for c in p):
            seq = p
            break
    if len(seq) != 12:
        return {}
    return {BRANCHES[i]: seq[i] for i in range(12)}


def hongluan() -> dict[str, str]:
    """红鸾＝卯起逆数（《神峰通考》L1242「卯起红鸾逆数通」）：子→卯，各支逆推一位。"""
    out: dict[str, str] = {}
    cur = "卯"
    for b in BRANCHES:
        out[b] = cur
        cur = prev(cur)
    return out


def derive_tianxi() -> dict[str, str]:
    """天喜＝红鸾之冲（六冲，《神峰通考》L1242「欲知天喜是相冲」）。"""
    hl = hongluan()
    return {b: CHONG[hl[b]] for b in BRANCHES}


def check(C, tianxi=None, tianyi=None) -> list[str]:
    errs: list[str] = []
    tianxi = tianxi if tianxi is not None else K.TIAN_XI
    tianyi = tianyi if tianyi is not None else K.TIAN_YI_YUE

    # ① 天喜直接值：主底本《易隐》L415
    l415 = ly(C, YIIN, 415)
    if "天喜" not in l415:
        errs.append("《易隐》L415 缺「天喜」起法锚")
    got_tx = parse_tianxi(l415)
    if len(got_tx) != 12:
        errs.append(f"天喜解析到 {len(got_tx)} 支（应 12）")
    for b, v in got_tx.items():
        if tianxi.get(b) != v:
            errs.append(f"天喜 {b}支：书 {v} ≠ 内核 {tianxi.get(b)}")
    # ② 天喜派生：红鸾逆数 + 六冲（独立支柱）
    l1242 = ly(C, SHENFENG, 1242)
    if "天喜是相冲" not in l1242:
        errs.append("《神峰通考》L1242 缺「天喜是相冲」派生锚")
    der = derive_tianxi()
    if der != tianxi:
        errs.append(f"天喜派生（红鸾逆数+六冲）：推导 {sorted(der.items())} ≠ 内核 {sorted(tianxi.items())}")

    # ③ 天医：自洽（月支前一位）＋ 不取《易隐》L512 异系统（月支+3）
    for b in BRANCHES:
        if tianyi.get(b) != prev(b):
            errs.append(f"天医 {b}月：内核 {tianyi.get(b)} ≠ 月支前一位 {prev(b)}（自洽破）")
    l512 = ly(C, YIIN, 512)
    if "天医" not in l512:
        errs.append("《易隐》L512 缺「天医」异系统锚")
    for b in BRANCHES:
        if tianyi.get(b) == plus3(b):
            errs.append(f"天医 {b}月：内核竟取《易隐》L512 月支+3 异系统（{plus3(b)}），属异说折衷，应不取")
    # 神峰通考 L22 斥天医/福德合婚系统（子平不取），只作口径佐证，不进结构
    l22 = ly(C, SHENFENG, 22)
    if "其谬甚矣" not in l22:
        errs.append("《神峰通考》L22 缺天医/福德合婚「其谬甚矣」佐证锚")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改《易隐》L415 天喜值序列（首字酉→午）
    bad1 = {k: list(v) for k, v in C.items()}
    bad1[YIIN][415 - 1] = bad1[YIIN][415 - 1].replace("酉申未", "午申未", 1)
    e1 = check(bad1)
    # 负例自证 2：改内核 TIAN_XI 戌→子（派生与直接都会破）
    e2 = check(C, tianxi=dict(K.TIAN_XI, 戌="子"))
    # 负例自证 3：改内核 TIAN_XI 子→午（直接破）
    e3 = check(C, tianxi=dict(K.TIAN_XI, 子="午"))
    # 负例自证 4：改内核 天医 子→子（月支前一位自洽破）
    e4 = check(C, tianyi=dict(K.TIAN_YI_YUE, 子="子"))
    # 负例自证 5：按《易隐》L512 异系统（月支+3）改内核 天医（异说折衷，应判红）
    e5 = check(C, tianyi={b: plus3(b) for b in BRANCHES})
    # 负例自证 6：删《易隐》L415 天喜锚
    bad6 = {k: list(v) for k, v in C.items()}
    bad6[YIIN][415 - 1] = bad6[YIIN][415 - 1].replace("天喜", "天囍", 1)
    e6 = check(bad6)
    # 负例自证 7：删《神峰通考》L1242 派生锚
    bad7 = {k: list(v) for k, v in C.items()}
    bad7[SHENFENG][1242 - 1] = bad7[SHENFENG][1242 - 1].replace("天喜是相冲", "天喜是相合", 1)
    e7 = check(bad7)
    # 负例自证 8：删《神峰通考》L22 佐证锚
    bad8 = {k: list(v) for k, v in C.items()}
    bad8[SHENFENG][22 - 1] = bad8[SHENFENG][22 - 1].replace("其谬甚矣", "其善甚矣", 1)
    e8 = check(bad8)
    if not (e1 and e2 and e3 and e4 and e5 and e6 and e7 and e8):
        print("× 负例自证失效：天喜/天医改底本句或内核一格、按易隐 L512 异系统改天医 竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_zaxiang_test: {len(errs)} 项不合")
        return 1
    print("√ 杂项神煞逐格对账：天喜 12/12 支（《易隐》L415 直值＋《神峰通考》L1242 红鸾逆数六冲派生，两支柱一致）、"
          "天医 12/12 月支前一位自洽且未取《易隐》L512 月支+3 异系统（《神峰通考》L22 斥吕才合婚、子平不取，verified=false 维持）；"
          "天医在库无匹配 classical 子平底本、与 L512 异系统并存登记不取（负例自证 8 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
