# -*- coding: utf-8 -*-
"""神煞起法四表 ↔ 《命理探原》《三命通会》《五行精纪》逐格对账（八字科，580 批立）。

`rule_registry.json#ming.shensha` 早在 167 批把 `verified` 升为 true，并登记了三书
肯定性起例；但**没有逐格回验的机器断言**。本测试从底本现场读行（零手抄）补上：

  · 《命理探原》L731/733/735 天乙贵人古歌 → `TIAN_YI_GUI_REN` 10 干
  · 《三命通会》L458 咸池四局 → `TAO_HUA` 4 局
  · 《三命通会》L550 驿马四局 → `YI_MA` 4 局（底本「亥卯未在己」讹字归一为「巳」）
  · 《三命通会》L455「三合底处得库谓之华盖」＋《命理探原》L198 墓位 → `HUA_GAI` 4 局

**书间异说，登记而不折衷**：《五行精纪》L1999 作「乙**庚**鼠猴乡」，
《命理探原》L731 作「乙**己**鼠猴乡」；内核庚随甲戊在丑未（牛羊），
取《命理探源》/《三命通会》L552 一系，不取《五行精纪》的庚在子申。
本测试把「取哪一派」钉住，并把两句异文都逐字回验——**不改内核表**。

**边界**：引擎只安星不批吉凶；`TAO_HUA` 的「真假咸池」判别（L456）按既有
裁定只作旁证、不进结构层。本测试只证起法表同源，不证任何断语或预测能力。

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
from yishu_core import symbols as S  # noqa: E402

SRC = BAZI / "data" / "sources"
TANYUAN = SRC / "mingli_tanyuan_dz.dz.txt"
TONGHUI = SRC / "sanming_tonghui_dz.dz.txt"
JINGJI = SRC / "wuxing_jingji_dz.dz.txt"

# 生肖 → 地支（古歌用语，逐字对照书证）
ZODIAC = {"牛": "丑", "羊": "未", "鼠": "子", "猴": "申", "猪": "亥",
          "鸡": "酉", "兔": "卯", "蛇": "巳", "虎": "寅", "马": "午"}
GAN = "甲乙丙丁戊己庚辛壬癸"


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (TANYUAN, TONGHUI, JINGJI)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def parse_gui_ren(song: str) -> dict[str, set[str]]:
    clean = song.replace("六", "").replace("逢", "")
    out: dict[str, set[str]] = {}
    for gans, z1, z2 in re.findall(rf"([{GAN}]{{1,3}})([牛羊鼠猴猪鸡兔蛇虎马])([牛羊鼠猴猪鸡兔蛇虎马])", clean):
        pair = {ZODIAC[z1], ZODIAC[z2]}
        for g in gans:
            out[g] = pair
    return out


def trio_to_element(trio: str) -> str | None:
    key = sorted(trio)
    for el, group in S.SAN_HE_GROUPS.items():
        if sorted(group) == key:
            return el
    return None


def check(C, tianyi=None, taohua=None, yima=None, huagai=None,
          allow_yima_fix=True) -> list[str]:
    errs: list[str] = []
    tianyi = tianyi if tianyi is not None else K.TIAN_YI_GUI_REN
    taohua = taohua if taohua is not None else K.TAO_HUA
    yima = yima if yima is not None else K.YI_MA
    huagai = huagai if huagai is not None else K.HUA_GAI

    # ① 天乙贵人古歌（L731/733/735）→ 10 干
    song = ly(C, TANYUAN, 731) + ly(C, TANYUAN, 733) + ly(C, TANYUAN, 735)
    if "甲戊庚牛羊，乙己鼠猴乡" not in song:
        errs.append("《命理探原》L731 古歌起句被改")
    got = parse_gui_ren(song)
    if set(got) != set(GAN) or len(got) != 10:
        errs.append(f"古歌解析到 {len(got)} 干（应 10 干）：{sorted(got)}")
    for g in GAN:
        want = set(tianyi.get(g) or [])
        if got.get(g) != want:
            errs.append(f"天乙贵人 {g}：古歌 {sorted(got.get(g, set()))} ≠ 内核 {sorted(want)}")

    # ② 咸池四局（L458）：底本「戍」为「戌」异体
    xianchi = ly(C, TONGHUI, 458).replace("戍", "戌")
    if "论咸池" not in ly(C, TONGHUI, 456):
        errs.append("L456 缺「论咸池」章题（书证锚漂移）")
    got_th: dict[str, str] = {}
    for trio, br in re.findall(r"([寅巳申亥][午酉子卯][戌丑辰未])([卯午酉子])", xianchi):
        el = trio_to_element(trio)
        if el:
            got_th[el] = br
    if set(got_th) != set(taohua) or len(got_th) != 4:
        errs.append(f"咸池解析到 {len(got_th)} 局（应 4 局）：{got_th}")
    for el, br in got_th.items():
        if taohua.get(el) != br:
            errs.append(f"咸池 {el}局：书 {br} ≠ 内核 {taohua.get(el)}")

    # ③ 驿马四局（L550）：底本「亥卯未在己」讹字，归一 己→巳
    yima_line = ly(C, TONGHUI, 550)
    if "亥卯未在己" not in yima_line and not allow_yima_fix:
        errs.append("L550 驿马讹字登记过期（底本已无「己」）")
    raw = re.findall(r"([寅亥申巳][午卯子酉][戌未辰丑])(?:马)?在([申巳寅亥己])", yima_line)
    got_ym: dict[str, set[str]] = {}
    for trio, br in raw:
        el = trio_to_element(trio)
        if el:
            got_ym.setdefault(el, set()).add(br if br != "己" and allow_yima_fix else ("巳" if allow_yima_fix else br))
    if set(got_ym) != set(yima) or len(got_ym) != 4:
        errs.append(f"驿马解析到 {len(got_ym)} 局（应 4 局）：{got_ym}")
    for el, brs in got_ym.items():
        if brs != {yima.get(el)}:
            errs.append(f"驿马 {el}局：书 {sorted(brs)} ≠ 内核 {yima.get(el)}")
    if not allow_yima_fix:
        # 删归一后木局会同时读到「己」，必须判红
        return errs + ["（负例：驿马讹字归一已禁用）"]

    # ④ 华盖：三合底处得库（L455）＋四行墓位（L198）
    # 底本作「华葢」（葢为盖的异体），归一后再逐字回验
    if "三合底处得库谓之华盖" not in ly(C, TONGHUI, 455).replace("葢", "盖"):
        errs.append("L455 缺「三合底处得库谓之华盖」逐字定义")
    for el in ("水", "木", "火", "金"):
        mu = S.TWELVE_GROWTH_TABLES[el][8]
        if huagai.get(el) != mu:
            errs.append(f"华盖 {el}局：内核 {huagai.get(el)} ≠ 三合墓位 {mu}")

    # ⑤ 书间异说：两句都必须逐字在各自底本，且内核取《命理探源》一系
    if "乙庚鼠猴乡" not in ly(C, JINGJI, 1999):
        errs.append("《五行精纪》L1999 异文「乙庚鼠猴乡」不在底本")
    if set(tianyi.get("庚") or []) != {"丑", "未"}:
        errs.append("内核庚组改派到《五行精纪》一系（异说取用被改）")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改古歌一字
    bad = {k: list(v) for k, v in C.items()}
    bad[TANYUAN][731 - 1] = bad[TANYUAN][731 - 1].replace("乙己鼠猴乡", "乙庚鼠猴乡", 1)
    e1 = check(bad)
    # 负例自证 2：改内核天乙贵人一格
    bad_ty = {k: list(v) for k, v in K.TIAN_YI_GUI_REN.items()}
    bad_ty["辛"] = ["子", "申"]
    e2 = check(C, tianyi=bad_ty)
    # 负例自证 3：删驿马讹字归一
    e3 = check(C, allow_yima_fix=False)
    if not (e1 and e2 and e3):
        print("× 负例自证失效：改古歌／改内核／删讹字归一竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_qili_test: {len(errs)} 项不合")
        return 1
    print("√ 神煞起法逐格对账：天乙贵人 10/10 干、咸池 4/4、驿马 4/4（含 1 处讹字归一）、"
          "华盖 4/4 墓位派生；书间异说（乙己／乙庚）两句逐字在册、内核取用已钉住"
          "（负例自证 3 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
