#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""warnings 码表 + 版本血缘门（两科共享）。

判据：
  ① 码表 `data/rules/warnings.json`：code 唯一；severity ∈ info/notice/caution；
     meaning／source 非空；meaning 不得含吉凶断语词（吉／凶／必／一定／注定／必定／肯定）。
  ② 实跑夹具：analyze 顶层 `warnings` 为数组（无告警给 `[]`）；每元素四字段
     code／severity／message／evidence，code 在注册表内、severity 与注册一致；
     `rule_set_version` 形如 `<科>.rules@<12hex>`；`lineage` 三键齐备，
     `lineage.rule_set_version` 与顶层同值；版本取不到（`unknown:`）时须随附对应告警码。
  ③ chart 段不加这三键（避免 chart 面扩张）。
  ④ 稳定性：同一输入两次 analyze，`warnings`／`rule_set_version`／`lineage` 逐字节相同。

`--selftest`：内存注入 9 类负例各须判红；合规正例放行。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
DISC = ROOT.name
REG_PATH = ROOT / "data" / "rules" / "warnings.json"
SEVERITIES = {"info", "notice", "caution"}
FORBIDDEN_MEANING_WORDS = ("吉", "凶", "必", "一定", "注定", "必定", "肯定")
RULE_VERSION_RE = re.compile(r"^%s\.rules@[0-9a-f]{12}$" % re.escape(DISC))
SOURCES_VERSION_RE = re.compile(r"^%s\.sources@[0-9a-f]{12}$" % re.escape(DISC))

# 夹具 CLI 入参（与契约门／账台探针同族；只跑 chart→analyze 两条 CLI）
CHART_ARGS = {
    "bazi": ["--datetime", "1990-06-15 10:00", "--gender", "男"],
    "liuyao": ["--mode", "manual", "--yao", "7,8,9,7,6,8", "--question", "占病"],
}[DISC]


def load_registry() -> dict:
    return json.loads(REG_PATH.read_text(encoding="utf-8"))


def registry_problems(reg: dict) -> list[str]:
    """码表静态判据。"""
    probs: list[str] = []
    entries = reg.get("codes")
    if not isinstance(entries, list) or not entries:
        return ["码表 `codes` 为空或非数组"]
    seen: set[str] = set()
    for e in entries:
        if not isinstance(e, dict):
            probs.append("码表条目须为对象")
            continue
        code = e.get("code")
        if not isinstance(code, str) or not code.strip():
            probs.append("条目缺 code")
            continue
        if code in seen:
            probs.append(f"告警码重复：{code}")
        seen.add(code)
        sev = e.get("severity")
        if sev not in SEVERITIES:
            probs.append(f"{code} severity 非法：{sev!r}（取值域 {sorted(SEVERITIES)}）")
        for field in ("meaning", "source"):
            if not isinstance(e.get(field), str) or not e[field].strip():
                probs.append(f"{code} 缺 {field}")
        meaning = e.get("meaning") or ""
        hit = [w for w in FORBIDDEN_MEANING_WORDS if w in meaning]
        if hit:
            probs.append(f"{code} meaning 含断语词 {hit}（severity 是表述强度，非吉凶断语）")
    return probs


