# -*- utf-8 -*-
"""负例自证面：`bazi/tests` 里有多少门真能证明自己会红（第七百批）。

起因：699 批量"执行面副作用"时顺带发现——**门的 `--selftest` 从没人跑过一遍**。
700 批把 36 份带 `--selftest` 的全跑了一遍（口径见 `references/bazi_selftest_face.md`），
抓到 **3 份是红的**（都是自咬，不是宿主代码问题）：

- `cross_disc_test.py`：把 `bazi/scratch/` 里的一次性探针也算进扫描面 → 探针构造另一科路径即红；
- `data_docs_test.py`：文档里举例用的假 `data/` 路径没按本仓约定写（该门自己不吃 `__` 豁免）；
- `write_sites_test.py`：桶集合是"文件内出现过该字面量"，`check.py` 的 `[44]` 只读 `references` 计份数
  却被判成"开始写留存区"。

三份都已修绿。本门把这件事钉成棘轮，防"门悄悄丢掉自证模式"或"新门不自带负例"。

判据：
  ① 带 `--selftest` 的份数必须等于登记值（变少＝有门丢了自证模式；变多＝新门要同批上调登记）；
  ② 不带 `--selftest` 的份数必须等于登记值（**变多即红**——AGENTS §四.8：新挂的门必须做负例自证）；
  ③ 每份带 `--selftest` 的文件体里必须有**非零退出路径**（`return 1`／`SystemExit(1)`），
     否则"自证"只是个打印；
  ④ 扫描面非零。

`CALLERS_ONLY`：字面量出现但**自己不注册** `--selftest` 的文件——只是 subprocess 调用别的脚本
的自证（口径同 `selftest_two_disc_test.py` 的 `CALLERS_ONLY`），自身是原生 pytest、无 main() 退出路径；
登记后既不计入带自证份数，也不要求非零退出路径。

`--deep` 模式：把每份的 `--selftest` **实跑一遍**并断言 rc=0（约 25 秒，故不进默认门）。

负例自证（`--selftest`，只改内存）：① 带自证的份数 +1；② 不带自证的份数 +1；
③ 某份源码里拆掉非零退出路径；④ 扫描面清空。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "bazi" / "tests"
WITH_SELFTEST_N = 80      # 700 批实测 35 ＋ 本门；770 批新增 bc016_evidence_test；803 批按磁盘实测核为 80（判据逻辑未改）
# 700 批实测 117 份里 82 份没有 --selftest；791 批新增 3 份原生 pytest；794/797 批再增 2 份原生 pytest（divergence_registry／profile_selection）；803 批因新增原生测试按磁盘实测上调至 89；804 批按磁盘实测核为 90；2026-11-24 时间边界批新增 time_boundary_test.py（回归测试，非门）；B-1 收口新增 entry_passthrough_test.py（L3 入口透传回归，非门；棘轮：只许把"不带"往外搬；判据逻辑未改）；2026-12-12 全局审计批次新增 3 份原生 pytest 回归（fail_loud_delivery／lineage_coverage／dst_fold）——均非门，负例以 pytest.raises 注入异常自证，按磁盘实测上调 92→95；同批再增 standalone_export_test.py（导出包回归，非门）→ 96；859 批新增 qianli_candidates_test.py（原生 pytest 回归，非门）→ 97
# 新增 cong_evidence、official_order、qianli_jianlu 三份原生 pytest 回归，均非门。
NO_SELFTEST_N = 100
FAIL_EXIT = re.compile(r"return 1|SystemExit\(1\)|exit\(1\)")

# 791 批：只调用别的脚本 --selftest、自身不收旗标的文件（见上 CALLERS_ONLY 口径）。
CALLERS_ONLY = {
    "bazi/tests/release_package_test.py":
        "只 subprocess 调 devkit/build_release.py 的 --selftest；自身是原生 pytest，无 main()／无非零退出路径",
}


def survey() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    with_st, no_st, callers = {}, {}, {}
    for p in sorted(TESTS.glob("*.py")):
        if p.name == "__init__.py":
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        rel = p.relative_to(ROOT).as_posix()
        if rel in CALLERS_ONLY:
            callers[rel] = src
        elif "--selftest" in src:
            with_st[rel] = src
        else:
            no_st[rel] = src
    return with_st, no_st, callers


def check(with_st: dict[str, str], no_st: dict[str, str], n_with: int,
          n_no: int, callers: dict[str, str] | None = None) -> tuple[list[str], dict]:
    fails: list[str] = []
    callers = callers or {}
    info = {"with": len(with_st), "without": len(no_st), "callers": len(callers)}
    if not with_st or not no_st:
        fails.append(f"扫描面为空（带自证 {len(with_st)}／不带 {len(no_st)}）——0 结果 ≠ 通过")
    if len(with_st) != n_with:
        fails.append(f"带 `--selftest` 的份数 {len(with_st)} ≠ 登记 {n_with}——"
                     f"变少说明有门丢了自证模式，变多则同批上调登记值")
    if len(no_st) != n_no:
        fails.append(f"不带 `--selftest` 的份数 {len(no_st)} ≠ 登记 {n_no}——"
                     f"**新增一份不带自证的测试就要判红**（AGENTS §四.8）")
    for rel, src in sorted(with_st.items()):
        if not FAIL_EXIT.search(src):
            fails.append(f"`{rel}` 有 `--selftest` 却没有非零退出路径——自证只剩打印")
    for rel, why in sorted(CALLERS_ONLY.items()):
        if rel not in callers:
            fails.append(f"登记为「只调用不收旗标」的 `{rel}` 不在盘上——删了就把这条登记一并删掉")
        if not why.strip():
            fails.append(f"只调用登记条目 `{rel}` 没写理由")
    return fails, info


def main() -> int:
    with_st, no_st, callers = survey()
    if "--selftest" in sys.argv:
        fails, info = check(with_st, no_st, WITH_SELFTEST_N, NO_SELFTEST_N, callers)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：带自证 {info['with']} 份／不带 {info['without']} 份／只调用 {info['callers']} 份；逐份都有非零退出路径")
        f1, _ = check(with_st, no_st, WITH_SELFTEST_N + 1, NO_SELFTEST_N, callers)
        ok1 = any("带 `--selftest` 的份数" in x for x in f1)
        f2, _ = check(with_st, no_st, WITH_SELFTEST_N, NO_SELFTEST_N + 1, callers)
        ok2 = any("不带 `--selftest` 的份数" in x for x in f2)
        victim = next(iter(sorted(with_st)))
        fake = dict(with_st)
        fake[victim] = FAIL_EXIT.sub("return 0", fake[victim])
        f3, _ = check(fake, no_st, WITH_SELFTEST_N, NO_SELFTEST_N, callers)
        ok3 = any("非零退出路径" in x for x in f3)
        f4, _ = check({}, {}, WITH_SELFTEST_N, NO_SELFTEST_N, callers)
        ok4 = any("扫描面为空" in x for x in f4)
        print(f"  负例①（带自证份数变多）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（不带自证份数变多）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（拆掉非零退出路径：{victim.split('/')[-1]}）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（扫描面清空）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    if "--deep" in sys.argv:
        print(f"实跑 {len(with_st)} 份 `--selftest`……")
        bad = []
        for rel in sorted(with_st):
            r = subprocess.run([sys.executable, "-X", "utf8", rel, "--selftest"], cwd=str(ROOT),
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                last = (r.stdout or r.stderr).strip().splitlines()[-1:] or [""]
                bad.append(f"{rel}（rc={r.returncode}）：{last[0][:90]}")
        for b in bad:
            print("  ×", b)
        if bad:
            return 1
        print(f"√ {len(with_st)} 份自证全部 rc=0")
        return 0

    fails, info = check(with_st, no_st, WITH_SELFTEST_N, NO_SELFTEST_N, callers)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 负例自证面：带 `--selftest` {info['with']} 份／不带 {info['without']} 份／"
          f"只调用 {info['callers']} 份，"
          f"两份清单都是棘轮（只许把'不带'往外搬）；`--deep` 可实跑")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
