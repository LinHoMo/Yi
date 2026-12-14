# -*- utf-8 -*-
"""两科的负例自证分工（第七百零一批）。

700 批把八字侧 36 份 `--selftest` 全跑了一遍（抓到 3 份红）。本批把同一把尺子量到六爻侧，结果
**两科的自证策略根本不同**：

| 侧 | `dev_tools/*.py` 带 `--selftest` | `tests/*.py` 带 `--selftest` |
|---|---|---|
| 八字 | 35／59 | 36／118 |
| 六爻 | 69／93 | **0／8** |

六爻的测试是原生 pytest 风格（CI 里 `pytest -q` 跑），负例自证承载在 `dev_tools/` 的 69 份门里；
八字反过来，`tests/` 每份自带 `--selftest`，`dev_tools/` 也有 35 份。**这不是谁落后**，是两条路线；
但此前没有任何地方把这张表写下来，于是"六爻 tests 一份自证都没有"这件事看起来像遗漏。

**910 批变化**：六爻 `tests/` 新增 `chlog_window_test.py`（CHANGELOG 滑窗门），它自带 `--selftest`，
于是六爻 tests 的自证面由 0 变 1。上表是 700 批的实测快照（不改写历史）。

判据：
  ① 每科 `dev_tools` 的自证份数 **不得低于登记下限**（只许增——增了不用改登记，减了才红）；
  ② 每科 `tests` 的自证份数 **必须等于登记值**（测试数少、变动慢，精确钉）
  ③ 某科"自证面为 0"必须登记过理由（910 批起四个面都非零，登记表为空是刻意的）；
  ④ 四个扫描面都非零。

【跨科只读】本门读 `liuyao/**/*.py` 的源码文本做静态统计，不执行、不写其目录。

负例自证（`--selftest`，只改内存）：① 把某科 dev_tools 下限抬高；② 把某科 tests 数报错；
③ 清掉"0 已登记理由"；④ 扫描面清空。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]

FLOOR_DEV = {"bazi": 33, "liuyao": 67}     # 只许增（702 批按"真注册"口径重算）
EXACT_TESTS = {"bazi": 80, "liuyao": 3}      # 2026-12-14：六爻新增 doc_topic_index／
                                             # references_index 两份自带 --selftest 的门
ZERO_OK: dict[tuple[str, str], str] = {}     # 910 批起四个面都非零，不再有「0 的理由」

# 702 批：字面量出现但**自己不注册**的 --selftest —— 它们只是调用别的脚本。登记后不再虚计。
CALLERS_ONLY = {
    "bazi/dev_tools/check.py": "门的总调度：把 `--selftest` 传给各子门去跑，自身只收 --raise／--fast",
    "bazi/dev_tools/check_feedback.py": "同样只是转调 `feedback_store.py` 的自证，自己不收旗标",
    "liuyao/dev_tools/check.py": "六爻门的总调度，自身不收 --selftest",
    "liuyao/dev_tools/static_enhancement_guard.py": "把 --selftest 传给别的脚本",
}
REG = re.compile(r'add_argument\(\s*"--selftest|"--selftest"\s+in\s+sys\.argv|'
                 r'"--selftest"\s*==\s*|sys\.argv\.count\("--selftest"\)')


VANISHED: list[str] = []   # 740 批：读取时已消失的件（只报 NOTE，不判红）


def survey(disc: str) -> dict[str, int]:
    out = {}
    for part in ("dev_tools", "tests"):
        d = ROOT / disc / part
        if not d.is_dir():
            out[part] = 0
            continue
        n = 0
        for p in d.glob("*.py"):
            if p.name == "__init__.py":
                continue
            # 740 批：扫的是 tests/ 目录，正是自检夹具的建删窗口；读不到就跳过并留痕。
            try:
                src = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                VANISHED.append(p.name)
                continue
            # 702 批：只认"自己注册"了这个旗标；调用别人的（见 CALLERS_ONLY）不算
            if REG.search(src):
                n += 1
        out[part] = n
    return out


def check(faces: dict[str, dict[str, int]], floor_dev: dict[str, int],
          exact_tests: dict[str, int], zero_ok: dict[tuple[str, str], str],
          callers_only: dict[str, str] | None = None) -> tuple[list[str], dict]:
    fails: list[str] = []
    callers_only = CALLERS_ONLY if callers_only is None else callers_only
    if not faces or sum(sum(v.values()) for v in faces.values()) == 0:
        fails.append("四个扫描面全空——0 结果 ≠ 通过（先排除路径解析错）")
    for disc, parts in sorted(faces.items()):
        if "dev_tools" not in parts or "tests" not in parts:
            fails.append(f"`{disc}` 缺一侧扫描面（dev_tools {parts.get('dev_tools')}／tests {parts.get('tests')}）")
            continue
        if parts["dev_tools"] < floor_dev.get(disc, 0):
            fails.append(f"`{disc}/dev_tools` 带自证 {parts['dev_tools']} 份，跌破下限 {floor_dev.get(disc)}"
                         f"——门丢了自证模式")
        want = exact_tests.get(disc)
        if want is not None and parts["tests"] != want:
            fails.append(f"`{disc}/tests` 带自证 {parts['tests']} 份 ≠ 登记 {want}"
                         f"——新增/删除自证都要同批改登记值")
        for part in ("dev_tools", "tests"):
            if parts[part] == 0 and (disc, part) not in zero_ok:
                fails.append(f"`{disc}/{part}` 一份自证都没有，且没登记理由——"
                             f"要么补，要么把'为什么不需要'写进登记表")
    for rel, why in sorted(callers_only.items()):
        p = ROOT / rel
        if not p.is_file():
            fails.append(f"登记为「只调用不收旗标」的 `{rel}` 不在盘——删了就把这条登记一并删掉")
            continue
        if REG.search(p.read_text(encoding="utf-8", errors="replace")):
            fails.append(f"`{rel}` 现在**自己注册**了 `--selftest`——它不再是「只调用」，"
                         f"同批上调对应科的 `FLOOR_DEV` 并从 `CALLERS_ONLY` 移除")
    return fails, {"faces": faces}


def main() -> int:
    faces = {disc: survey(disc) for disc in ("bazi", "liuyao")}
    if "--selftest" in sys.argv:
        fails, info = check(faces, FLOOR_DEV, EXACT_TESTS, ZERO_OK)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print("  正例：" + "｜".join(f"{d} dev_tools {p['dev_tools']}／tests {p['tests']}"
                                    for d, p in faces.items()))
        f1, _ = check(faces, {"bazi": FLOOR_DEV["bazi"] + 1, "liuyao": FLOOR_DEV["liuyao"]},
                      EXACT_TESTS, ZERO_OK)
        ok1 = any("跌破下限" in x for x in f1)
        bad_exact = dict(EXACT_TESTS, liuyao=2)
        f2, _ = check(faces, FLOOR_DEV, bad_exact, ZERO_OK)
        ok2 = any("≠ 登记" in x for x in f2)
        zeroed = {"bazi": dict(faces["bazi"]), "liuyao": dict(faces["liuyao"], tests=0)}
        f3, _ = check(zeroed, FLOOR_DEV, EXACT_TESTS, {})
        ok3 = any("一份自证都没有" in x for x in f3)
        empty = {"bazi": {"dev_tools": 0, "tests": 0}, "liuyao": {"dev_tools": 0, "tests": 0}}
        f4, _ = check(empty, FLOOR_DEV, EXACT_TESTS, ZERO_OK)
        ok4 = any("四个扫描面全空" in x for x in f4) and any("一份自证都没有" in x for x in f4)
        print(f"  负例①（下限抬高）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（tests 数报错）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（清掉'0 的理由'）判红={bool(f3)}，点名={ok3}")
        # 负例⑤：把一个"只调用"的文件改判成"自己注册"（假装它现在也有自证了）
        f5, _ = check(faces, FLOOR_DEV, EXACT_TESTS, ZERO_OK,
                      {"bazi/tests/" + "selftest_two_disc_test.py": "负例：本门其实注册了 --selftest"})
        ok5 = any("现在**自己注册**了 `--selftest`" in x for x in f5)
        print(f"  负例④（扫描面全空）判红={bool(f4)}，点名={ok4}")
        print(f"  负例⑤（把'只调用'的字面量说成自证）判红={bool(f5)}，点名={ok5}")
        ok = ok1 and ok2 and ok3 and ok4 and ok5
        print(f"[selftest] {'√ 五个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, _ = check(faces, FLOOR_DEV, EXACT_TESTS, ZERO_OK)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 两科自证面：八字 dev_tools {faces['bazi']['dev_tools']}／tests {faces['bazi']['tests']}；"
          f"六爻 dev_tools {faces['liuyao']['dev_tools']}／tests {faces['liuyao']['tests']}"
          f"（六爻 tests 原为 0，910 批随 CHANGELOG 滑窗门变 1）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
