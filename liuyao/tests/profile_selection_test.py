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
DISC = ROOT / "liuyao"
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
         "--mode", "coin", "--seed", "42", "--question", "占事业",
         "-o", str(chart)],
        cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, f"chart 夹具失败：{proc.stderr[-800:]}"
    return chart


def _run_analyze(chart: Path, tmp: Path, profile: str | None = None, compare: str | None = None):
    out = tmp / "analyze.json"
    args = [sys.executable, "-X", "utf8", str(SCRIPTS / "analyze.py"),
            str(chart), "-o", str(out)]
    if profile is not None:
        args += ["--profile", profile]
    if compare is not None:
        args += ["--compare-profile", compare]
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
        proc, out = _run_analyze(chart, tmp, profile="liuyao.profile.__no_such__")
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


def test_compare_profile_cli(tmp_path):
    chart = _build_chart(tmp_path)
    other = "liuyao.profile.yimao"
    for invalid in (_schools()["default_profile"], "liuyao.profile.huozhulin", "absent"):
        proc, out = _run_analyze(chart, tmp_path, compare=invalid)
        assert proc.returncode == 2 and not out.exists()
    proc, out = _run_analyze(chart, tmp_path, compare=other)
    assert proc.returncode == 0, proc.stderr
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["profile_comparison"]["profile"]["id"] == other


def _yimao_chain(tmp_path, day, lines, question="买狗能如愿吗？"):
    chart = tmp_path / "manual.json"
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPTS / "chart.py"), "--mode", "manual",
         "--datetime", f"2026-{day} 12:00", "--question", question, "--yao", ",".join(lines), "-o", str(chart)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    assert proc.returncode == 0, proc.stderr
    proc, out = _run_analyze(chart, tmp_path, profile="liuyao.profile.yimao")
    assert proc.returncode == 0, proc.stderr
    return json.loads(out.read_text(encoding="utf-8"))["thinking_chain"]


def test_yimao_change_clash_respects_calendar(tmp_path):
    for day, protected in (("05-08", True), ("08-11", True), ("08-12", False)):
        chain = _yimao_chain(tmp_path, day, "777899")
        main = chain["step4_change_analysis"]["details"][0]
        assert main["original_branch"] == "巳" and main["changed_branch"] == "亥"
        assert main["scattered"] != protected
        assert chain["step5_synthesis"]["priority"] == ("临建" if protected else "散")


def test_yimao_mutual_clash_compares_both_moving_lines(tmp_path):
    equal = _yimao_chain(tmp_path, "09-05", "776776")["step4_change_analysis"]
    assert [row["original_branch"] for row in equal["details"]] == ["丑", "未"]
    assert all(row["scattered"] and row["effect_score"] == 0 for row in equal["details"])
    stronger = _yimao_chain(tmp_path, "09-05", "798798")["step4_change_analysis"]
    assert [(row["original_branch"], row["scattered"]) for row in stronger["details"]] == [("卯", True), ("酉", False)]


def test_yimao_moving_source_cannot_pass_on_private_relief_when_broken(tmp_path):
    for day, score in (("03-10", 0), ("03-11", 0), ("08-10", 1)):
        chain = _yimao_chain(tmp_path, day, "778686", "何时收到回款？")
        source = chain["step4_change_analysis"]["details"][-1]
        assert source["line_role"] == "旁爻" and source["change_growth"] == "长生"
        assert source["effect_score"] == score
        assert ("月破" in source["effect_on_usegod"]) == (score == 0)


def test_yimao_growth_preserves_form_and_calendar_exception(tmp_path):
    for day, score in (("10-11", 0), ("08-14", -1)):
        chain = _yimao_chain(tmp_path, day, "788786", "这个项目自己办能成吗？")
        main = chain["step4_change_analysis"]["details"][0]
        assert main["change_growth"] == "绝" and main["effect_score"] == score
        assert ("作用受限" in chain["step4_change_analysis"]["summary_text"]) == (score < 0)
        other = _yimao_chain(tmp_path, day, "777786")["step4_change_analysis"]["details"][0]
        assert other["line_role"] == "旁爻" and other["change_growth"] == "绝"
        assert other["effect_score"] == (1 if day == "10-11" else 0)


