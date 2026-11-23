# -*- utf-8 -*-
"""入口文档与机器口径对账：README／SKILL 里的数，必须与 check.py 的表同值（第六百七十六批）。

`bazi/README.md` 与 `bazi/SKILL.md` 是两种读者的第一入口（贡献者／调用者）。它们都写着读数与入口命令，
而这些数**只能从 `dev_tools/check.py` 的常量反推**，抄一次就多一块没人对的表——AGENTS §六.6 明令
「现在时文案不钉会变数」。本门把能机械对上的三处钉住：

  1. **样本量**：README 评分表的 `n` 必须等于 `check.py` 的 `BASELINE_N`；
  2. **总分**：README 评分表的总分必须等于 `check.py` 的 `BASELINE`（四舍五入到 0.1）；
  3. **入口命令**：文档里出现的 `python <路径>` 与 `--split <名>`，路径必须在盘、split 名必须是
     `BASELINE_N` 的键（防止文档写一个不存在的集合）。

外加两条形态判据：SKILL 里声明的四段入口脚本（`scripts/chart|analyze|narrate|render.py`）必须在盘；
计数非零。

680 批再加一组**行为判据**：SKILL「## 能力」表里列的每个入口，必须 ① 在 `check.py` 的 `required` 清单里
（否则「SKILL 说能调、门不保它」）、② 真能跑 `--help` 且 rc=0、输出里带 `usage`（否则「文档承诺的入口
其实是坏的」）。这组是唯一不看文本、真起子进程的一路。

负例自证（--selftest，只改内存）：① 把 README 的 n 改掉 → 点名样本量不符；② 塞一个不存在的 `--split` →
点名 split 未登记；③ 塞一个不存在的入口路径 → 点名路径不在盘；④ 抹/改小 `shensha` 格；⑤ 改百分比；
⑥ 塞「tune 的 62 例」；⑦ 塞孤立正向「命中率 99%」；⑧ 塞一个在盘但不在 `required` 的入口；⑨ 用非 CLI
文件当入口（`--help` 一定失败）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
CHECK = DISC / "dev_tools" / "check.py"
ENTRY_SCRIPTS = ("scripts/chart.py", "scripts/analyze.py", "scripts/narrate.py", "scripts/render.py")
PY_CMD = re.compile(r"python ([A-Za-z0-9_\-./]+\.py)")
SPLIT = re.compile(r"--split\s+([A-Za-z0-9_]+)")
# 评分格：`dim` **a/b** 或 `dim` a/b，后面可选跟该维百分比（括号里的「≈随机基线」不算）
CELL = re.compile(r"`(\w+)`\s*\*{0,2}\s*(\d+)/(\d+)\*{0,2}\s*(\d+\.\d+)?%?")
# 口径诚实（AGENTS §一.3）：这些词只允许出现在「禁止这么写」的句子里
BANNED = ("预测准确率", "预测率", "命中率", "断事如神", "准确率", "断事如神")
NEGATIONS = ("不", "禁", "非", "别", "切忌", "无", "莫")
CAP_ROW = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+)\|", re.M)


def required_list() -> list[str]:
    text = CHECK.read_text(encoding="utf-8")
    m = re.search(r"required = \[(.*?)\]", text, re.S)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []


def _bootstrap_eval_paths() -> None:
    for sub in ("scripts", "core", "eval"):
        p = str(DISC / sub)
        if p not in sys.path:
            sys.path.insert(0, p)


def _import_evaluate():
    """进程内装载 evaluator（与 CLI 入口 `evaluate.py` 同一组函数，不起 mock）。"""
    _bootstrap_eval_paths()
    import evaluate as E  # noqa: E402
    return E


def _report_text(E, res: dict, external: bool) -> str:
    """复刻 `evaluate.py` main 的报告接线并捕获文本；评分口径不变，只截 stdout。"""
    import contextlib
    import io

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        if external:
            E.print_dim_detail(res)
        else:
            E.report(res)
            E.print_dim_detail(res)
    return buf.getvalue()


def run_live_batch() -> dict:
    """一次装载案例、每例真跑一次引擎，产出 tune／holdout／all／external 四视图。

    旧版为每个 split 各起一个 `evaluate.py` 子进程：`all` 把 tune∪holdout 的
    359 例整批重跑一遍，外加 4 次解释器冷启动与 JSON 全量重装载。本批改为进程内
    直调 evaluator 的同一组函数——`run_ids` 真起 chart→analyze，`run_eval` 真打分，
    引擎与评分口径与 CLI 入口完全一致；不起 mock、不读缓存造绿。
    """
    E = _import_evaluate()
    store = E.load_store()
    cases = {c["id"]: c for c in store.get("cases", [])}
    splits = store.get("splits") or {}
    tune_ids = list(splits.get("tune") or [])
    hold_ids = list(splits.get("holdout") or [])
    all_ids = [c["id"] for c in store.get("cases", [])]

    eng_all = E.run_ids(all_ids, cases_by_id=cases)
    res: dict[str, dict] = {}
    texts: dict[str, str] = {}
    for label, ids in (("tune", tune_ids), ("holdout", hold_ids), ("all", all_ids)):
        r = E.run_eval(eng_all, cases, ids, E.WEIGHTS, E.score_case, E.MODEL, label)
        res[label] = r
        texts[label] = _report_text(E, r, external=False)

    ext = E.load_external_store()
    ecases = {c["id"]: c for c in ext.get("cases", [])}
    eids = list((ext.get("splits") or {}).get("external_holdout") or [])
    eng_ext = E.run_ids(eids, cases_by_id=ecases)
    res["external_holdout"] = E.run_eval(
        eng_ext, ecases, eids, E.WEIGHTS, E.score_case, E.MODEL, "external_holdout")
    texts["external_holdout"] = _report_text(E, res["external_holdout"], external=True)

    errors = [e["id"] for e in eng_all.get("errors", [])] + \
             [e["id"] for e in eng_ext.get("errors", [])]
    return {"res": res, "text": texts, "errors": errors,
            "ids": {"tune": tune_ids, "holdout": hold_ids, "all": all_ids,
                    "external_holdout": eids}}


def eval_ok(batch: dict, split: str, expect_score: float, expect_n: int) -> tuple[bool, str]:
    """真跑结果对账：均分与样本量必须同值（结果来自 `run_live_batch` 的同一批引擎输出）。

    认的仍是 `evaluate.py` 严格模式那一行
    `=== tune [strict] 平均分 = 100.0%  (n=61，…）===`——
    它是「文档说的命令」与「机器真算出来的数」之间唯一的接口。
    """
    res = batch["res"].get(split)
    out = batch["text"].get(split, "")
    if res is None:
        return False, f"`--split {split}` 未产出结果"
    if batch["errors"]:
        return False, f"引擎报错：{', '.join(batch['errors'][:5])}"
    line = next((l for l in out.splitlines() if "平均分" in l), "")
    if not line:
        return False, "输出里没有「平均分」行——格式变了或评测没跑完"
    if f"{expect_score:.1f}%" not in line:
        return False, f"均分与 BASELINE 不符（应为 {expect_score:.1f}%）：{line.strip()[:80]}"
    if f"n={expect_n}" not in line:
        return False, f"样本量与 BASELINE_N 不符（应为 n={expect_n}）：{line.strip()[:80]}"
    return True, line.strip()[:70]


def all_set_ok(out: str, n1: int, n2: int, s1: float, s2: float) -> tuple[bool, str]:
    """`--split all` 必须是 tune ∪ holdout 且**不相交**：n(all) ＝ n(tune) ＋ n(holdout)。

    若某天同一案例被同时登记进两个集合，`all` 的 n 会小于和而 tune／holdout 各自仍是 100.0%——
    那是一次完全静默的漂移，只有这条加法能看见。
    """
    line = next((l for l in out.splitlines() if "平均分" in l), "")
    if not line:
        return False, "`--split all` 输出里没有「平均分」行"
    m = re.search(r"n=(\d+)", line)
    if not m:
        return False, f"`--split all` 那行没有 n=：{line.strip()[:70]}"
    got = int(m.group(1))
    if got != n1 + n2:
        return False, f"n(all)={got} ≠ n(tune)+n(holdout)={n1}+{n2}={n1 + n2}（两集合有重叠或漏例）"
    expect = (s1 * n1 + s2 * n2) / (n1 + n2)
    if f"{expect:.1f}%" not in line:
        return False, f"均分与两集合加权 {expect:.1f}% 不符：{line.strip()[:70]}"
    return True, line.strip()[:70]


def external_ok(out: str) -> tuple[bool, str]:
    """`external_holdout` 是**外部集**：AGENTS §四.3／EVAL-PLAN 明写「只报数、不设门槛」。

    它的实现形态是**打印分维明细但不打印总平均分**。若哪天开始打印总分，说明口径变了——
    那必须同批改文档并声明新旧读数不可比（§四.4），不能静默发生。
    """
    if "平均分" in out:
        line = next(l for l in out.splitlines() if "平均分" in l)
        return False, f"外部集开始打印总平均分了（口径变了，须同批改文档并声明不可比）：{line.strip()[:70]}"
    if "n/a=" not in out:
        return False, "外部集输出里没有任何分维明细（n/a=…）——本器可能没跑到"
    return True, "外部集只报分维、不打印总平均分（与「不计分」口径一致）"


def help_ok(rel: str) -> tuple[bool, str]:
    import subprocess

    p = DISC / rel
    if not p.exists():
        return False, "文件不在盘"
    try:
        r = subprocess.run([sys.executable, str(p), "--help"], cwd=str(DISC),
                           capture_output=True, timeout=60)
    except Exception as e:  # noqa: BLE001
        return False, f"起子进程失败：{e}"
    out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
    if r.returncode != 0:
        return False, f"--help rc={r.returncode}"
    if "usage" not in out.lower():
        return False, "--help 输出里没有 usage"
    return True, out.splitlines()[0][:60] if out.splitlines() else ""


def load_machine() -> tuple[dict, dict, dict]:
    text = CHECK.read_text(encoding="utf-8")
    baseline = {}
    m = re.search(r"BASELINE = \{(.*?)\}", text, re.S)
    for k, v in re.findall(r'"(\w+)":\s*([0-9.]+)', m.group(1)):
        baseline[k] = float(v)
    n = {}
    m2 = re.search(r"BASELINE_N = \{(.*?)\}", text, re.S)
    for k, v in re.findall(r'"(\w+)":\s*(\d+)', m2.group(1)):
        n[k] = int(v)
    dims = {}
    m3 = re.search(r"DIM_HITS = \{(.*?)\n\}", text, re.S)
    for split, body in re.findall(r'"(\w+)":\s*\{(.*?)\}', m3.group(1), re.S):
        dims[split] = {k: int(v) for k, v in re.findall(r'"(\w+)":\s*(\d+)', body)}
    return baseline, n, dims


def check(readme: str, skill: str, baseline: dict, ns: dict,
          dims: dict | None = None, live: bool = True) -> tuple[list[str], dict]:
    fails = []
    info = {"splits": sorted(ns), "n": dict(ns), "score": dict(baseline), "dims": dict(dims or {})}
    if not baseline or not ns:
        fails.append("check.py 里没解析出 BASELINE／BASELINE_N——解析失效，先修解析再谈对账")
        return fails, info
    for split, expect in ns.items():
        # 评分表行形如 `| tune | **100.0%** | 61 |`
        row = re.search(rf"^\|\s*{split}\s*\|(.+)$", readme, re.M)
        if not row:
            fails.append(f"README 评分表里找不到 `{split}` 行")
            continue
        cells = [c.strip() for c in row.group(1).split("|")]
        if not any(str(expect) == c for c in cells):
            fails.append(f"README 的 `{split}` 行 n 与 BASELINE_N 不符（应为 {expect}，行内容：{cells[:3]}）")
        score_expect = f"{baseline[split]:.1f}%"
        if score_expect not in row.group(1):
            fails.append(f"README 的 `{split}` 行总分与 BASELINE 不符（应为 {score_expect}）")
    for doc_name, text in (("README.md", readme), ("SKILL.md", skill)):
        for path in PY_CMD.findall(text):
            if not ((DISC / path).exists() or (ROOT / path).exists()):
                fails.append(f"{doc_name} 里的 `python {path}` 指向不存在的文件")
        for split in SPLIT.findall(text):
            if split not in ns:
                fails.append(f"{doc_name} 里的 `--split {split}` 不是 BASELINE_N 的键（{sorted(ns)}）")
    for p in ENTRY_SCRIPTS:
        if not (DISC / p).exists():
            fails.append(f"SKILL 声明的入口脚本不在盘：{p}")
    # SKILL「## 能力」表：每条入口都要在 check.py 的 required 里，且真能 --help
    info["caps"] = 0
    # 取所有「## 能力」小节（末尾那种后面没有别的 ## 的也要取到，selftest 正是往文件尾塞）
    caps = re.findall(r"^## 能力\s*$(.*?)(?=^## |\Z)", skill, re.M | re.S)
    req = required_list()
    if not caps:
        fails.append("SKILL 里找不到「## 能力」小节——能力表被改名或删掉了")
    else:
        for body in caps:
            for path, desc in CAP_ROW.findall(body):
                if "/" not in path:
                    continue
                info["caps"] += 1
                if path not in req:
                    fails.append(f"SKILL 能力表列的 `{path}` 不在 check.py 的 required 清单里"
                                 f"（文档说能调、门不保它）")
                ok, why = help_ok(path)
                if not ok:
                    fails.append(f"SKILL 能力表列的 `{path}` 跑不起来：{why}")
    if info["caps"] < 4:
        fails.append(f"SKILL 能力表只解析出 {info['caps']} 条入口——解析失效，先修解析")
    if not req:
        fails.append("check.py 里没解析出 required 清单——解析失效")
    # README 声称的两条评测命令：真跑一次，均分与样本量必须同值（live=False 时只由 --selftest 跳过）
    info["live"] = live
    if live:
        batch = run_live_batch()
        if batch["errors"]:
            fails.append(f"评测引擎报错：{', '.join(batch['errors'][:5])}")
        for split, expect in ns.items():
            ok, why = eval_ok(batch, split, baseline[split], expect)
            if not ok:
                fails.append(f"README 声称的 `--split {split}` 真跑不合：{why}")
            else:
                info.setdefault("eval_lines", {})[split] = why
        # 集合结构：all ＝ tune ∪ holdout 且不相交；外部集只报数不设门槛
        ids = batch["ids"]
        overlap = set(ids["tune"]) & set(ids["holdout"])
        if overlap:
            fails.append(f"tune 与 holdout 有重叠案例 {sorted(overlap)[:5]}（两集合必须不相交）")
        elif set(ids["tune"]) | set(ids["holdout"]) != set(ids["all"]):
            fails.append("tune ∪ holdout ≠ all（有漏例或孤例，与 splits 登记不一致）")
        else:
            ok, why = all_set_ok(batch["text"]["all"], ns["tune"], ns["holdout"],
                                  baseline["tune"], baseline["holdout"])
            if not ok:
                fails.append(why)
            else:
                info["all_line"] = why
        ok2, why2 = external_ok(batch["text"]["external_holdout"])
        if not ok2:
            fails.append(why2)
        else:
            info["ext_line"] = why2
    if len(re.findall(r"^\|\s*(?:tune|holdout)\s*\|", readme, re.M)) < 2:
        fails.append("README 评分表不足两行——表格解析失效或已被改写")
    # DIM_HITS 的每个维度都要在对应 split 的评分行里出现，且「满分例数」与 DIM_HITS 同值
    for split, table in (dims or {}).items():
        row = re.search(rf"^\|\s*{split}\s*\|(.+)$", readme, re.M)
        if not row:
            continue
        cell = row.group(1)
        for dim, hits in table.items():
            m = re.search(rf"`{dim}`\s*\*{{0,2}}\s*(\d+)/(\d+)", cell)
            if not m:
                fails.append(f"README 的 `{split}` 行缺维度 `{dim}`（DIM_HITS 在查它，文档没写，"
                             f"读者会以为这维不存在）")
            elif int(m.group(1)) != hits:
                fails.append(f"README 的 `{split}` 行 `{dim}` 满分例数 {m.group(1)} 与 DIM_HITS {hits} 不符")
    info["dim_docs"] = {s: len(tb) for s, tb in (dims or {}).items()}
    # 每格 `a/b` 的算术自洽：a ≤ b ≤ n；若格子里给了该维百分比，必须等于 a/b 的四舍五入
    info["cells"] = 0
    for split, expect in ns.items():
        row = re.search(rf"^\|\s*{split}\s*\|(.+)$", readme, re.M)
        if not row:
            continue
        for dim, a, b, pct in CELL.findall(row.group(1)):
            info["cells"] += 1
            a, b = int(a), int(b)
            if a > b:
                fails.append(f"README 的 `{split}` 行 `{dim}` 满分例数 {a} 大于适用例数 {b}")
            if b > expect:
                fails.append(f"README 的 `{split}` 行 `{dim}` 适用例数 {b} 超过该集合样本量 {expect}")
            if pct and abs(float(pct) - round(a / b * 100, 1)) > 0.05:
                fails.append(f"README 的 `{split}` 行 `{dim}` 写的 {pct}% 与 {a}/{b} 算出的 "
                             f"{round(a / b * 100, 1)}% 不符")
    # 关键读数在两份文档里同值：行内 split 名紧贴「N 例」、且该行不是历史叙述（无「→」「批」）
    info["claims"] = 0
    for doc_name, text in (("README.md", readme), ("SKILL.md", skill)):
        for line in text.splitlines():
            for split, expect in ns.items():
                if split not in line:
                    continue
                other = [s for s in ns if s != split and s in line]
                if other:
                    continue
                m = re.search(rf"{split}\s*(?:的|为|＝|=)?\s*(\d+)\s*例", line)
                if not m or "→" in line or "批" in line:
                    continue
                info["claims"] += 1
                if int(m.group(1)) != expect:
                    fails.append(f"{doc_name} 的「{split} {m.group(1)} 例」与 BASELINE_N 的 {expect} 不符："
                                 f"{line.strip()[:70]}")
    # 口径诚实的机械化（AGENTS §一.3）：入口文档出现「预测准确率／命中率」等词时，必须以否定语境出现。
    # 否定只认两种位置：① 同一条条目（本行或上一行）；② 所属小节标题里写着「禁止／不许」。**不认「8 行内
    # 出现过一次『不』」**——入口文档几乎每 8 行就有个「不」，那样等于永不判红（本批实测，初版正是这样漏的）。
    info["ban_ok"] = 0
    for doc_name, text in (("README.md", readme), ("SKILL.md", skill)):
        lines = text.splitlines()
        for idx, line in enumerate(lines):
            for word in BANNED:
                if word not in line:
                    continue
                near = "\n".join(lines[max(0, idx - 1):idx + 1])
                head = ""
                for j in range(idx, -1, -1):
                    if lines[j].lstrip().startswith("#"):
                        head = lines[j]
                        break
                if any(neg in near for neg in NEGATIONS) or any(k in head for k in ("禁止", "不许", "不得")):
                    info["ban_ok"] += 1
                else:
                    fails.append(f"{doc_name} 出现「{word}」却没有否定语境（AGENTS §一.3 禁止把对齐分说成命中率）："
                                 f"{line.strip()[:70]}")
    return fails, info


def selftest(readme: str, skill: str, baseline: dict, ns: dict, dims: dict) -> int:
    fails, info = check(readme, skill, baseline, ns, dims, live=False)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    r1 = readme.replace(f"| {sorted(ns)[0]} |", f"| {sorted(ns)[0]} |", 1)
    r1 = re.sub(rf"^(\|\s*{sorted(ns)[0]}\s*\|.*?\|)\s*{ns[sorted(ns)[0]]}\s*\|",
                rf"\g<1> {ns[sorted(ns)[0]] - 1} |", readme, count=1, flags=re.M)
    f1, _ = check(r1, skill, baseline, ns, dims, live=False)
    ok1 = any("n 与 BASELINE_N 不符" in x for x in f1)
    f2, _ = check(readme, skill + "\n`python eval/evaluate.py --split __no_such_split`\n", baseline, ns, dims, live=False)
    ok2 = any("不是 BASELINE_N 的键" in x for x in f2)
    fake = "scripts/" + "__no" + "_such_entry.py"   # 拆开写：死链门只认连片的路径串，源码里不该出现整条假路径
    f3, _ = check(readme, skill + "\n`python " + fake + "`\n", baseline, ns, dims, live=False)
    ok3 = any("指向不存在的文件" in x for x in f3)
    r4 = re.sub(r"｜`shensha` 5/5 100\.0%（≈6\.2%）", "", readme, count=1)
    r4 = r4 if "`shensha`" not in r4 else readme.replace("`shensha` 5/5", "`shensha` 4/5", 1)
    f4, _ = check(r4, skill, baseline, ns, dims, live=False)
    ok4 = any(("缺维度 `shensha`" in x) or ("`shensha` 满分例数 4" in x) for x in f4)
    print(f"  正例：split {info['splits']}、n {info['n']}、总分 {info['score']}、评分格 {info['cells']} 个")
    print(f"  负例①（改 README 的 n）判红={bool(f1)}，点名样本量={ok1}")
    print(f"  负例②（塞未登记的 --split）判红={bool(f2)}，点名 split={ok2}")
    print(f"  负例③（塞不存在的入口路径）判红={bool(f3)}，点名路径={ok3}")
    print(f"  负例④（抹掉／改小 README 的 `shensha` 那格）判红={bool(f4)}，点名该维={ok4}")
    # ⑤ 靶子字面量随 README 现行格同步：cong_ge 现为 19/20 95.0%（旧 17/18 94.4%
    # 扩样后已不在盘，旧 replace 是空操作，负例静默失效——本次随现行读数对齐）。
    r5 = readme.replace("**19/20 95.0%**", "**19/20 96.0%**", 1)
    f5, _ = check(r5, skill, baseline, ns, dims, live=False)
    ok5 = any("算出的" in x and "cong_ge" in x for x in f5)
    print(f"  负例⑤（把 `cong_ge` 的 95.0% 改成 96.0%）判红={bool(f5)}，点名百分比={ok5}")
    f6, _ = check(readme, skill + "\n- 本引擎 tune 的 62 例全部满分。\n", baseline, ns, dims, live=False)
    ok6 = any("62 例" in x for x in f6)
    # 孤立的正向说法（前后 8 行内没有否定词）必须判红
    f7, _ = check(readme, skill + "\n\n| 参考 | 说明 |\n|---|---|\n| 综合 | 现实预测命中率 99%，断事如神 |\n", baseline, ns, dims, live=False)
    ok7 = any("没有否定语境" in x for x in f7)
    print(f"  负例⑥（SKILL 塞「tune 的 62 例」）判红={bool(f6)}，点名读数={ok6}")
    print(f"  负例⑦（塞一条孤立的正向「命中率 99%」）判红={bool(f7)}，点名口径={ok7}")
    # ⑧ 在盘但不在 required 里的入口（拿 scripts/pattern.py 试，它是 re-export 壳、本来就不在 required）
    f8, _ = check(readme, skill + "\n\n## 能力\n\n| 命令 | 作用 |\n|---|---|\n| `scripts/pattern.py` | 假能力 |\n", baseline, ns, dims, live=False)
    ok8 = any("不在 check.py 的 required" in x for x in f8)
    # ⑨ 拿非 CLI 文件当入口：--help 必然失败
    ok9, why9 = help_ok("data/verdicts.json")
    print(f"  负例⑧（塞 `scripts/pattern.py` 当能力）判红={bool(f8)}，点名不在册={ok8}")
    print(f"  负例⑨（拿 `data/verdicts.json` 当入口）跑不起来={not ok9}，原因={why9}")
    # ⑩ 活的评测判据本身能不能判红：故意把样本量要成 62（真值 61）
    batch10 = run_live_batch()
    ok10, why10 = eval_ok(batch10, sorted(ns)[0], baseline[sorted(ns)[0]], ns[sorted(ns)[0]] + 1)
    print(f"  负例⑩（把 `{sorted(ns)[0]}` 的样本量要成 {ns[sorted(ns)[0]] + 1}）判红={not ok10}，原因={why10[:60]}")
    ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7 and ok8 and (not ok9) and (not ok10)
    # ⑪ / ⑫ 两条纯内存负例：集合结构与外部集口径（不跑评测，直接喂假输出）
    n_sum = ns[sorted(ns)[0]] + ns[sorted(ns)[1]]
    fake_line = f"=== all [strict] 平均分 = 100.0%  (n={n_sum - 1}，最低 98.1，最高 100.0) ==="
    ok11, why11 = all_set_ok(fake_line, ns[sorted(ns)[0]], ns[sorted(ns)[1]],
                             baseline[sorted(ns)[0]], baseline[sorted(ns)[1]])
    ok12, why12 = external_ok("=== external_holdout 平均分 = 87.5% (n=69) ===")
    print(f"  负例⑪（`all` 的 n 少 1，即两集合有重叠）判红={not ok11}，原因={why11[:60]}")
    print(f"  负例⑫（外部集开始打印总平均分）判红={not ok12}，原因={why12[:60]}")
    ok = ok and (not ok11) and (not ok12)
    print(f"[selftest] {'√ 十二个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    baseline, ns, dims = load_machine()
    readme = (DISC / "README.md").read_text(encoding="utf-8")
    skill = (DISC / "SKILL.md").read_text(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest(readme, skill, baseline, ns, dims)
    fails, info = check(readme, skill, baseline, ns, dims, live=("--no-live" not in sys.argv))
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 入口文档与机器口径一致：{info['splits']} 的 n＝{info['n']}、总分＝{info['score']}；"
          f"文档里的入口命令与 split 全部在盘／在册；能力表 {info['caps']} 条入口全在 required 且能跑 --help")
    if info.get("eval_lines"):
        for split, line in sorted(info["eval_lines"].items()):
            print(f"  真跑 --split {split}：{line}")
    if info.get("all_line"):
        print(f"  真跑 --split all：{info['all_line']}")
    if info.get("ext_line"):
        print(f"  真跑 --split external_holdout：{info['ext_line']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
