"""六爻开发证据复验。复用发行器的底本与执行摘要，不写正式审定。"""
from __future__ import annotations

import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path

SUBJECT = Path(__file__).resolve().parent.parent
ROOT = SUBJECT.parent
TABLE = Path(__file__).with_name("rule_evidence.json")
sys.path.insert(0, str(ROOT / "devkit"))
import release_candidate as rc  # noqa: E402

RULES = set("""
yongshen_hua_tui jintui_shen yingqi_rules chuxing_shi_dong_fenghe xunkong_zhenjia
dufa_dujing andong hex_liuhe hex_liuchong liuchong_bian_liuhe tianqi_zhan_yu tianqi_zhan_qing
""".split())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def binding(row, sources):
    refs = row["refs"]
    require(refs and len(refs) == len(set(refs)), "书证重复或缺失")
    evidence = [sources[k] for k in refs]
    for item in evidence:
        require(len(item["quote"].strip()) >= 6, "引文过短")
    return rc.digest({
        "record": {k: v for k, v in row.items() if k != "binding_sha256"},
        "source": rc.source_digest("liuyao", evidence),
        "execution": rc.implementation_digest("liuyao", row["files"]),
    })


def check(path):
    data = rc.read(path)
    rows, sources = data["rules"], data["sources"]
    require(data["revision"] == "372e23f9967555fd9e9282cff9729d50efdc96be", "基点不符")
    require(len(rows) == len(RULES) and {r["rule_id"] for r in rows} ==
            {"liuyao." + k for k in RULES}, "范围缺失或规则重复")
    registry = rc.read(SUBJECT / "data/rules/legacy/rule_registry.json")
    targets, _, implementations = rc.rule_inventory("liuyao", registry, [])
    used = set()
    for row in rows:
        rid = row["rule_id"]
        try:
            require(targets[rid] == row["target_sha256"], "候选规则或登记实现漂移")
            require(implementations[rid] <= set(row["files"]), "缺登记执行文件")
            for field in ("scope", "limit", "flip", "assumption", "execution"):
                require(isinstance(row[field], str) and row[field].strip(), "缺 " + field)
            require(binding(row, sources) == row["binding_sha256"], "取证或执行绑定漂移")
            used.update(row["refs"])
        except (ValueError, KeyError, OSError, TypeError) as exc:
            raise ValueError(f"{rid} {exc}") from exc
    require(used == set(sources), "存在未绑定引文")
    return f"{len(rows)} 条规则，{len(used)} 处书证。仅核开发记录，含已知异判。"


def run(path):
    try:
        print(check(path))
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        print(f"拒绝取证表 {exc}", file=sys.stderr)
        return 1


def selftest():
    if run(TABLE):
        return 1
    base = rc.read(TABLE)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "_negative.json"
        for case in ("行号", "同义改字", "真引文错配", "摘除执行依赖", "错绑目标", "缺行"):
            doc = copy.deepcopy(base)
            first = doc["rules"][0]
            src = doc["sources"][first["refs"][0]]
            if case == "行号":
                src["line"] += 1
            elif case == "同义改字":
                src["quote"] = src["quote"].replace("化退神", "化退爻")
            elif case == "真引文错配":
                first["refs"] = doc["rules"][-1]["refs"]
            elif case == "摘除执行依赖":
                first["files"].pop()
            elif case == "错绑目标":
                first["target_sha256"] = doc["rules"][-1]["target_sha256"]
            else:
                doc["rules"].pop()
            path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            if run(path) != 1:
                print(f"漏检 {case}", file=sys.stderr)
                return 1
            print(f"负例已拒绝 {case}")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true", help="临时夹具验证逐字与绑定漂移")
    return selftest() if parser.parse_args().selftest else run(TABLE)


if __name__ == "__main__":
    raise SystemExit(main())