def output_problems(doc: dict, reg: dict) -> list[str]:
    """analyze 产物元数据面判据。"""
    probs: list[str] = []
    codes = {e.get("code"): e for e in reg.get("codes") if isinstance(e, dict)}
    warns = doc.get("warnings")
    if not isinstance(warns, list):
        probs.append("顶层 `warnings` 须为数组（无告警给 `[]`，不得缺键或给 null）")
        warns = []
    for i, w in enumerate(warns):
        where = f"warnings[{i}]"
        if not isinstance(w, dict):
            probs.append(f"{where} 须为对象")
            continue
        for field in ("code", "severity", "message", "evidence"):
            if field not in w:
                probs.append(f"{where} 缺字段 {field}")
        code = w.get("code")
        if code not in codes:
            probs.append(f"{where} 未注册告警码：{code!r}（须先登记 warnings.json）")
        else:
            if w.get("severity") != codes[code]["severity"]:
                probs.append(f"{where} severity 与注册不符：{code}")
        if not isinstance(w.get("message"), str) or not w["message"].strip():
            probs.append(f"{where} message 须为非空字符串")
        ev = w.get("evidence")
        if ev is not None and not isinstance(ev, str):
            probs.append(f"{where} evidence 须为字符串或 null")

    rsv = doc.get("rule_set_version")
    if not isinstance(rsv, str) or not RULE_VERSION_RE.match(rsv or ""):
        probs.append("rule_set_version 格式非法：%r（应为 <%s>.rules@<12hex>）" % (rsv, DISC))

    lin = doc.get("lineage")
    if not isinstance(lin, dict):
        probs.append("`lineage` 须为对象")
        return probs
    for k in ("engine_revision", "rule_set_version", "sources_revision"):
        if k not in lin:
            probs.append(f"lineage 缺键 {k}")
    if lin.get("rule_set_version") != rsv:
        probs.append("lineage.rule_set_version 与顶层 rule_set_version 不一致")
    unknown_pairs = (("engine_revision", "ENGINE_REVISION_UNKNOWN"),
                      ("sources_revision", "SOURCES_REVISION_UNKNOWN"))
    for key, warn_code in unknown_pairs:
        v = lin.get(key)
        if not isinstance(v, str) or not v:
            probs.append(f"lineage.{key} 空或类型非法")
        elif v.startswith("unknown:"):
            if not any(isinstance(x, dict) and x.get("code") == warn_code for x in warns):
                probs.append(f"lineage.{key} 记为 unknown 但未发 {warn_code} 告警")
    sr = lin.get("sources_revision")
    if isinstance(sr, str) and not sr.startswith("unknown:") and not SOURCES_VERSION_RE.match(sr):
        probs.append("lineage.sources_revision 格式非法：%r" % sr)
    return probs


def chart_problems(chart_doc: dict) -> list[str]:
    """chart 段不得挂元数据三键。"""
    return [f"chart 段不得含顶层键 {k}"
            for k in ("warnings", "rule_set_version", "lineage") if k in chart_doc]


def determinism_problems(a: dict, b: dict) -> list[str]:
    probs: list[str] = []
    for k in ("warnings", "rule_set_version", "lineage"):
        if json.dumps(a.get(k), sort_keys=True, ensure_ascii=False) != \
                json.dumps(b.get(k), sort_keys=True, ensure_ascii=False):
            probs.append(f"两次运行 {k} 不一致（版本血缘须可复现）")
    return probs


def _run_cli(argv: list[str], cwd: Path) -> tuple[int, str]:
    proc = subprocess.run([sys.executable, "-X", "utf8", *argv], cwd=str(cwd),
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, (proc.stderr or proc.stdout).strip()


def real_run() -> list[str]:
    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="yi-808-") as td:
        cp = str(Path(td) / "chart.json")
        ap1 = str(Path(td) / "analyze1.json")
        ap2 = str(Path(td) / "analyze2.json")
        rc, err = _run_cli(["scripts/chart.py", *CHART_ARGS, "-o", cp], ROOT)
        if rc != 0:
            return [f"chart 夹具未跑通 rc={rc}：{err[:120]}"]
        chart_doc = json.loads(Path(cp).read_text(encoding="utf-8"))
        problems.extend(chart_problems(chart_doc))
        for ap in (ap1, ap2):
            rc, err = _run_cli(["scripts/analyze.py", cp, "-o", ap], ROOT)
            if rc != 0:
                return [f"analyze 夹具未跑通 rc={rc}：{err[:120]}"]
        reg = load_registry()
        doc1 = json.loads(Path(ap1).read_text(encoding="utf-8"))
        doc2 = json.loads(Path(ap2).read_text(encoding="utf-8"))
        problems.extend(registry_problems(reg))
        problems.extend(output_problems(doc1, reg))
        problems.extend(determinism_problems(doc1, doc2))
    return problems


