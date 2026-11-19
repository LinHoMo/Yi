# -*- utf-8 -*-
"""bazi/tests 全量跑（768 批）：161 个测试此前只有 smoke/regression 被 check.py 点名，
其余 159 个靠人手跑——765 批扩例后实测 **24 个静默变红**，没有任何门报。本器把它们一次跑完，
并由 check.py `[46]` 挂上；任何红都判门红。

用法：
    python dev_tools/run_all_tests.py            # 并发跑全部，红则退码 1
    python dev_tools/run_all_tests.py --selftest # 负例自证：临时假测试必须被抓

并发 8 路：本机实测串行约 90s，并发后约 20s。
"""
from __future__ import annotations

import concurrent.futures as cf
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "bazi" / "tests"
TIMEOUT = 120


def run_one(path: Path) -> tuple[str, int, str]:
    try:
        r = subprocess.run([sys.executable, str(path)], cwd=str(ROOT / "bazi"),
                           capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return path.name, 124, "TIMEOUT"
    out = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
    tail = " | ".join(out[-2:])[:180] if out else ""
    return path.name, r.returncode, tail


def main(selftest: bool = False) -> int:
    files = sorted(p for p in TESTS.glob("*_test.py") if p.name != "__init__.py")
    if len(files) < 100:
        print(f"× 只找到 {len(files)} 个测试——扫描面异常（不得当作已验）")
        return 1
    bad = []
    with cf.ThreadPoolExecutor(max_workers=16) as ex:
        for name, rc, tail in ex.map(run_one, files):
            if rc != 0:
                bad.append((name, rc, tail))
    for name, rc, tail in bad:
        print(f"  × {name}（rc={rc}） {tail}")
    if bad:
        print(f"× 全测面：{len(bad)}/{len(files)} 个测试未过")
        return 1
    print(f"  √ 全测面：{len(files)} 个测试全过（并发 16）")

    if selftest:
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td) / "fake_test.py"
            fake.write_text("raise SystemExit(1)\n", encoding="utf-8")
            name, rc, _ = run_one(fake)
            assert rc != 0, "负例（假测试退码 1）未被抓"
        print("  √ selftest：假测试退码 1 被抓")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("--selftest" in sys.argv))
