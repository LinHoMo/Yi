# -*- coding: utf-8 -*-
"""「因成得败／因败得成」章：书给两个方向、引擎与 expected 都只有二元（629 批立）。

一、书（《子平真诠评注》第十三章「论用神因成得败因败得成」，源L183–L189）
  · 源L183「八字之中，变化不一，遂分成败；而成败之中，又变化不测，遂有因成得败，因败得成之奇。」
  · 源L185「是故化伤为财，格之成也，然辛生亥月，透丁为用，卯未会财，乃以党煞，因成得败矣。
            印用七煞，格之成也，然癸生申月，秋金重重，略带财以损太过，逢煞则煞印忌财，因成得败也。」
  · 源L187「官印逢伤，格之败也，然辛生戊月，年丙时壬，壬不能越戊克丙，而反能泄身为秀，是因败得成矣。
            煞刃逢食，格之败也，然庚生酉月，年丙月丁，时上逢壬，则食神合官留煞，而官煞不杂，煞刃局清，是因败得成矣。」
  · 源L189「其间奇奇怪怪，变幼无穷，惟以理权衡之，随在观理，因时运化…观命者毋眩而无主、执而不化也。」

二、书这一层说的是「过程」而非「状态」
  格先成，后因一字（党煞／财损太过／露印化煞）转败 ⇒ 因成得败；
  格先败，后因一字（壬泄秀／食神合官留煞）转成 ⇒ 因败得成。
  这层信息不是「成/败」二值能承载的：同样是「破格」，「本来就是破格」与「成格被一字败掉」在书里是两回事。

三、引擎现状
  · `bazi/scripts/**/*.py` 内「因成得败」「因败得成」**零命中**（只在 `data/cache/eval_all.json` 与案例文件里出现）。
  · `pattern_cheng_bai` 只有 {成格, 破格} 二值（`congrge.py` 的 `_cb(...)`）。
  · 无 `cheng_de_bai` / `bai_de_cheng` 一类的转折字段。

四、数据侧：这一章只有 1 例，且 expected 把「因成得败」压成「破格」
  · ZP031（丙子／戊戌／壬子／庚子）的书句原文「煞刃格成也…则偏印为破格，**因成得败矣**」；
  · 它的 `expected` 只记 `pattern_cheng_bai: "破格"` —— 书句里「格成也」这半句在数据结构里**丢失**，
    「本来就是破格」与「成格被偏印败掉」在仓库里无法区分。
  · 「因败得成」方向：0 例覆盖。
本批只登记、不改判据（要落地先定「先成后败」怎么记：新字段？还是成/败各带 `defect_reason`？）。

对应文档：`bazi/references/bazi_yincheng_debai.md`（629 批）。
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
CASES = BAZI / "data" / "cases" / "bazi_classical_cases.json"
SCRIPTS = BAZI / "scripts"

BOOK = {
    183: "八字之中，变化不一，遂分成败；而成败之中，又变化不测，遂有因成得败，因败得成之奇",
    185: "乃以党煞，因成得败矣",
    187: "则食神合官留煞，而官煞不杂，煞刃局清，是因败得成矣",
    189: "观命者毋眩而无主、执而不化也",
}

WORDS = ("因成得败", "因败得成", "cheng_de_bai", "bai_de_cheng")

_OK = ("√ 因成得败／因败得成核对：书四句逐字在位（两方向四实例：「化伤为财…乃以党煞」／"
       "「官印逢伤…反而泄秀」）；`scripts/**.py` 四词零命中、成败仍二元；"
       "该章在案例库仅 1 例（ZP031），其 expected 只记「破格」，书句「格成也」那半句在数据里丢失；「因败得成」方向 0 例")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _line(path: Path, n: int) -> str:
    return _text(path).splitlines()[n - 1]


def _cases() -> list[dict]:
    d = json.loads(_text(CASES))
    return d if isinstance(d, list) else (d.get("cases") or [])


def _report(errs: list[str]) -> int:
    if errs:
        print("× 因成得败／因败得成核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书证
def check_book(errs: list[str]) -> None:
    for n, frag in BOOK.items():
        if frag not in _line(ZP, n):
            errs.append(f"源L{n} 未见逐字：{frag[:20]}…")


# ============================================================ ② 引擎：无转折字段、成败仍二元
def _check_words(errs: list[str], scripts: Path) -> None:
    files = list(scripts.rglob("*.py"))
    if not files:
        errs.append("未检出脚本，无法核查转折字段")
    for path in files:
        s = _text(path)
        for w in WORDS:
            if w in s:
                errs.append(f"{path.relative_to(scripts.parent)} 出现「{w}」——转折层似已落地，须重核")


def check_engine(errs: list[str]) -> None:
    _check_words(errs, SCRIPTS)
    from chart import chart_from_pillars
    from analyze import analyze
    c = analyze(chart_from_pillars({"year": "丙子", "month": "戊戌", "day": "壬子", "hour": "庚子"}))
    cb = (c.get("conclusion") or {}).get("pattern_cheng_bai")
    if cb not in ("成格", "破格"):
        errs.append(f"ZP031 的 pattern_cheng_bai={cb!r} 越出二元——口径已变")
    for k in (c.get("conclusion") or {}):
        if any(w in str(k) for w in WORDS):
            errs.append(f"输出键出现转折字段 `{k}`——须重核")


# ============================================================ ③ 数据：该章覆盖与 expected 形态
def check_data(errs: list[str]) -> None:
    cs = _cases()
    chapter = [c for c in cs if "因成得败" in str(c.get("location", ""))]
    if len(chapter) != 1:
        errs.append(f"「因成得败」章的案例数变为 {len(chapter)}（本批登记为 1）——覆盖度变了，须重核")
    zp = next((c for c in cs if c.get("id") == "ZP031"), None)
    if not zp:
        errs.append("ZP031 不在案例库了——本批的实证锚没了")
        return
    if "因成得败" not in str(zp.get("source_quote", "")):
        errs.append("ZP031 的 source_quote 不再含「因成得败」——书句锚变了")
    exp = zp.get("expected") or {}
    if exp.get("pattern_cheng_bai") != "破格":
        errs.append(f"ZP031 expected.pattern_cheng_bai={exp.get('pattern_cheng_bai')!r} 变了")
    for k in exp:
        if any(w in str(k) for w in WORDS):
            errs.append(f"ZP031 expected 出现转折字段 `{k}`——数据侧似已落地，须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("而官煞不杂，煞刃局清", "而官煞相杂，煞刃局不清")
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：改书句仍判通过")

    e = []
    saved_cases = _text(CASES)
    try:
        d = json.loads(saved_cases)
        cs = d if isinstance(d, list) else (d.get("cases") or [])
        for c in cs:
            if c.get("id") == "ZP031":
                c["expected"]["pattern_cheng_bai"] = "因成得败"
        _CACHE[str(CASES)] = json.dumps(d, ensure_ascii=False, indent=2)
        check_data(e)
    finally:
        _CACHE[str(CASES)] = saved_cases
    if not e:
        errs.append("变异②未被识别：expected 改成「因成得败」仍判通过")

    e = []
    with TemporaryDirectory() as tmp:
        scripts = Path(tmp) / "scripts"
        probe = scripts / "bazi_factors" / "_probe629.py"
        probe.parent.mkdir(parents=True)
        probe.write_text('"""因成得败探针"""\nX = 1\n', encoding="utf-8")
        _check_words(e, scripts)
    if len(e) != 1 or probe.name not in e[0] or "因成得败" not in e[0]:
        errs.append("变异③未准确指出临时脚本中的「因成得败」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_engine, check_data, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