def _valid_registry() -> dict:
    return {"codes": [
        {"code": "XIANG_LAYER_SKIPPED", "severity": "notice",
         "meaning": "象层装配异常被跳过。", "source": "analyze 象层分支"},
        {"code": "ENGINE_REVISION_UNKNOWN", "severity": "notice",
         "meaning": "引擎版本取不到。", "source": "lineage.engine_revision"},
        {"code": "SOURCES_REVISION_UNKNOWN", "severity": "notice",
         "meaning": "来源清单哈希取不到。", "source": "lineage.sources_revision"},
    ]}


def _valid_doc() -> dict:
    return {
        "warnings": [],
        "rule_set_version": "%s.rules@0123456789ab" % DISC,
        "lineage": {"engine_revision": "abc1234",
                    "rule_set_version": "%s.rules@0123456789ab" % DISC,
                    "sources_revision": "%s.sources@0123456789ab" % DISC},
    }


def selftest() -> int:
    problems: list[str] = []
    reg = _valid_registry()
    good_doc = _valid_doc()

    if registry_problems(reg):
        problems.append("自证失败：合规码表被误判")
    if output_problems(good_doc, reg):
        problems.append("自证失败：合规元数据面被误判")

    # 负例 1：重复 code
    dup = {"codes": [reg["codes"][0], dict(reg["codes"][0])]}
    if not registry_problems(dup):
        problems.append("自证失败：重复告警码没被抓到")

    # 负例 2：severity 越域
    bad_sev = {"codes": [dict(reg["codes"][0], severity="fatal")]}
    if not registry_problems(bad_sev):
        problems.append("自证失败：severity 越域没被抓到")

    # 负例 3：未注册码被抛出
    rogue = dict(good_doc, warnings=[{"code": "NO_SUCH_CODE", "severity": "notice",
                                       "message": "野码", "evidence": None}])
    if not output_problems(rogue, reg):
        problems.append("自证失败：未注册告警码没被抓到")

    # 负例 4：条目缺 source
    no_src = {"codes": [dict(reg["codes"][0], source="")]}
    if not registry_problems(no_src):
        problems.append("自证失败：缺 source 条目没被抓到")

    # 负例 5：lineage 缺键
    no_lin_key = dict(good_doc, lineage={"engine_revision": "abc1234"})
    if not output_problems(no_lin_key, reg):
        problems.append("自证失败：lineage 缺键没被抓到")

    # 负例 6：rule_set_version 格式非法
    bad_rsv = dict(good_doc, rule_set_version="rules@xyz",
                   lineage=dict(good_doc["lineage"], rule_set_version="rules@xyz"))
    if not output_problems(bad_rsv, reg):
        problems.append("自证失败：rule_set_version 格式非法没被抓到")

    # 负例 7：两次运行元数据不一致
    other = dict(good_doc, rule_set_version="%s.rules@ffffffffffff" % DISC)
    other["lineage"] = dict(good_doc["lineage"], rule_set_version=other["rule_set_version"])
    if not determinism_problems(good_doc, other):
        problems.append("自证失败：两次运行不一致没被抓到")

    # 负例 8：meaning 含断语词
    bad_word = {"codes": [dict(reg["codes"][0], meaning="此事注定为吉。")]}
    if not registry_problems(bad_word):
        problems.append("自证失败：meaning 断语词没被抓到")

    # 负例 9：chart 段偷挂 lineage
    if not chart_problems({"lineage": good_doc["lineage"]}):
        problems.append("自证失败：chart 段偷挂元数据键没被抓到")

    if problems:
        print("FAIL：负例自证未通过")
        for p in problems:
            print("  " + p)
        return 1
    print("selftest：9 类负例（重复码／severity 越域／野码／缺 source／lineage 缺键／"
          "版本格式非法／运行不一致／断语词／chart 偷挂）全部抓到；合规输入放行")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="warnings 码表 + 版本血缘门")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    args = ap.parse_args()
    if args.selftest:
        st = selftest()
        if st != 0:
            return st

    problems = real_run()
    print(f"warnings/lineage 门：码表 {len(load_registry().get('codes', []))} 条；"
          f"夹具 chart→analyze 两次运行")
    if problems:
        print(f"FAIL：{len(problems)} 项")
        for p in problems:
            print("  " + p)
        return 1
    print("校验不过项: 无（码表合法、元数据面齐备、chart 未扩面、两次运行一致）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
