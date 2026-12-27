# -*- coding: utf-8 -*-
"""版本择优台账门（八字 [50]／六爻 [55]；六爻第九百四十三批、八字第八百一十七批同批落地）：底本必须"登记过、择优过、可复算"。

为什么设这道门：仓里的 `data/sources/*.txt` 是全部「逐字回验」的根，此前只有 `[42]` 门核对
「provenance 登记值 ↔ 在盘字节」，没有人回答三个更要紧的问题——

  1. 这份底本到底是**哪个版本**（四库本？殆知阁转录？维基文库转录？余春台本还是徐乐吾评注本）？
  2. 有没有**第二条独立转录链**可以互相印证？没有的话，讹误能不能自查？
  3. 同一部书有几条链时，**选了哪一条当底本、为什么不选另一条**？

`[42]` 只能证明「文件没被改过」，证明不了「文件是不是好书」。本门把这三问落成机读台账
`data/sources/edition_register.json`，并逐条与在盘事实对账：

  · 每份 `data/sources/*.txt` 必须**恰好**在台账里出现一次（漏登记＝有底本没人择优；幽灵＝台账说谎）；
  · `base` 必须在盘、必须有同名 provenance（`[42]` 的前提）；
  · `chain == "dual"` 必有 `references` 且必有 `collation`（双向覆盖率／用字重叠／判定）；
  · `chain == "fragment"` 是 `dual` 的弱化档：第二链存在但篇幅/质量不足以校勘全文，
    同样要 `references`＋`collation`，且**必须**写 `single_chain_risk` 说明它哪里不够用；
  · `chain == "single"` 必写 `single_chain_risk`——单链不是罪，**假装有链**才是；
  · `dual`／`fragment` 必写 `ref_kind`＋`ref_evidence`：**低覆盖必须归因**。覆盖率 0.0 既可能是
    「上游没数字化」也可能是「我们抓漏了」，两者在数字上长得一模一样，先前的台账把前者当版本
    事实登记、把后者当同类，等于把抓取缺陷洗成版本差异。`ref_kind` 只收四种归因
    （`digitized`／`not_digitized`／`excerpt`／`glyph_diff`），且 `digitized` 遇到 <10% 覆盖率直接判红
    ——那说明**抓取**要修，不是书的问题；`not_digitized` 还要回该参照本的 provenance 里
    找到「未数字化／missingtitle」字样，否则就是一句没人核的自述；
  · `--recompute` 时用共享内核 `collate_editions.py` 现场重算，登记值与实测差 >0.01 判红
    （防"抄一次就没人对"的假事实；与 §六.6 同一条纪律）。

    python dev_tools/check_edition_register.py                # 结构对账（快）
    python dev_tools/check_edition_register.py --recompute    # 结构 + 现场重算（慢，[50] 用这个）
    python dev_tools/check_edition_register.py --emit         # 按在盘事实重写 collation 数值
    python dev_tools/check_edition_register.py --selftest     # 负例自证（逐类注入见 cases 表）
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
SRC = DISC / "data" / "sources"
REGISTER = SRC / "edition_register.json"
T2S = DISC / "dev_tools" / "t2s_table.json"

SCHEMA = "yi-edition-register/1"
REQUIRED_POLICY = ("criteria", "collation_tool", "k", "thresholds", "normalizer")
MIN_WORKS = {"bazi": 18, "liuyao": 12}  # 下限＝现有部数；只准增不准减（删书必须同批改本表并说明）
MIN_CRITERIA = 3

# 第二链归因：低覆盖率必须说清是「书没数字化」还是「我们没抓全」，二者不可混记。
REF_KINDS = ("digitized", "not_digitized", "excerpt", "glyph_diff")
KINDS_NEED_EVIDENCE = ("not_digitized", "excerpt", "glyph_diff")
LOW_COVERAGE = 0.10  # 低于此值不许标 digitized：那是抓取缺陷，不是版本事实
NOT_DIGITIZED_MARKS = ("未数字化", "missingtitle")


def _subject() -> str:
    return DISC.name


def _load(t2s_path: Path | None = None):
    sys.path.insert(0, str(HERE))
    from collate_editions import collate, to_hans  # noqa: E402
    if to_hans("繁體") != "繁体":
        raise RuntimeError("校勘需要繁简转换，请运行 python -m pip install zhconv==1.4.3 后重算")
    t2s = None
    p = t2s_path or T2S
    if _subject() == "bazi" or t2s_path is not None:
        if not p.is_file():
            raise RuntimeError(f"校勘缺少登记的繁简补字表 {p.name}")
        t2s = json.loads(p.read_text(encoding="utf-8"))
    return collate, t2s


def _prov_for(fname: str) -> Path | None:
    """底本 → 同名 provenance。命名有两套历史（`__no_such__.provenance.json` 与 `__no_such___wikitext.provenance.json`），
    故按候选顺序找，找不到返回 None（由调用方判红，不静默放过）。"""
    stem = fname
    for suf in (".wikitext.txt", ".dz.txt", ".txt"):
        if fname.endswith(suf):
            stem = fname[: -len(suf)]
            break
    cands = [SRC / f"{stem}.provenance.json"]
    if fname.endswith(".wikitext.txt"):
        cands.insert(0, SRC / f"{stem}_wikitext.provenance.json")
    return next((c for c in cands if c.exists()), None)


def optional_raw(fname: str) -> bool:
    """附属抓取件只按同文件的登记判断。校订底本和首参照本必须在盘。"""
    prov = _prov_for(fname)
    if not prov or not fname.endswith(".wikitext.txt"):
        return False
    data = json.loads(prov.read_text(encoding="utf-8"))
    return data.get("optional_raw") is True and data.get("source_file") == f"data/sources/{fname}"


def _prov_text(fname: str) -> str:
    """参照本的 provenance 自述全文（probe.verdict ＋ note）；读不到返回空串，由调用方判红。"""
    prov = _prov_for(fname)
    if prov is None:
        return ""
    try:
        data = json.loads(prov.read_text(encoding="utf-8"))
    except Exception:
        return ""
    probe = data.get("probe") or {}
    return " ".join(str(x) for x in (probe.get("verdict"), probe.get("insource_search"), data.get("note")) if x)


def _measure(entry: dict, collate, t2s) -> dict | None:
    """按台账里的 base/references 现场重算；返回与登记同形的 collation。"""
    if entry.get("chain") not in ("dual", "fragment") or not entry.get("references"):
        return None
    base = SRC / entry["base"]
    ref = SRC / entry["references"][0]
    if not base.exists() or not ref.exists():
        return None
    res = collate(base, ref, t2s)
    return {"base_coverage": res["base_coverage"], "ref_coverage": res["ref_coverage"],
            "char_overlap": res["char_overlap"], "gap_count": res["gap_count"],
            "verdict": res["verdict"]}


def check(register_path: Path = REGISTER, recompute: bool = False) -> list[str]:
    problems: list[str] = []
    if not register_path.exists():
        return [f"台账不存在：{register_path.relative_to(DISC.parent)}"]
    reg = json.loads(register_path.read_text(encoding="utf-8"))
    if reg.get("schema") != SCHEMA:
        problems.append(f"schema 不是 {SCHEMA}：{reg.get('schema')!r}")
    if reg.get("subject") != _subject():
        problems.append(f"subject 登记为 {reg.get('subject')!r}，实际目录是 {_subject()!r}")
    pol = reg.get("policy") or {}
    for key in REQUIRED_POLICY:
        if key not in pol:
            problems.append(f"policy 缺 {key}")
    if len(pol.get("criteria") or []) < MIN_CRITERIA:
        problems.append(f"policy.criteria 少于 {MIN_CRITERIA} 条（择优准则必须写清）")

    works = reg.get("works") or []
    if len(works) < MIN_WORKS.get(_subject(), 10):
        problems.append(f"works 只有 {len(works)} 部，低于下限 {MIN_WORKS.get(_subject(), 10)}"
                        "（0 结果 ≠ 通过：先确认不是路径解析错了）")

    on_disk = {p.name for p in SRC.glob("*.txt")}
    registered: dict[str, str] = {}
    seen_base: set[str] = set()
    for w in works:
        base = w.get("base")
        if not base:
            problems.append(f"作品 {w.get('work')!r} 没有 base")
            continue
        if base in seen_base:
            problems.append(f"base 重复登记：{base}")
        seen_base.add(base)
        if base not in on_disk:
            problems.append(f"{base} 不在盘（台账指向不存在的底本）")
        prov = _prov_for(base)
        if prov is None:
            problems.append(f"{base} 缺同名 provenance（[42] 无从核对）")
        for index, f in enumerate([base] + list(w.get("references") or [])):
            if f not in on_disk and not (index > 1 and optional_raw(f)):
                problems.append(f"{w.get('work')} 引用 {f} 不在盘")
            if f in registered:
                problems.append(f"{f} 同时登记在 {registered[f]} 与 {w.get('work')}（一份底本只能属于一部书）")
            registered[f] = w.get("work")

        chain = w.get("chain")
        if chain not in ("dual", "fragment", "single"):
            problems.append(f"{w.get('work')} 的 chain 只能是 dual/fragment/single：{chain!r}")
        if chain in ("dual", "fragment"):
            if not w.get("references"):
                problems.append(f"{w.get('work')} 标 {chain} 却没有 references")
            col = w.get("collation") or {}
            for key in ("base_coverage", "ref_coverage", "char_overlap"):
                val = col.get(key)
                if not isinstance(val, (int, float)) or not (0.0 <= val <= 1.0):
                    problems.append(f"{w.get('work')} 的 collation.{key} 不是 0~1 的数：{val!r}")
            if not col.get("verdict"):
                problems.append(f"{w.get('work')} 的 collation 缺 verdict")
            kind = w.get("ref_kind")
            if kind not in REF_KINDS:
                problems.append(f"{w.get('work')} 的 ref_kind 只能是 {'/'.join(REF_KINDS)}：{kind!r}"
                                "（低覆盖必须归因，否则分不清『上游未数字化』与『抓取失败』）")
            else:
                refs = w.get("references") or []
                if kind == "digitized" and refs:
                    low = [k for k in ("base_coverage", "ref_coverage")
                           if isinstance(col.get(k), (int, float)) and col[k] < LOW_COVERAGE]
                    if low:
                        problems.append(f"{w.get('work')} 标 reference digitized 但 {'/'.join(low)}"
                                        f" 低于 {LOW_COVERAGE:.0%}——先修抓取，别把抓取缺陷登记成版本事实")
                if kind == "not_digitized" and refs:
                    txt = _prov_text(refs[0])
                    if not txt:
                        problems.append(f"{w.get('work')} 的参照本 {refs[0]} 没有可读 provenance，"
                                        "『未数字化』无从核对")
                    elif not any(m in txt for m in NOT_DIGITIZED_MARKS):
                        problems.append(f"{w.get('work')} 标 not_digitized，但 {refs[0]} 的 provenance "
                                        "里没有『未数字化／missingtitle』字样——自述与记录不符")
                if kind in KINDS_NEED_EVIDENCE and not (w.get("ref_evidence") or "").strip():
                    problems.append(f"{w.get('work')} 的 ref_kind={kind} 必须写 ref_evidence（凭据在哪、谁核过）")
        elif chain == "single":
            if w.get("references"):
                problems.append(f"{w.get('work')} 标 single 却带了 references")
        if chain in ("single", "fragment") and not (w.get("single_chain_risk") or "").strip():
            problems.append(f"{w.get('work')} 的第二链不存在或不足，必须写 single_chain_risk（不假装有链）")

    for name in sorted(on_disk - set(registered)):
        problems.append(f"{name} 在盘但没登记（有底本没人择优）")

    if recompute and not problems:
        try:
            collate, t2s = _load()
        except RuntimeError as exc:
            return [str(exc)]
        for w in works:
            if w.get("chain") not in ("dual", "fragment"):
                continue
            live = _measure(w, collate, t2s)
            if live is None:
                problems.append(f"{w.get('work')} 无法重算（底本或参照本不在盘）")
                continue
            old = w.get("collation") or {}
            for key in ("base_coverage", "ref_coverage", "char_overlap"):
                if abs(float(old.get(key, -1)) - float(live[key])) > 0.01:
                    problems.append(f"{w.get('work')} 的 {key} 登记 {old.get(key)} vs 现场 {live[key]}")
    return problems


def emit(register_path: Path = REGISTER) -> int:
    """按在盘事实重写 dual 作品的 collation 数值；policy/note 一字不动。"""
    reg = json.loads(register_path.read_text(encoding="utf-8"))
    try:
        collate, t2s = _load()
    except RuntimeError as exc:
        print(f"× 未写入：{exc}")
        return 1
    changed = 0
    for w in reg.get("works") or []:
        live = _measure(w, collate, t2s)
        if live is None:
            continue
        if w.get("collation") != live:
            w["collation"] = live
            changed += 1
    register_path.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"√ 已按现场实测重写 {changed} 部作品的 collation（{register_path.name}）")
    return 0


def _first(reg: dict, chain: str) -> dict | None:
    return next((w for w in reg.get("works") or [] if w.get("chain") == chain), None)


def _selftest() -> int:
    """负例自证：往临时台账里逐类注入缺陷，每一类都必须被抓出来（§四.8）。"""
    base = json.loads(REGISTER.read_text(encoding="utf-8"))

    def run(mutate) -> list[str]:
        reg = json.loads(json.dumps(base))
        mutate(reg)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "edition_register.json"
            p.write_text(json.dumps(reg, ensure_ascii=False), encoding="utf-8")
            return check(p, recompute=False)

    # (标签, 注入, 必须出现的判红理由片段)——只断言「有错」不够：判红得很可能出于别的分支，
    # 那就等于这条负例没测到自己要测的那一义（§四.8「全绿的新门先怀疑、再证明」）。
    cases = [
        ("底本不在盘", lambda r: r["works"][0].__setitem__("base", "no_such_book.dz.txt"), "不在盘"),
        ("幽灵底本", lambda r: r["works"][-1].__setitem__("base", "ghost_只有台账.txt"), "不在盘"),
        ("base 重复", lambda r: r["works"][1].__setitem__("base", r["works"][0]["base"]), "重复登记"),
        ("chain 非法", lambda r: r["works"][0].__setitem__("chain", "maybe"), "chain 只能"),
        ("dual 无参照", lambda r: [w.update({"references": [], "collation": {}})
                                    for w in r["works"] if w.get("chain") == "dual"],
         "却没有 references"),
        ("覆盖率越界", lambda r: [w["collation"].__setitem__("base_coverage", 1.7)
                                    for w in r["works"] if w.get("chain") == "dual"],
         "不是 0~1"),
        ("单链不写风险", lambda r: [w.pop("single_chain_risk", None)
                                    for w in r["works"] if w.get("chain") == "single"],
         "single_chain_risk"),
        ("择优准则不足", lambda r: r["policy"].__setitem__("criteria", ["只有一条"]), "criteria 少于"),
        ("works 少于下限", lambda r: r.__setitem__("works", r["works"][:2]), "低于下限"),
        ("subject 不匹配", lambda r: r.__setitem__("subject", "liuyao" if _subject() == "bazi" else "bazi"),
         "subject 登记为"),
        ("在盘底本漏登记", lambda r: r.__setitem__("works", r["works"][:-1]), "没登记"),
        # 参照本编号对不上（幽灵参照）：底本在盘、chain 合法，错只在 references
        ("幽灵参照本", lambda r: [w["references"].__setitem__(0, "ghost_ref.txt")
                                    for w in r["works"] if w.get("chain") == "dual"],
         "不在盘"),
        ("附属参照漏登记", lambda r: _first(r, "dual")["references"].append("_missing.wikitext.txt"),
         "不在盘"),
        # ——第二链归因（覆盖率 0.0 既可能是上游未数字化，也可能是我们抓漏了）——
        ("第二链未归因", lambda r: [w.pop("ref_kind", None)
                                    for w in r["works"] if w.get("chain") == "dual"],
         "ref_kind 只能是"),
        ("归因值非法", lambda r: [w.__setitem__("ref_kind", "maybe") for w in r["works"]
                                   if w.get("chain") == "dual"],
         "ref_kind 只能是"),
        ("近乎空却标已数字化",
         lambda r: [(w.update({"ref_kind": "digitized"}),
                     w["collation"].__setitem__("ref_coverage", 0.02))
                    for w in r["works"] if w.get("chain") == "dual"],
         "先修抓取"),
        ("未数字化无凭据",
         lambda r: [w.update({"ref_kind": "not_digitized", "ref_evidence": "据说是没数字化"})
                    for w in r["works"] if w.get("chain") == "dual"],
         "自述与记录不符"),
        ("节录不写凭据",
         lambda r: [w.update({"ref_kind": "excerpt", "ref_evidence": ""})
                    for w in r["works"] if w.get("chain") == "dual"],
         "必须写 ref_evidence"),
    ]

    ok, bad = 0, []
    for label, fn, expect in cases:
        probs = run(fn)
        if any(expect in p for p in probs):
            ok += 1
        else:
            bad.append(f"{label}（未见「{expect}」，实得 {probs[:1] or '无判红'}）")
    if bad:
        print(f"× edition_register selftest：{len(bad)} 类负例没抓住——" + "；".join(bad))
        return 1
    labels = "/".join(label for label, _, _ in cases)
    print(f"√ edition_register selftest：{ok} 类负例全部按各自理由判红（{labels}）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="版本择优台账门（登记·对账·重算）")
    ap.add_argument("--recompute", action="store_true", help="现场重算覆盖率并与登记值比对")
    ap.add_argument("--emit", action="store_true", help="按在盘事实重写 collation 数值")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return _selftest()
    if args.emit:
        return emit()
    problems = check(recompute=args.recompute)
    if problems:
        print(f"× 版本择优台账不过（{len(problems)} 项）：")
        for p in problems:
            print(f"  · {p}")
        return 1
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))
    dual = sum(1 for w in reg["works"] if w.get("chain") == "dual")
    frag = sum(1 for w in reg["works"] if w.get("chain") == "fragment")
    single = sum(1 for w in reg["works"] if w.get("chain") == "single")
    tail = "（含现场重算）" if args.recompute else ""
    kinds = sorted({w.get("ref_kind") for w in reg["works"] if w.get("ref_kind")})
    print(f"√ 版本择优台账：{len(reg['works'])} 部"
          f"（双链 {dual}／参照不足 {frag}／单链 {single}）全部登记在册，底本在盘、"
          f"provenance 齐备、择优理由与风险字段完备；"
          f"第二链归因 {'／'.join(kinds) or '（无参照本）'}{tail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
