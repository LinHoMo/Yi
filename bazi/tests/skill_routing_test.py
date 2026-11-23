# -*- utf-8 -*-
"""第七百八十八批（阶段 A）：双科入口路由与首次成功路径的文本对账门。

纯文本解析两科 `SKILL.md` 与根 `README.md`，只读、不写盘、不起子进程。

正例核对：
  1. 八字 SKILL 的 YAML description 与「意图路由」段不把六爻占问词当自身触发；
  2. 六爻 SKILL 有「具体一事 → 六爻、命局 → 八字」的分流句；
  3. 八字 SKILL 写明未知时间不得默认当前时刻／中午；
  4. 八字 SKILL 声明姓名／曾用名非必填（隐私最少必要）；
  5. 根 README 使用者路径里每条 `python <路径>.py` 都指向在盘文件，六爻 cwd 说明与真实入口一致。

负例为内存注入变异（不改盘），每条必须被同一组纯函数判红——这是门有牙齿的自证。

【跨科只读】本测试只读 `liuyao/SKILL.md` 做双科路由对账；不写六爻目录、不执行六爻代码、不构造六爻产物。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BAZI_SKILL = ROOT / "bazi" / "SKILL.md"
LIUYAO_SKILL = ROOT / "liuyao" / "SKILL.md"
README = ROOT / "README.md"

# 只属六爻的占问词：八字侧不得作为自身触发出现。
FORBIDDEN_TRIGGERS = ("算一卦", "起一卦", "断卦", "摇卦")

CMD_RE = re.compile(r"python\s+([A-Za-z0-9_\-./]+\.py)")


def _frontmatter_description(skill: str) -> str:
    m = re.match(r"^---\n(.*?)\n---\n", skill, re.S)
    if not m:
        return ""
    dm = re.search(r"description:\s*(.*)", m.group(1))
    return dm.group(1).strip() if dm else ""


def _section(text: str, heading: str) -> str:
    """取指定标题（按前缀匹配）到下一个 Markdown 标题之间的正文。"""
    out: list[str] = []
    on = False
    for ln in text.splitlines():
        if ln.lstrip().startswith(heading):
            on = True
            continue
        if on and ln.startswith("#"):
            break
        if on:
            out.append(ln)
    return "\n".join(out)


def check_bazi_routing(skill: str) -> list[str]:
    """八字侧路由判据：description 零六爻占问词；路由段出现占问词只能是排除语。"""
    problems: list[str] = []
    desc = _frontmatter_description(skill)
    for word in FORBIDDEN_TRIGGERS:
        if word in desc:
            problems.append(f"八字 description 把六爻占问词「{word}」列为自身触发")

    route = _section(skill, "## 意图路由")
    for line in route.splitlines():
        hit = next((w for w in FORBIDDEN_TRIGGERS if w in line), None)
        if hit and not ("六爻" in line or "liuyao" in line):
            problems.append(f"八字意图路由把「{hit}」留在本科语境（未指向六爻）：{line.strip()[:40]}")
    return problems


def check_liuyao_routing(skill: str) -> list[str]:
    """六爻侧分流判据：必须写明具体一事归六爻、命局归八字。"""
    problems: list[str] = []
    if "双科分流" not in skill:
        problems.append("六爻 SKILL 缺双科分流段")
        return problems
    sec = _section(skill, "### 双科分流")
    if "具体一事" not in sec:
        problems.append("分流段未写明「具体一事 → 六爻」")
    if "命局" not in sec or "八字" not in sec:
        problems.append("分流段未写明「命局 → 八字」")
    if "六爻" not in sec:
        problems.append("分流段未点明六爻归属")
    return problems


def check_bazi_inputs(skill: str) -> list[str]:
    """八字最少必要输入判据：未知时间不静默填补；身份字段非必填。"""
    problems: list[str] = []
    sec = _section(skill, "## 最少必要输入")
    if "不得默认当前时刻" not in sec:
        problems.append("八字 SKILL 未写明「未知时间不得默认当前时刻」")
    if "中午" not in sec:
        problems.append("八字 SKILL 未写明不得默认中午十二点")
    if "姓名" not in sec or "曾用名" not in sec:
        problems.append("八字 SKILL 未把姓名／曾用名列入最少必要输入说明")
    elif not any(("非必填" in l or "不是" in l) for l in sec.splitlines()):
        problems.append("姓名／曾用名未声明为非必填（隐私最少必要）")
    for line in sec.splitlines():
        if "默认当前时刻" in line and not any(n in line for n in ("不得", "不许", "禁止", "不")):
            problems.append(f"存在把未知时间默认成当前时刻的肯定表述：{line.strip()[:40]}")
    return problems


def check_readme_commands(readme: str) -> list[str]:
    """根 README 命令可达性判据：按代码块区分仓库根与 liuyao 子目录 cwd。"""
    problems: list[str] = []
    if "cd liuyao" not in readme:
        problems.append("README 未说明六爻命令需在 liuyao/ 目录运行（cwd 缺失）")

    blocks = re.findall(r"```bash\n(.*?)```", readme, re.S)
    if not blocks:
        problems.append("README 没有解析到 bash 命令块")
    ly_chart_seen = False
    for block in blocks:
        cwd_ly = "cd liuyao" in block
        for m in CMD_RE.finditer(block):
            rel = m.group(1)
            if rel.startswith("workspace/"):
                # 运行区入口：workspace/ 按 .gitignore 不入库，由 runtime_template 初始化生成；
                # 克隆态不在盘属预期，不作为 README 死指针判红（与 check_doc_refs 豁免同口径）。
                continue
            if cwd_ly:
                p = ROOT / rel if rel.startswith("liuyao/") else ROOT / "liuyao" / rel
                if rel.endswith("scripts/chart.py"):
                    ly_chart_seen = True
            else:
                p = ROOT / rel
            if not p.exists():
                problems.append(
                    f"README 命令 `{rel}` 指向不存在的文件"
                    + ("（应在 liuyao/ 下）" if cwd_ly else ""))
    if not ly_chart_seen:
        problems.append("README 六爻链路缺 chart 入口")
    return problems


# ---------- 正例（在盘真实文档） ----------

def test_bazi_routing_clean() -> None:
    skill = BAZI_SKILL.read_text(encoding="utf-8")
    problems = check_bazi_routing(skill)
    assert not problems, problems


def test_liuyao_routing_present() -> None:
    skill = LIUYAO_SKILL.read_text(encoding="utf-8")
    problems = check_liuyao_routing(skill)
    assert not problems, problems


def test_bazi_input_guardrails_present() -> None:
    skill = BAZI_SKILL.read_text(encoding="utf-8")
    problems = check_bazi_inputs(skill)
    assert not problems, problems


def test_readme_commands_resolve() -> None:
    readme = README.read_text(encoding="utf-8")
    problems = check_readme_commands(readme)
    assert not problems, problems


def test_bazi_description_covers_own_domain() -> None:
    skill = BAZI_SKILL.read_text(encoding="utf-8")
    desc = _frontmatter_description(skill)
    assert desc, "八字 SKILL 缺 YAML description"
    for term in ("八字", "四柱"):
        assert term in desc, f"description 未覆盖本科触发词「{term}」"


# ---------- 负例（内存注入，必须判红；不写盘） ----------

def test_negative_injections_all_red() -> None:
    bazi = BAZI_SKILL.read_text(encoding="utf-8")
    liuyao = LIUYAO_SKILL.read_text(encoding="utf-8")
    readme = README.read_text(encoding="utf-8")

    # ① 把「算一卦」塞进八字 description（自身触发）→ 必须判红
    bad_desc = re.sub(r"description:.*", lambda m: m.group(0) + "；也可算一卦问命", bazi, count=1)
    p1 = check_bazi_routing(bad_desc)
    red1 = bool(p1) and any("算一卦" in x for x in p1)
    print(f"负例①（八字 description 注入「算一卦」）判红={red1}，明细={p1}")
    assert red1

    # ② 删掉六爻双科分流段 → 必须判红
    bad_ly = re.sub(r"### 双科分流.*?(?=### 第一步)", "", liuyao, flags=re.S)
    p2 = check_liuyao_routing(bad_ly)
    red2 = bool(p2)
    print(f"负例②（删除六爻双科分流段）判红={red2}，明细={p2}")
    assert red2

    # ③ 未知时间句被改成「默认当前时刻」→ 必须判红
    bad_bazi = bazi.replace(
        "未知时间不得默认当前时刻，也不得默认中午十二点",
        "未知时间默认取当前时刻",
    )
    p3 = check_bazi_inputs(bad_bazi)
    red3 = bool(p3)
    print(f"负例③（未知时间被改成默认当前时刻）判红={red3}，明细={p3}")
    assert red3

    # ④ README 塞一个幽灵入口 → 必须判红
    bad_rm = readme + "\n```bash\npython bazi/scripts/__no_such__probe.py --help\n```\n"
    p4 = check_readme_commands(bad_rm)
    red4 = bool(p4) and any("__no_such__probe.py" in x for x in p4)
    print(f"负例④（README 塞幽灵入口）判红={red4}，明细={p4}")
    assert red4
