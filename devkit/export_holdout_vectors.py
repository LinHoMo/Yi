# -*- coding: utf-8 -*-
"""holdout 案例共享向量导出器（第八百三十四批，对标 P2-3）。

## 为什么

对标调研（`docs/archive/2026-12/GITHUB-BENCHMARK-2026-12-14.md` §2.1 / 采纳表 #13）发现 Nhat Nguyet
用「输入／期望」双列向量文件让任意语言实现跨仓对拍自证等价（Port Challenge 形态）。
Yi 的 holdout 案例本就是机读的，导出成同样形态可让外部实现与我们对拍。

## 红线（AGENTS §一.2 / §一.3 / §三.4）

1. **案例库物理隔离不因发布放松**：本器只**读**案例库并写出向量文件到指定位置，
   产物落 gitignore 的 `data/cache/` 或调用方指定的仓外目录——**不得**进交付路径、
   不得进发布包（`build_release.py` 的排除面已含 `data/cases/`，本器不改变该面）。
2. **只导结构因子，不导断语**：四柱、旬空、六亲等机械维度可导；
   吉凶判定、格局高低、应期结论一律不导——那些是判读层，导出即等于把「解读」当基准外流。
3. **不用引擎输出反推 expected**：向量里的 `ra` 一律取案例**已存的书载真值**字段，
   不现场跑引擎回填（否则向量自证，跨仓对拍失去意义）。
4. **不带书证引文**：`source_quote`／`basis` 等引文字段不进向量文件——
   引文回指责任在 Yi 侧门，公开向量只承载可机械对拍的结构值。

## 输出形态（与 Nhat Nguyet 的 `vao`/`ra` 对齐）

JSONL，一行一个用例：

    {"id": "HO001", "subject": "liuyao", "split": "holdout",
     "vao": {"question": "...", "datetime": "...", ...},
     "ra": {"use_god": "...", "yingqi_branches": [...]}}

字段选择按 `--fields` 白名单，白名单本身是本器的判据——新增字段必须先在此登记理由。

## 用法

    python devkit/export_holdout_vectors.py                    # 两科 holdout → data/cache/vectors/
    python devkit/export_holdout_vectors.py --subject liuyao
    python devkit/export_holdout_vectors.py --out <仓外目录>
    python devkit/export_holdout_vectors.py --check            # 只校验导出面合规，不写盘
    python devkit/export_holdout_vectors.py --selftest         # 负例自证

退出码：全绿 0；判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "cache" / "vectors"

# ── 字段白名单（判据本体）─────────────────────────────────────────────────
# 输入面：只收「起盘必需且与判读无关」的字段。
VAO_FIELDS = {
    "liuyao": ("question", "datetime", "hexagram", "moving", "day_ganzhi", "month_branch"),
    "bazi": ("datetime", "date", "hour_branch", "gender", "calendar"),
}
# 期望面：只收机械结构维度。**吉凶/格局高低/应期结论不在其列**（见 docstring 红线 2）。
RA_FIELDS = {
    "liuyao": ("use_god", "use_god_branch", "yingqi_branches", "empty_branches",
               "world_line", "response_line"),
    "bazi": ("pillars", "xunkong", "dayun_dir"),
}
# 禁出字段（出现即判红）：引文、断语、判读层。
FORBIDDEN_FIELDS = {
    "source_quote", "basis", "quote", "verdict", "judgment", "judgement",
    "吉凶", "断语", "解读", "格局高低", "score", "aligned_score",
}

CASE_FILES = {
    "liuyao": (ROOT / "liuyao" / "data" / "cases" / "classical_cases.json",
               ROOT / "liuyao" / "data" / "cases" / "case_splits.json"),
    # 八字的古籍案例在 bazi_classical_cases.json（bazi_cases.json 是机械因子 regression，
    # 非古籍占验、不进 holdout 向量）；split 标记在 cases[].split 与 splits 双处。
    "bazi": (ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json", None),
}


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _liuyao_cases() -> tuple[list[dict], list[str]]:
    """六爻 holdout 案例：classical_cases.json 的 cases，按 case_splits.json 的 holdout 过滤。"""
    cases_path, splits_path = CASE_FILES["liuyao"]
    if not cases_path.is_file() or not splits_path.is_file():
        return [], ["六爻案例或 split 文件缺失"]
    cases = _load(cases_path).get("cases") or []
    holdout = set((_load(splits_path).get("holdout") or []))
    picked = [c for c in cases if str(c.get("id")) in holdout]
    return picked, []


def _bazi_cases() -> tuple[list[dict], list[str]]:
    """八字 holdout 古籍案例：bazi_classical_cases.json 里 split=holdout 的条目。

    不用 splits.holdout 的 id 列表——该列表与 cases[].split 可能不同步，
    以每条自带的 split 为准（缺 split 时再回落到 splits 名单）。
    """
    cases_path, _ = CASE_FILES["bazi"]
    if not cases_path.is_file():
        return [], ["八字古籍案例文件缺失"]
    data = _load(cases_path)
    cases = data.get("cases") or []
    listed = set((data.get("splits") or {}).get("holdout") or [])
    picked = []
    for c in cases:
        split = c.get("split")
        if split == "holdout" or (split is None and str(c.get("id")) in listed):
            picked.append(c)
    return picked, []


LOADERS = {"liuyao": _liuyao_cases, "bazi": _bazi_cases}


def project(case: dict, subject: str) -> dict:
    """按白名单投影一条案例；缺字段即跳过（不补造）。

    两科把输入放在不同位置：六爻在条目顶层（question/datetime），
    八字在 `pillars` 子对象（`{"datetime": ...}`）——都取到顶层 vao 下。
    """
    vao = {k: case[k] for k in VAO_FIELDS[subject] if k in case}
    nested = case.get("pillars")
    if isinstance(nested, dict):
        for k in VAO_FIELDS[subject]:
            if k in nested and k not in vao:
                vao[k] = nested[k]
    expect = case.get("expect") or case.get("expected") or {}
    ra = {}
    for k in RA_FIELDS[subject]:
        if k in expect:
            ra[k] = expect[k]
        elif k in case:
            ra[k] = case[k]
    return {
        "id": case.get("id"),
        "subject": subject,
        "split": "holdout",
        "vao": vao,
        "ra": ra,
    }


def validate(rows: list[dict], subject: str) -> list[str]:
    """导出面合规：无禁出字段、无引文、每行都有 id/vao/ra。"""
    problems: list[str] = []
    if not rows:
        return [f"{subject}：导不出任何用例——先确认 split 与案例文件，0 结果 ≠ 通过"]
    allowed = set(VAO_FIELDS[subject]) | set(RA_FIELDS[subject]) | {"id", "subject", "split", "vao", "ra"}
    for row in rows:
        rid = row.get("id")
        if not rid:
            problems.append(f"{subject}：有一行缺 id")
        if not row.get("vao"):
            problems.append(f"{subject}/{rid}：vao 为空")
        if not row.get("ra"):
            problems.append(f"{subject}/{rid}：ra 为空（结构因子一个都没取到）")
        for key in list(row.get("vao") or {}) + list(row.get("ra") or {}):
            if key in FORBIDDEN_FIELDS:
                problems.append(f"{subject}/{rid}：禁出字段 `{key}` 出现在向量里")
            if key not in allowed:
                problems.append(f"{subject}/{rid}：字段 `{key}` 不在白名单（新增须先登记理由）")
    return problems


def export(subjects: list[str], out_dir: Path, dry: bool = False) -> tuple[int, list[str]]:
    problems: list[str] = []
    total = 0
    for subject in subjects:
        cases, errs = LOADERS[subject]()
        problems.extend(errs)
        if errs:
            continue
        rows = [project(c, subject) for c in cases]
        rows = [r for r in rows if r["id"]]
        problems.extend(validate(rows, subject))
        total += len(rows)
        if not dry and rows:
            out_dir.mkdir(parents=True, exist_ok=True)
            target = out_dir / f"{subject}-holdout.jsonl"
            target.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows) + "\n",
                encoding="utf-8",
            )
            print(f"  {subject}: {len(rows)} 例 → {target}")
        elif dry:
            print(f"  {subject}: {len(rows)} 例（dry-run，未写盘）")
    return total, problems


def selftest() -> int:
    """负例自证：注入禁出字段、注入白名单外字段、清空 rows，validate 必须判红。"""
    fails = []
    good = [{"id": "X1", "subject": "liuyao", "split": "holdout",
             "vao": {"question": "q"}, "ra": {"use_god": "财"}}]
    if validate(good, "liuyao"):
        fails.append("正例未过：" + "；".join(validate(good, "liuyao")))
    bad1 = [dict(good[0], ra={"use_god": "财", "source_quote": "原文"})]
    ok1 = any("禁出字段" in p for p in validate(bad1, "liuyao"))
    bad2 = [dict(good[0], ra={"use_god": "财", "mystery_field": 1})]
    ok2 = any("不在白名单" in p for p in validate(bad2, "liuyao"))
    ok3 = any("0 结果" in p for p in validate([], "liuyao"))
    print(f"  负例①（禁出字段 source_quote）判红={ok1}")
    print(f"  负例②（白名单外字段）判红={ok2}")
    print(f"  负例③（零用例）判红={ok3}")
    if not ok1:
        fails.append("负例①未被抓到")
    if not ok2:
        fails.append("负例②未被抓到")
    if not ok3:
        fails.append("负例③未被抓到")
    if fails:
        for f in fails:
            print("  ×", f)
        return 1
    print("√ 向量导出器负例自证通过（三类非法导出均判红）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="holdout 案例共享向量导出器（第八百三十四批）")
    ap.add_argument("--subject", choices=["liuyao", "bazi", "both"], default="both")
    ap.add_argument("--out", help="输出目录（默认 data/cache/vectors/；建议仓外）")
    ap.add_argument("--check", action="store_true", help="只校验导出面，不写盘")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    subjects = ["liuyao", "bazi"] if args.subject == "both" else [args.subject]
    out_dir = Path(args.out) if args.out else DEFAULT_OUT
    if not args.check and not args.out:
        # 默认落 gitignore 的 data/cache/：永不进交付路径（红线 1）
        out_dir = DEFAULT_OUT
    total, problems = export(subjects, out_dir, dry=args.check)
    if problems:
        print("× 导出面不合规：")
        for p in problems[:10]:
            print("   -", p)
        return 1
    if args.check:
        print(f"√ 导出面合规：{total} 例可导出（dry-run，未写盘）")
    else:
        print(f"√ 已导出 {total} 例 holdout 共享向量 → {out_dir}")
        print("  提示：产物落 data/cache/（gitignore）；对外发布须人工确认不夹带书证引文。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
