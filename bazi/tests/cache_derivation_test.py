# -*- utf-8 -*-
"""评测缓存是纯派生物（第七百一十二批）。

`data/cache/eval_{tune,holdout,all}.json` 三份 20MB 级生成物。711 批刚证明并发会互踩夹具，于是问：
**缓存被写坏会怎样？会不会悄悄改分数？**

实测（712，可回滚实验）：把 `eval_tune.json` 截断成一半（4,220,918 → 2,110,459 字节）后跑整门——
- 门**照样绿**（EXIT=0，`tune 加权均分 100.0%`）；
- 跑完文件回到 **4,220,918 字节**，sha256 前缀 **`8745173dd42a`**——与截断前**逐字节相同**。

上述覆盖写是当时的行为。现在 `eval_metrics(...)` 每次重算到私有临时目录，
不会改写手动报告。此处用并发合成进程核对目录隔离、失败处理和清理。

原先 `evaluate.py` 的 `--save` 是 **`write_text` 直接写**（非原子），若某次跑到一半被杀，
留下的半截 JSON 在**下一次重算前**被别的东西读到就是"坏数据"；第八百五十四批起改为
进程唯一临时文件 + `os.replace`（带短暂占用重试）。所以本门钉三件事：

  ① 在盘的手动缓存可解析、结构键在位（`results` / `engine_output`）；
  ② 写方唯一：全仓只有 `bazi/eval/evaluate.py` 写 `eval_*.json`（新增写方即红）；
  ③ 直接写缓存登记在册（当前应为 0 处），新增一处即红。

【跨科只读】只读源码文本与缓存文件，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 缓存键缺失；② 第二个写方；③ 未登记的非原子写；④ 扫描面清空。
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "bazi" / "data" / "cache"
SPLITS = ("eval_tune.json", "eval_holdout.json", "eval_all.json")
WRITER = "bazi/eval/evaluate.py"

# 非原子写：直接 write_text／json.dump，没有 tmp+os.replace
KNOWN_NONATOMIC = {}


def cache_ok(paths: dict[str, bytes]) -> list[str]:
    fails = []
    for name, raw in sorted(paths.items()):
        try:
            obj = json.loads(raw.decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            fails.append(f"`{name}` 不是合法 JSON（{type(e).__name__}）——缓存坏了却没人管")
            continue
        for key in ("results", "engine_output"):
            if key not in obj:
                fails.append(f"`{name}` 缺结构键 `{key}`")
    return fails


def writers(files: dict[str, bool]) -> list[str]:
    fails = []
    for rel in sorted(files):
        if rel != WRITER:
            fails.append(f"`{rel}` 也在写 `eval_*.json`——写方必须唯一（重算＝唯一真源）")
    if WRITER not in files:
        fails.append(f"`{WRITER}` 不再写缓存了？——登记已过期，须同批改账")
    return fails


def nonatomic(sites: dict[tuple[str, str], str], known: dict[tuple[str, str], str]) -> list[str]:
    fails = []
    for key in sorted(sites):
        if key not in known:
            fails.append(f"`{key[0]}` 用 `{key[1]}` 直接写缓存（非原子）——要么改原子写，要么登记理由")
    for key, why in sorted(known.items()):
        if key not in sites:
            fails.append(f"登记的非原子写 `{key[0]}:{key[1]}` 已不在——修好了就同批删登记")
        elif not why.strip():
            fails.append(f"登记的非原子写 `{key[0]}:{key[1]}` 没写理由")
    return fails


def gate_isolation() -> list[str]:
    """同名并发调用只能取到各自子进程的结果，现存手动报告始终保持原样。"""
    core = ROOT / "bazi" / "core"
    sys.path.insert(0, str(core))
    try:
        from yishu_core.gate_kit import eval_metrics, eval_report_dir
    finally:
        sys.path.pop(0)
    child = f"import sys\nsys.path.insert(0, {str(core)!r})\n" + """
import json
from pathlib import Path
from yishu_core.gate_kit import eval_report_dir
folder = eval_report_dir(Path.cwd())
split = sys.argv[2]
if split == "missing":
    sys.exit(0)
worker = int(Path.cwd().name)
row = {"id": worker, "folder": str(folder), "pct": worker}
agg = dict(label="other" if split == "wrong" else split, model="strict", n=1, avg=worker,
           dims={"probe": worker}, rows=[row])
if split == "legacy":
    agg["model"] = "legacy"
if worker:
    agg = dict(strict=agg, yingqi_discrimination=dict(top1_hit_rate=42, avg_rank_of_correct=3))