def test_yimao_moving_controller_intercepts_source_before_it_reaches_use(tmp_path):
    for day, lines, expected in (("08-14", "798678", "受四爻申制"), ("08-15", "798678", "冲散"),
                                 ("08-14", "798878", "生用"), ("03-16", "798678", "生用")):
        chain = _yimao_chain(tmp_path, day, lines, "何时收到回款？")
        source = chain["step4_change_analysis"]["details"][0]
        assert source["original_branch"] == "卯" and expected in source["effect_on_usegod"]
        assert source["effect_score"] == (1 if expected == "生用" else 0)
        if expected == "受四爻申制":
            assert chain["step5_synthesis"]["priority"] == "待扶"


def test_yimao_disputed_changed_line_only_pauses_when_priority_depends_on_it(tmp_path):
    question = "回款能到账吗"
    chain = _yimao_chain(tmp_path, "06-10", "787797", question)
    changes = chain["step4_change_analysis"]
    assert changes["rescue_dispute"] == {"positions": [5], "without_relief": "受克", "with_relief": "有玷"}
    assert changes["details"][0]["effect_score"] == 0
    assert chain["step5_synthesis"]["verdict"] == "未定"
    assert not chain["step5_synthesis"]["yingqi_dates"]["dates"]
    for day, expected in (("06-09", "散"), ("06-11", "有玷"), ("07-30", "有玷"), ("09-07", "临建")):
        other = _yimao_chain(tmp_path, day, "787797", question)
        assert "rescue_dispute" not in other["step4_change_analysis"]
        assert other["step5_synthesis"]["priority"] == expected


def test_yimao_transfer_requires_an_unbroken_intermediate(tmp_path):
    for day, scores in (("08-10", [0, 1]), ("03-11", [-1, 0])):
        chain = _yimao_chain(tmp_path, day, "778686", "何时收到回款？")
        rows = chain["step4_change_analysis"]["details"]
        assert [r["original_branch"] for r in rows] == ["丑", "酉"]
        assert [r["effect_score"] for r in rows] == scores
        assert ("转生上爻酉" in rows[0]["effect_on_usegod"]) == (day == "08-10")


def test_default_path_golden_fingerprint_unchanged():
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", str(GOLDEN), "verify"],
        cwd=str(DISC), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, proc.stderr[-800:] or proc.stdout[-800:]
    digest = json.loads(DIGEST.read_text(encoding="utf-8"))
    # 942 批：象层卦名表 64 键按内核 (上,下) 契约重排纠偏，6 条抽样静卦象段卦名归位
    # （中孚／小过／蒙等），措辞指纹 d17de4054c2bf2b3 → 733e2f64b48995ff；机械指纹
    # bd64dffe1092bfff 不变（结构取值零漂移）。本次措辞变化是事实性卦名纠正，不是断语
    # 风格／判词调整，新旧措辞不可比，评分与 verdict 未受影响；归因见 digest.json 的
    # narrate_drift_log 与 CHANGELOG 第九百四十二批。
    # Phase D（2026-11-23）：机械 bd64dffe1092bfff 仍不变；措辞 733e2f64b48995ff →
    # 1da56f36c9dff8f5（仅 narrate 层保留表述改写，新旧措辞不可比，评分/verdict 未变）。
    # 第九百七十四批，修正非官鬼功名复核与 R3 无制前提；仅 18 例判定块变，主判与得分不变。
    # 第九百八十七批：应期动态排序（R1-R5）按题类、动静、旺衰与书证机制重排候选，
    # 仅改候选名次，不改候选池、expected 与计分口径；排序机制变化导致机械与措辞指纹
    # 982a57985096218b/f0a61f21f630f542 → 065a201e590c86d1/230aa6282daa83ec，新旧不可比。
    # 第九百九十九批，日级三合有据补缺、临日取时、旬空独立取时与阶梯首项依据。
    # 第一千零一批，首句直列综合倾向与题类反证。六条措辞抽样中三条改变，机械指纹不变。
    # 第一千零二批，逐盘对照动忌、伏神与生扶。详见本批 CHANGELOG。
    # 第一千零一十一批，暗动、三合和待用明细按条件分列。逐盘变化见本科登记。
    # 第一千零一十三批，逐盘还原局部阻隔文字后与原指纹一致。
    # 第一千零一十七批，14 盘仅有位原神标签改为助力受限，逐一复核后登记。
    assert digest["digest"] == "264e0e848166b2cc"
    assert digest["narrate_digest"] == "3e0894b957ea8c71"
    assert digest["digest"] in proc.stdout
    assert digest["narrate_digest"] in proc.stdout
