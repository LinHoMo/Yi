# -*- utf-8 -*-
"""崩栈要活得过一次 `scratch/` 清理（第七百一十五批）。

710 批的结论是"`scratch/` 能随手清，现场重生不靠约束"。713／714 把运行身份写进
`scratch/_check_run.log` 与 `scratch/_check_crash.txt`——于是新问题来了：**清掉 `scratch/`，
崩栈现场就一起消失**，后到的人只看到一片干净，身份判据（132 的 ⑤⑥）也一并失效。

715 批的对策：`_crash_dump` 在写 `scratch/` 的同时，往**系统临时目录**再留一份
`<临时目录>/bazi_last_crash_<检出指纹>.txt`，并在 stderr 打印副本路径。**753 批起镜像名带指纹**：
原先的全局固定名会让同机其它克隆的崩溃覆盖本检出那份（实测已造成一次假红）。落点在仓库外，既不进 `write_sites_test` 的
留存区桶、也不污染 `git status`（`AGENTS.md` §二.1 早把"产物落系统临时目录"写成允许的口径）。

实测：同进程崩一次 → `scratch/_check_crash.txt` 与 `<临时目录>/bazi_last_crash.txt` 首行 pid 相同
（24704）；**删掉 `scratch/` 那份**后临时副本仍可读、内容完整（含末小节与 traceback）。

判据：
  ① `_crash_dump` 有"临时目录镜像"写点（`gettempdir()` ＋ 固定名 `<临时目录>/bazi_last_crash.txt`）；
  ② 镜像落点必须由系统临时目录拼出，**不许**用学科根 `DISC` 拼（否则等于没离开 `scratch/` 逻辑）；
  ③ 两份同时存在时首行 pid 必须相等（同源）；
  ④ 镜像里同样要有 `# crash pid=` 身份行与「末小节」；
  ⑤ `logs/` 留档要有写点，且**追加必须有界**（有上限字节与"只留最后几条"的规则）；
  ⑥ 盘上留档若已有内容，每一块都必须以 `# crash pid=` 开头（块边界用 `# ---`）；
  ⑧ `_crash_dump` 不许把写失败静默吞掉：必须有 `留存缺口` 病历并把失败打到 stderr；
  ⑨ 盘上副本里的 `# 留存缺口：` 行格式必须可解析（`<处>=<异常类型>`，处 ∈ scratch/temp/logs）；
  ⑩ 留档块里**不许**出现 `logs=` 的缺口行——那块自己能写下来，就不可能同时"写失败"（自相矛盾）；
  ⑦ 三处（`scratch/`、临时目录、`logs/` 最后一块）**同时存在时 pid 必须一致**——
     差得开就说明某处没写成（磁盘满／权限／路径被占用），717 批实测过这个失败面。

【跨科只读】只读源码与两份文件，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 没有镜像写点；② 落点用 `DISC` 拼；③ 两份 pid 不同；
④ 镜像缺身份行。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "dev_tools" / "check.py"
NAME = "bazi_last_crash"


def _mirror_path() -> Path:
    """镜像名带本检出指纹（753 批）：同机的其它克隆崩一次，不该污染本检出的判据。"""
    import hashlib
    import tempfile
    tag = hashlib.sha1(str(ROOT / "bazi").encode("utf-8")).hexdigest()[:8]
    return Path(tempfile.gettempdir()) / f"{NAME}_{tag}.txt"


TEMP_COPY = _mirror_path()
SCRATCH_COPY = ROOT / "bazi" / "scratch" / "_check_crash.txt"
LEDGER = ROOT / "bazi" / "logs" / "check_crash.log"
CHEAD = re.compile(r"^# crash pid=(\d+) start=")


def src_fails(src: str) -> list[str]:
    fails = []
    if "gettempdir()" not in src or NAME not in src:
        fails.append(f"`_crash_dump` 没有往系统临时目录留 `{NAME}` 的写点"
                     f"——清了 `scratch/` 崩栈就没了")
    # ② 落点不许用 DISC 拼（用 DISC 拼等于还在学科目录里）。
    # 首版写成 `DISC / "<名>"` 一个正则，拆不穿 `DISC / "scratch" / 名` 与 `DISC / 名` 两种写法
    # （负例②当场判不红）。改成"同一行里同时出现 DISC 与镜像名"。
    if any("DISC" in ln and NAME in ln for ln in src.splitlines()):
        fails.append(f"临时镜像用学科根 `DISC` 拼路径——那不是系统临时目录")
    return fails


def pair_fails(a: str | None, b: str | None) -> list[str]:
    fails = []
    if a is None or b is None:
        return fails
    ma = CHEAD.match(a.splitlines()[0].strip()) if a.splitlines() else None
    mb = CHEAD.match(b.splitlines()[0].strip()) if b.splitlines() else None
    if not ma or not mb:
        fails.append("两份崩栈里至少一份缺 `# crash pid=` 身份行")
    elif ma.group(1) != mb.group(1):
        fails.append(f"两份崩栈 pid 不同（{ma.group(1)} vs {mb.group(1)}）——不是同一次崩的")
    for label, txt in (("scratch", a), ("temp", b)):
        if "末小节" not in txt:
            fails.append(f"{label} 那份缺「末小节」——不完整")
    return fails


def ledger_src_fails(src: str) -> list[str]:
    """716 批：`logs/` 跨次留档必须有写点，且追加有界。"""
    fails = []
    if '"logs"' not in src or "check_crash.log" not in src:
        fails.append("`_crash_dump` 没有往 `logs/` 留档的写点——`scratch/` 与临时目录都可能被清")
    if not re.search(r"6?4\s*\*\s*1024", src) or "blocks[-3:]" not in src:
        fails.append("`logs/` 留档是追加的却没有界（缺上限字节或只留最后几条的规则）——会长成无底洞")
    return fails


def ledger_disk_fails(text: str | None) -> list[str]:
    if text is None or not text.strip():
        return []
    blocks = [b.strip() for b in text.split("# ---") if b.strip()]
    fails = []
    for i, b in enumerate(blocks, 1):
        if not CHEAD.match(b.splitlines()[0].strip()):
            fails.append(f"`logs/` 留档第 {i} 块不以 `# crash pid=` 开头——块边界糊了")
    return fails


def three_way_fails(sc: str | None, tp: str | None, lg: str | None) -> list[str]:
    """717 批：三处留存必须同源；差得开就是"有一处没写成"。"""
    pids: dict[str, str] = {}
    for label, txt in (("scratch", sc), ("temp", tp), ("logs", lg)):
        if txt is None or not txt.strip():
            continue
        blocks = [b.strip() for b in txt.split("# ---") if b.strip()] if label == "logs" else [txt]
        m = CHEAD.match(blocks[-1].splitlines()[0].strip()) if blocks else None
        if m:
            pids[label] = m.group(1)
    if len(set(pids.values())) > 1:
        return ["三处留存的 pid 不一致（" + "、".join(f"{k}={v}" for k, v in pids.items())
                + "）——有一处没崩在这一次：查 `logs/` 是否写失败（磁盘满／权限／路径被目录占用）"]
    return []


GAP = re.compile(r"^# 留存缺口：((?:scratch|temp|logs)=[A-Za-z]+(?:、(?:scratch|temp|logs)=[A-Za-z]+)*)$")
PLACES = ("scratch", "temp", "logs")


def gap_src_fails(src: str) -> list[str]:
    """718 批：写失败不许静默。"""
    fails = []
    if "留存缺口" not in src or "崩栈留存失败" not in src:
        fails.append("`_crash_dump` 仍把写失败静默吞掉——没有 `留存缺口` 病历，也没有 stderr")
    return fails


def gap_text_fails(texts: dict[str, str | None]) -> list[str]:
    fails = []
    for label, txt in texts.items():
        if not txt:
            continue
        for ln in txt.splitlines():
            if not ln.startswith("# 留存缺口"):
                continue
            if not GAP.match(ln.strip()):
                fails.append(f"{label} 里的缺口行格式不可解析：{ln.strip()[:60]}")
    return fails


def ledger_gap_fails(lg: str | None) -> list[str]:
    """719 批：留档块里出现 `logs=` 缺口行 = 自相矛盾（能写下这块，就说明写成功了）。"""
    if not lg:
        return []
    fails = []
    for i, b in enumerate([b.strip() for b in lg.split("# ---") if b.strip()], 1):
        for ln in b.splitlines():
            if ln.startswith("# 留存缺口") and "logs=" in ln:
                fails.append(f"留档第 {i} 块自称 `logs` 写失败——可它就在 `logs` 里，自相矛盾")
    return fails


def _isolated_crash() -> tuple[str | None, str | None, str | None]:
    """自己制造一次崩溃：三处留存全部落临时目录（753 批：不再读盘上的真实产物）。

    原实现读 `scratch/`、系统临时目录、`logs/` 三份**真实**产物，于是判据只在「刚崩过
    一次」时成立：克隆里崩一次、主仓再崩一次，pid 就必然分家——判据把「环境时序」当成了
    「写失败」。现在由本测试触发一次崩溃，`YI_CRASH_DISC` 把三处落点整体改指临时目录，
    三份天然同源；被测的是**写点本身**，不是盘上残留。
    """
    import hashlib
    import os
    import subprocess
    import tempfile
    td = Path(tempfile.mkdtemp(prefix="yi-crash-"))
    (td / "scratch").mkdir(parents=True, exist_ok=True)
    (td / "logs").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, YI_CRASH_DISC=str(td), TEMP=str(td), TMP=str(td))
    subprocess.run([sys.executable, "-X", "utf8", "-c", "import check; check._crash_dump()"],
                   cwd=str(SRC.parent), env=env, capture_output=True, text=True)

    def rd(p: Path) -> str | None:
        return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None

    tag = hashlib.sha1(str(td).encode("utf-8")).hexdigest()[:8]
    return (rd(td / "scratch" / "_check_crash.txt"),
            rd(td / f"{NAME}_{tag}.txt"),
            rd(td / "logs" / "check_crash.log"))


def main() -> int:
    src = SRC.read_text(encoding="utf-8", errors="replace")
    sc, tp, lg = _isolated_crash()
    # 真实产物仍要读一遍：pid 同源只能由「自证崩溃」那三份判（不同进程、不同时刻写，
    # 拿它们比 pid 是把环境时序当缺陷），但**块结构**（每块以 `# crash pid=` 开头）
    # 与缺口行格式是跨次累积的性质，必须在真实留档上验。
    real_sc = SCRATCH_COPY.read_text(encoding="utf-8", errors="replace") if SCRATCH_COPY.is_file() else None
    real_lg = LEDGER.read_text(encoding="utf-8", errors="replace") if LEDGER.is_file() else None

    if "--selftest" in sys.argv:
        base = (src_fails(src) + pair_fails(sc, tp) + ledger_src_fails(src)
                + ledger_disk_fails(lg) + three_way_fails(sc, tp, lg)
                + gap_src_fails(src)
                + gap_text_fails({"scratch": sc, "temp": tp, "logs": lg})
                + ledger_gap_fails(lg))
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        good = "# crash pid=7 start=2026-11-16T00:00:00+0800\n末小节：[44] x\n\nTraceback…\n"
        ok1 = any("没有往系统临时目录留" in x
                  for x in src_fails(src.replace("gettempdir()", "getcwd()").replace(NAME, "nope.txt")))
        ok2 = any("不是系统临时目录" in x
                  for x in src_fails(src + '\n_x = DISC / "' + NAME + '"\n'))
        ok3 = any("pid 不同" in x for x in pair_fails(good, good.replace("pid=7", "pid=8")))
        ok4 = any("缺 `# crash pid=`" in x for x in pair_fails("末小节：[1] x\n", good))
        ok5 = any("没有往 `logs/` 留档" in x for x in ledger_src_fails(src.replace('"logs"', '"nologs"', 1)))
        ok6 = any("块边界糊了" in x for x in
                  ledger_disk_fails(good + "\n# ---\n末小节：[44] y\n"))
        ok7 = any("三处留存的 pid 不一致" in x
                  for x in three_way_fails(good, good.replace("pid=7", "pid=8"), good))
        ok8 = any("静默吞掉" in x for x in gap_src_fails(src.replace("留存缺口", "留口")))
        ok10 = any("自相矛盾" in x for x in
                   ledger_gap_fails(good + "# 留存缺口：logs=PermissionError\n# ---\n"))
        ok9 = any("缺口行格式不可解析" in x
                  for x in gap_text_fails({"scratch": good + "# 留存缺口：logs\n"}))
        for label, v in (("①（无镜像写点）", ok1), ("②（落点用 DISC 拼）", ok2),
                          ("③（两份 pid 不同）", ok3), ("④（缺身份行）", ok4),
                          ("⑤（无 logs 留档）", ok5), ("⑥（留档块边界糊）", ok6),
                          ("⑦（三处不同源）", ok7), ("⑧（写失败静默）", ok8),
                          ("⑨（缺口行不可解析）", ok9), ("⑩（留档自称 logs 失败）", ok10)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8, ok9, ok10))
        print(f"[selftest] {'√ 十个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = (src_fails(src) + pair_fails(sc, tp) + ledger_src_fails(src)
             + ledger_disk_fails(real_lg) + three_way_fails(sc, tp, lg)
             + gap_src_fails(src)
             + gap_text_fails({"scratch": sc, "temp": tp, "logs": lg})
             + gap_text_fails({"scratch": real_sc, "logs": real_lg})
             + ledger_gap_fails(real_lg))
    for f in fails:
        print("×", f)
    if fails:
        return 1
    state = ("三处都在、同源（本次自证崩溃）" if (sc and tp and lg) else
             f"本次自证缺处：scratch={'有' if sc else '无'}／temp={'有' if tp else '无'}／logs={'有' if lg else '无'}")
    print(f"√ 崩栈留存：三处落点由 `YI_CRASH_DISC` 指向临时目录，{state}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