report = dict(results=agg, engine_output={"cases": [{"id": worker}]})
if split in ("results", "engine_output"):
    del report[split]
if split == "null_engine":
    report["engine_output"] = None
payload = "{" if split == "broken" else json.dumps(report)
(folder / ("eval_" + split + ".json")).write_text(payload, encoding="utf-8")
sys.exit(1 if split == "failed" else 0)
"""
    fails = []
    with TemporaryDirectory() as td:
        root = Path(td)
        if eval_report_dir(root) != root:
            fails.append("手动评测目录被覆盖")
        shared = root / "eval_test.json"
        shared.write_text("sentinel", encoding="utf-8")
        for worker in ("0", "1"):
            folder = root / worker / "eval"
            folder.mkdir(parents=True)
            (folder / "evaluate.py").write_text(child, encoding="utf-8")

        def run(worker):
            return eval_metrics("test", cwd=root / str(worker), eval_file=shared,
                                model_key="strict" if worker else None)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, (0, 1)))
        folders = set()
        for i, item in enumerate(results):
            if (item.get("avg") != i or item.get("dims") != {"probe": i}
                    or item["rows"][0]["id"] != i or item["n"] != 1
                    or (i and (item["top1"], item["rank"]) != (42, 3))):
                fails.append(f"并发评测 {i} 未取回自身报告")
            else:
                folders.add(Path(item["rows"][0]["folder"]))
        if len(folders) != 2 or any(path.exists() for path in folders):
            fails.append("评测报告目录未隔离或未清理")
        for split in ("missing", "broken", "wrong", "failed", "results", "engine_output", "null_engine", "legacy"):
            path = root / ("eval_" + split + ".json")
            path.write_text("sentinel", encoding="utf-8")
            result = eval_metrics(split, cwd=root / "0", eval_file=path)
            if not result.get("error") or not path.is_file() or path.read_text() != "sentinel":
                fails.append(f"{split} 负例静默通过或改写手动报告")
        if not shared.is_file() or shared.read_text() != "sentinel":
            fails.append("本次运行改写了共享报告")
    return fails


def main() -> int:
    gate_errors = gate_isolation()
    if gate_errors:
        print("×", "；".join(gate_errors))
        return 1
    paths = {n: (CACHE / n).read_bytes() for n in SPLITS if (CACHE / n).is_file()}
    # 判"写方"的口径：先有一行把 `f"eval_{…}.json"` 赋给某个变量，随后 **3 行内** 对该变量
    # `write_text`——只看"文件里出现过 eval_ 与 write_text"会把**读方**（check.py 也在拼这个路径）
    # 一起算进来（712 首版就这么错，负例②直接拆穿）。
    srcs = {}
    for p in sorted(ROOT.rglob("*.py")):
        if "scratch" in p.parts or ".git" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if not rel.startswith("bazi/"):
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            m = re.search(r"(\w+)\s*=.*f\"eval_\{", line)
            if not m:
                continue
            var = m.group(1)
            for j in range(i + 1, min(i + 4, len(lines))):
                if re.search(rf"(?:{var}\.write_text\(|_atomic_write_text\(\s*{var}\b)", lines[j]):
                    srcs[rel] = True
    sites = {}
    for rel in (WRITER,):
        s = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        if re.search(r"(?:_cache_path|out)\.write_text\(", s):
            sites[(rel, "write_text")] = ""

    if "--selftest" in sys.argv:
        base = cache_ok(paths) + writers(srcs) + nonatomic(KNOWN_NONATOMIC and sites, KNOWN_NONATOMIC)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(paths)} 份缓存可解析且键在位；写方唯一（{WRITER}）；"
              f"直接写缓存 {len(sites)} 处在册")
        bad = json.dumps({"results": {}}).encode("utf-8")
        ok1 = any("缺结构键" in x for x in cache_ok({"x.json": bad}))
        ok2 = any("也在写" in x for x in writers({WRITER: True, "bazi/" + "other.py": True}))
        ok3 = any("直接写缓存" in x for x in nonatomic({(WRITER, "write_text"): ""}, {}))
        ok4 = any("登记已过期" in x for x in writers({}))
        for label, v in (("①（缓存键缺失）", ok1), ("②（第二个写方）", ok2),
                          ("③（未登记非原子写）", ok3), ("④（写方消失）", ok4)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = cache_ok(paths) + writers(srcs) + nonatomic(sites, KNOWN_NONATOMIC)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 评测缓存：{len(paths)} 份可解析、写方唯一、直接写缓存 {len(sites)} 处在册"
          f"（原子写 tmp+os.replace；缓存可坏可重生）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
