# -*- coding: utf-8 -*-
"""analyze `--profile` 口径选择面测试（第七百九十七批 · 原生 pytest，只读不写仓库）。

覆盖（CLI 子进程实跑，rc 与落盘行为以进程退出码为准）：

  ① 默认路径：`profile.source` = **default**，`id` 等于注册面 `default_profile`，
     `implemented=True`，`decisions` 与注册面 decisions 逐条一致；
  ② 显式合法 profile（默认口径 id）：`source` = **explicit**；
  ③ 未登记 id：rc=2，stderr 可读，stdout 无 analyze JSON，无产物落盘，不回落默认；
  ④ 已登记但未实现（registered）被显式选用：rc=2，stderr 含「该口径尚未实现，不能选用」，
     列出 registered 状态与书证；无回落、无 `profile` 键落盘、无产物文件；
  ⑤ 注册面缺失／双默认／字段不一致：`resolve_profile` 抛 `ProfileSelectionError`
     （CLI 映射 rc=2，fail-loud，不挑一条默认继续跑）；
  ⑥ 默认路径与 golden 基线双指纹一致（子进程跑 `dev_tools/golden.py verify`）。

隔离范式照 `divergence_registry_test.py`：两科 `yishu_core`／`chart`／`analyze` 同名，
单进程先绑先赢会污染；这里一律起独立子进程取 CLI 行为。临时产物落系统临时目录，不进仓库。
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
SCRIPTS = DISC / "scripts"
SCHOOLS = DISC / "data" / "rules" / "schools.json"
GOLDEN = DISC / "dev_tools" / "golden.py"
DIGEST = DISC / "data" / "golden" / "digest.json"


def _schools() -> dict:
    return json.loads(SCHOOLS.read_text(encoding="utf-8"))


def _build_chart(tmp: Path) -> Path:
    chart = tmp / "chart.json"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPTS / "chart.py"),
         "--datetime", "1990-05-20 10:30", "--gender", "男",
         "--question", "命局排盘", "-o", str(chart)],
        cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, f"chart 夹具失败：{proc.stderr[-800:]}"
    return chart


def _run_analyze(chart: Path, tmp: Path, profile: str | None = None):
    out = tmp / "analyze.json"
    args = [sys.executable, "-X", "utf8", str(SCRIPTS / "analyze.py"),
            str(chart), "-o", str(out)]
    if profile is not None:
        args += ["--profile", profile]
    proc = subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc, out


def _registered_decisions(schools: dict, profile_id: str) -> list[str]:
    prof = next(p for p in schools["profiles"] if p["id"] == profile_id)
    return [d["divergence"] for d in prof.get("decisions") or []]


def test_default_profile_source_default_and_matches_registry():
    schools = _schools()
    default_id = schools["default_profile"]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        chart = _build_chart(tmp)
        proc, out = _run_analyze(chart, tmp)
        assert proc.returncode == 0, proc.stderr[-800:]
        assert out.exists(), "默认路径应落盘 analyze 产物"
        data = json.loads(out.read_text(encoding="utf-8"))
        prof = data["profile"]
        assert prof["id"] == default_id
        assert prof["source"] == "default"
        assert prof["implemented"] is True
        assert prof["decisions"] == _registered_decisions(schools, default_id)


def test_explicit_default_profile_source_explicit():
    schools = _schools()
    default_id = schools["default_profile"]
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        chart = _build_chart(tmp)
        proc, out = _run_analyze(chart, tmp, profile=default_id)
        assert proc.returncode == 0, proc.stderr[-800:]
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["profile"]["id"] == default_id
        assert data["profile"]["source"] == "explicit"
        assert data["profile"]["implemented"] is True
        assert data["profile"]["decisions"] == _registered_decisions(schools, default_id)


def test_unknown_profile_id_rc2_no_fallback_no_disk():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        chart = _build_chart(tmp)
        proc, out = _run_analyze(chart, tmp, profile="bazi.profile.__no_such__")
        assert proc.returncode == 2, f"未登记 id 应 rc=2，实际 {proc.returncode}"
        assert "未登记口径" in proc.stderr
        assert "可选 id" in proc.stderr
        assert not out.exists(), "rc=2 不得落盘 analyze 产物"
        assert proc.stdout.strip() == "", "拒绝路径不得吐出 analyze JSON"
        assert "profile" not in proc.stdout


def test_registered_not_implemented_profile_rc2():
    schools = _schools()
    registered = next(p for p in schools["profiles"] if p["status"] == "registered")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        chart = _build_chart(tmp)
        proc, out = _run_analyze(chart, tmp, profile=registered["id"])
        assert proc.returncode == 2, f"未实现口径应 rc=2，实际 {proc.returncode}"
        assert "该口径尚未实现，不能选用" in proc.stderr
        assert registered["id"] in proc.stderr
        assert "registered" in proc.stderr
        # 书证 ref 至少回指一条 evidence
        ev = (registered.get("evidence") or [])
        assert ev, "注册面未实现口径应带书证登记"
        assert any((e.get("ref") or "") in proc.stderr for e in ev)
        assert not out.exists(), "rc=2 不得落盘 analyze 产物"
        assert proc.stdout.strip() == "", "拒绝路径不得回落默认口径并吐出 JSON"
        assert schools["default_profile"] not in proc.stdout


def _registry_case_subprocess(kind: str) -> subprocess.CompletedProcess:
    """起独立子进程：临时换掉 schools.json 路径，验 resolve_profile 抛 ProfileSelectionError。

    照本文件隔离范式：不进同一 pytest 进程，避免两科 yishu_core／analyze 同名模块缓存污染。
    """
    code = (
        "import json, sys, tempfile\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(SCRIPTS)!r})\n"
        "import analyze as am\n"
        f"schools = json.loads(Path({str(SCHOOLS)!r}).read_text(encoding='utf-8'))\n"
        f"kind = {kind!r}\n"
        "with tempfile.TemporaryDirectory() as td:\n"
        "    p = Path(td) / 'schools.json'\n"
        "    if kind != 'missing':\n"
        "        data = json.loads(json.dumps(schools))\n"
        "        if kind == 'double_default':\n"
        "            data['profiles'][1]['is_default'] = True\n"
        "        elif kind == 'field_mismatch':\n"
        "            data['default_profile'] = data['profiles'][1]['id']\n"
        "        p.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')\n"
        "    am._SCHOOLS_PATH = p\n"
        "    try:\n"
        "        am.resolve_profile()\n"
        "        sys.exit(3)\n"
        "    except am.ProfileSelectionError:\n"
        "        sys.exit(0)\n"
    )
    return subprocess.run([sys.executable, "-X", "utf8", "-c", code],
                          cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def test_registry_inconsistent_fail_loud():
    """第三类拒绝：注册面缺失／双默认／字段不一致，抛 ProfileSelectionError（CLI rc=2）。"""
    for kind in ("missing", "double_default", "field_mismatch"):
        proc = _registry_case_subprocess(kind)
        assert proc.returncode == 0, f"{kind} 未 fail-loud：{proc.stderr[-800:]}"


def test_default_path_golden_fingerprint_unchanged():
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(GOLDEN), "verify"],
        cwd=str(DISC), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, proc.stderr[-800:] or proc.stdout[-800:]
    digest = json.loads(DIGEST.read_text(encoding="utf-8"))
    # 2026-11-24 交节口径 day→instant 切换后金标重落基线；新旧口径不可比（见 CHANGELOG）。
    # 2026-11-25 规则链修复批重捕：B3 dayun 加四键＋B1 三条流年年号前移；B2 金标集内判定零变化。
    # 第八百四十六批，交运时刻与岁运配对按同一时间轴校正。
    # 第八百六十六批，四例强弱计算依据补列合局加项。
    # 第八百六十八批，纯四柱不推公历起运年龄与流年，调候章节按月归季。
    assert digest["digest"] == "9d553357fbd44540"
    assert digest["narrate_digest"] == "07e99388cfd18d12"
    assert "9d553357fbd44540" in proc.stdout
    assert "07e99388cfd18d12" in proc.stdout


def test_compare_cli_and_standalone_html(tmp_path):
    source = _build_chart(tmp_path)
    target = tmp_path / "analysis.json"
    output = tmp_path / "report.html"
    profile = "bazi.profile.qianli_minggao"
    args = [sys.executable, "-X", "utf8", str(SCRIPTS / "analyze.py"), str(source), "--compare-profile", profile]
    result = subprocess.run([*args, "--profile", profile], capture_output=True, encoding="utf-8")
    assert result.returncode == 2 and not result.stdout
    subprocess.run([*args, "-o", str(target)], check=True)
    subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "render.py"), str(target),
                    "--fmt", "html", "-o", str(output)], check=True)
    html = output.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in html and 'name="viewport"' in html
    assert "同盘对照" in html and "专题研究" in html and "<table>" in html
    assert "<script" not in html and "<link" not in html
