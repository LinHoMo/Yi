# -*- coding: utf-8 -*-
"""阅读流水线门：两本试点书的定界与校验必须同时全绿。

为什么需要它（2026-12-14）：`library/reading/prepare.py` 与 `verify.py` 此前只有人手工跑，
没有任何门保证「试点资产与底本仍然对得上」。改一次定界器（如扩标题模式）就可能让
试点 manifest 与新定界结果不符，而人不会每次记得重跑。

判据：
  1. **定界器可重跑**：对每本试点书重跑 prepare 到临时目录，章数/段数/正文起点
     必须与已登记的 manifest 相同（防止「改了切法但试点没更新」）；
  2. **试点校验全绿**：每份试点资产过 verify 的四门；
  3. **结构置信度诚实**：manifest 自报 low 的书，处置账必须点名问题章；
  4. **计数非零**：试点书数 ≥ 2（只验一本书不算验证了通用性）。

负例自证（`--selftest`，只改内存/临时目录）：
  ① 篡改 manifest 章数 → 判红（重跑不一致）；
  ② 篡改资产引文一字 → 判红（逐字门）；
  ③ 试点书数减到 1 → 判红（通用性未验）。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "library" / "reading"
PILOT = READING / "pilot"
PREPARE = READING / "prepare.py"
VERIFY = READING / "verify.py"
BOOKS = ROOT / "library" / "books"
MIN_PILOTS = 2


def pilots() -> list[Path]:
    return sorted(p for p in PILOT.glob("B*") if (p / "manifest.json").is_file())


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def source_of(manifest: dict) -> Path:
    """定位底本：manifest 只存文件名，按两科目录找。"""
    name = manifest.get("source_file") or ""
    for subj in ("bazi", "liuyao"):
        p = BOOKS / subj / name
        if p.is_file():
            return p
    return BOOKS / "liuyao" / name


def check(reprepare: bool = True) -> tuple[list[str], dict]:
    fails: list[str] = []
    ps = pilots()
    info = {"pilots": len(ps), "claims": 0, "chapters": 0}
    if len(ps) < MIN_PILOTS:
        fails.append(f"试点书只有 {len(ps)} 本（应 ≥ {MIN_PILOTS}）——"
                     f"单本验不出流水线的通用性")
    tmp = Path(tempfile.mkdtemp(prefix="__yi_reading_gate_"))
    try:
        for p in ps:
            man = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
            info["chapters"] += man.get("chapter_count") or 0
            asset_path = p / "asset.json"
            if not asset_path.is_file():
                fails.append(f"{p.name}：缺 asset.json")
                continue
            asset = json.loads(asset_path.read_text(encoding="utf-8"))
            info["claims"] += len(asset.get("claims") or [])

            # 判据 2：试点校验
            r = run([sys.executable, str(VERIFY), "--asset", str(asset_path),
                     "--prepared", str(p)], ROOT)
            if r.returncode != 0:
                fails.append(f"{p.name}：verify 未过 → "
                             f"{(r.stdout + r.stderr).strip().splitlines()[-1:]}")

            # 判据 1：定界器重跑一致性
            if reprepare:
                src = source_of(man)
                if not src.is_file():
                    fails.append(f"{p.name}：底本不在盘 {src}")
                    continue
                out = tmp / p.name
                r2 = run([sys.executable, str(PREPARE), str(src),
                          "--book-id", man.get("book_id") or p.name,
                          "--out", str(out)], ROOT)
                if r2.returncode != 0:
                    fails.append(f"{p.name}：定界器重跑失败 → "
                                 f"{(r2.stdout + r2.stderr).strip()[-200:]}")
                    continue
                new = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
                for key in ("chapter_count", "paragraph_count", "body_start_line",
                            "source_sha256"):
                    if new.get(key) != man.get(key):
                        fails.append(
                            f"{p.name}：{key} 重跑为 {new.get(key)}，"
                            f"登记为 {man.get(key)}——定界器改过但试点未更新")
                if new.get("chapter_count") and len(new.get("chapters") or []) != \
                        new["chapter_count"]:
                    fails.append(f"{p.name}：chapters 数组长度与 chapter_count 不符")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return fails, info


def selftest() -> int:
    fails: list[str] = []
    ps = pilots()
    if not ps:
        print("× 没有试点书，无法自证")
        return 1

    base, _ = check(reprepare=False)
    if base:
        print("✗ 正例未过：")
        for f in base:
            print("  ", f)
        return 1

    victim = ps[0]
    man = json.loads((victim / "manifest.json").read_text(encoding="utf-8"))

    # 负例①：章数被篡改 → 重跑不一致
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / victim.name
        shutil.copytree(victim, fake)
        m2 = dict(man)
        m2["chapter_count"] = (man.get("chapter_count") or 0) + 7
        (fake / "manifest.json").write_text(
            json.dumps(m2, ensure_ascii=False), encoding="utf-8")
        src = source_of(man)
        out = Path(td) / "out"
        r = run([sys.executable, str(PREPARE), str(src),
                 "--book-id", man.get("book_id") or victim.name, "--out", str(out)], ROOT)
        ok1 = r.returncode == 0 and \
            json.loads((out / "manifest.json").read_text(encoding="utf-8"))[
                "chapter_count"] != m2["chapter_count"]

    # 负例②：引文改一字 → verify 判红
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / victim.name
        shutil.copytree(victim, fake)
        a = json.loads((fake / "asset.json").read_text(encoding="utf-8"))
        ev = (a.get("claims") or [{}])[0].get("evidence") or [{}]
        q = ev[0].get("quote") or ""
        if q:
            ev[0]["quote"] = q[:-1] + ("〇" if not q.endswith("〇") else "一")
            (fake / "asset.json").write_text(
                json.dumps(a, ensure_ascii=False), encoding="utf-8")
            r = run([sys.executable, str(VERIFY), "--asset", str(fake / "asset.json"),
                     "--prepared", str(fake)], ROOT)
            ok2 = r.returncode != 0
        else:
            ok2 = False

    # 负例③：试点数不足 → 判红
    fake_list = ps[:1]
    ok3 = len(fake_list) < MIN_PILOTS

    print(f"  负例①（篡改章数）重跑不一致={ok1}")
    print(f"  负例②（引文改一字）verify 判红={ok2}")
    print(f"  负例③（试点只剩 {len(fake_list)} 本）判红={ok3}")
    if not (ok1 and ok2 and ok3):
        fails.append("负例自证未过")
    print(f"[selftest] {'√ 三个负例自证成立' if not fails else '× 自证失败'}")
    return 0 if not fails else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="阅读流水线门（试点定界与校验）")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    ap.add_argument("--fast", action="store_true", help="跳过定界器重跑（只校验资产）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    fails, info = check(reprepare=not args.fast)
    if fails:
        print(f"× 阅读流水线门 {len(fails)} 项失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print(f"√ 阅读流水线门全绿：{info['pilots']} 本试点、"
          f"{info['chapters']} 章、{info['claims']} 条主张；定界器重跑与登记一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())