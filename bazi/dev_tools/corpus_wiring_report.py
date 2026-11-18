#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""语料接线残差的**归类器**：把 `[8]` 报出的「未进并集」逐条分成四类，防止一个悲观计数被当成结论。

分法（能机械判的绝不猜）：
  A 键不可达（盘外）  —— 该条语的**索引键在 276 盘里根本不出现**，报告不引它是正确的：
      · `tiaohou_quotes.json` 键 =「月序+日干」（12×10=120 格），一盘只占 1 格；
      · `nayin_quxiang.json` 键 = 六十甲子，一盘四柱只占 4 支。
  B 元数据/自述串      —— 路径、行号、`OPT-*` 编号、给工程师看的按语（含「本表」「条目为」「data/sources」等），
      设计上就不进报告；**平行底本的同义章句/注文也归此**（判据已在另一底本实现，本串只作逐字回指，
      不另立判据——390 批「從化論－假」三句、化格引文首句）。
  C 键名/模板串        —— 形如 `X为先Y次之`、`专用X(season)`、`论乙·正月` 的键名或占位模板，不是正文。
  F 判据未实现         —— 书证在库、引擎无对应判据 ⇒ 论说句无处可引。**这是真欠账**，逐容器登记理由。
  G 按题意取用         —— 象层／取象语料按 SKILL.md 意图路由取用，不常驻默认正文（正确不引）。
  H 书有法不可机械判   —— 书给了方法但缺机械阈值/定义，引擎「有层、无体用指派」；按 §六.5 结案，
      写明缺什么前置，**不再算 F 欠账**（392 批体用六法）。H 不是「通过」，是「已结案」。
  D **未归类**         —— 既在可达盘内、又像正文的漏网条目：**这一类必须点名**，它是真缺陷的候选。
      （372 批把原 D 的 68 条逐容器定性后分入 F／G／B 三桶，见下方 CLASS_F／CLASS_G 表；
      390 批把最后 4 条 D 逐条定性进 B，并把「D>0 即 rc=1」写成门；391 批 F 10→6、392 批六法入 H。）

本器**不替换** `[8]` 的判定（0 命中即红、豁免表过期即红都留在原处），只补「计数看不懂」这一段。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
EVAL_ALL = ROOT / "data" / "cache" / "eval_all.json"
sys.path.insert(0, str(ROOT / "dev_tools"))
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ORDER = {b: i + 1 for i, b in enumerate(BRANCHES)}
META = re.compile(r"data/sources|\.dz\.txt|\.wikitext|OPT-|AGENTS\.md|铁律|本表|本字典|条目为|以下|未引用章|"
                 r"口径|说明|示例|理由|登记|舊題|维基文库|劉基|刘伯温|任铁樵|注本|机械切块|offset|提取")
BOOKHEAD = re.compile(r"^《.{2,12}》")     # 书题／章题行（如《滴天髓》…·天干論）：是出处标注，不是正文

# ── D 类 68 条的逐容器定性（372 批）────────────────────────────────────
# 为什么单列这两桶：D 此前是「68 条未归类，缺陷候选」，可它混着两种完全不同的东西——
# 一种是**引擎真的缺判据**（书证在库、无处可引），一种是**按题意取用**（象层只在问到
# 对应话题时引用，不常驻默认正文）。混在一起，前者（真欠账）就被后者的数量淹没了。
# 本表**只做归类，不改判定**：判定仍是「0 命中即红」；下面两桶都是「不引用是正确的」。
CLASS_F = {   # 判据论述在库、引擎无对应判据 ⇒ 论说句无处可引（**真欠账，已登记**）
    # 392 批：原體用論 8 条已分诊——2 条正法→G、6 条不可机械判→H；本桶现为空。
    # 新出现的「书证在库、引擎无判据」仍落此桶（D 门会先逼你逐条定性）。
}
CLASS_B = {   # 方法论登记：_meta 自述「不是判据、不进任何评分」，只供逐字回指
    # 578 批：异文登记的「底本原句」是门禁夹具用的回指真值，不是交付正文——
    # narrate 只印 `text` 字段（通行本，多一「此」字），本串永不进任何报告。
    ("verdicts.json", "格局顺逆›逆用"):
        "578 批《子平真诠评注》L121 异文登记的「底本原句」：只供 check_verdict_text.py "
        "逐字回验与「只差一字」判定，不进 narrate 正文、不进任何评分",
    ("verdicts.json", "看命口诀"):
        "《三命通会》看命总纲方法论引文，_meta 明写「不是判据、不进任何评分」，只作 narrate 与文档的逐字回指",
    # 390 批：最后 4 条 D 逐条定性——三句是 dz 平行底本的「假從／假化」章句与注文，
    # 同一判据已在 di-tian-sui.wikitext.txt 实现（_CONG.jia_cong／_HUA.hua_jia），
    # 本串只作逐字回指，不另立判据；第 4 条是《從化論》成对章句的首句（narrate 引第二句）。
    ("ditian_sui.json", "chapters›從化論－假"):
        "dz 平行底本的假從／假化章句与注文；判据已在 di-tian-sui.wikitext.txt 实现"
        "（_CONG.jia_cong「中有比劫暗生，从之不真」／_HUA.hua_jia「合神虛弱，則化不真」），"
        "本串只作逐字回指，不另立判据",
    ("verdicts.json", "化格引文›verse"):
        "《從化論》成对章句；narrate 只引第二句（假化之人亦可貴…），首句「化得真者只論化…」"
        "只作成对保留，不是判据本体",
}
CLASS_G = {   # 按 SKILL.md 意图路由取用：问到对应话题才引用，不常驻默认正文
    ("ditian_sui.json", "chapters›歲運論"):
        "**373 批已实现**：运岁五式（運伐歲／歲伐運／和〔干五合〕／好〔干同类〕）已落进 "
        "`dayun_liunian_interactions`，书证逐字挂各 relation 的 `basis`（源L365/370/382/387）。"
        "论说句仍不进报告，是因为**正文只印结构名、不印 basis**（与 363 批 `dayun_cheng_bai` 同）——"
        "属渲染取舍，不是判据缺失。（372 批曾按「判据未实现」登记，本批据实移出 F。）",

    ("ditian_sui.json", "chapters›寒暖論"):
        "**391 批更正**：与调候同旨——`TIAO_HOU` 表（月支×日干用神，[9] 同步门守）就是其实施，"
        "寒暖／燥湿只是同一判据的另一种表述；论说句不逐句引用属渲染取舍，按 G 取用"
        "（372 批曾误登 F）。",
    "xiang_layer.json": "象层（宫位／脏腑／六亲）：SKILL.md 意图路由决定是否取用，不常驻正文",
    "liushen_image.json": "十神取象：随题意取用（问六亲／性格时才引）",
    "shi_shen_actions.json": "十神作用：随题意取用",
}
# 391 批：容器内**逐条**定性（容器级 F 之下，个别叶子已有对应判据 → G）。
# 键 = (文件, 容器)，值 = 该容器内按**句首**匹配的 G 前缀（长句不改，前缀稳定）。
CLASS_G_PREFIX = {
    ("ditian_sui.json", "chapters›體用論"):
        ("有以日主為體", "有以提綱為體"),   # 体用之「正法」两条，对应 useful_gods 扶抑取用
}
# 392 批：书有法、不可机械判 ⇒ H（§六.5 结案，不再算 F 欠账）。
# 体用六法：暗神无定义（书未说暗冲暗合取哪支）、喜神无「用/喜」分区、化神/岁运/格象只有层、
# 没有「体/用指派」判据；缺的前置逐条写明，不再拿「未单列判据」当泛欠账。
CLASS_H = {
    ("ditian_sui.json", "chapters›體用論"):
        "体用六法（暗神为用／化神为用／化神为体／岁运为用／喜神为辅／格象为体）书有法而无机械判据："
        "暗神书未说「暗冲暗合」取哪支、喜神书未分「用/喜」、化神/岁运/格象有层但无体用指派。"
        "缺的前置＝暗神模型／喜神分区／体用指派层；按 §六.5 结案为 H，不再算 F 欠账。"
        "（两条「正法」已由 useful_gods 覆盖 → G，见 CLASS_G_PREFIX。）",
}
TPL = re.compile(r"^X|^论.|[（(]season[)]]|^[A-Z]{1,2}[为两先]")


def walk(node, path=(), out=None):
    """→ [(容器路径=前两级键, 叶子串)]

    记到**第二级**是这套归类的关键：`ditian_sui.json` 顶层只有 `chapters`，
    真正决定「报告会不会引它」的是章名（天干論／從化論－真…）。只记顶层会把整本书
    当成一个容器，既看不出「章未触发」也看不出「章内漏引」。
    """
    out = [] if out is None else out
    if isinstance(node, str):
        cont = "›".join(path[:2])
        if "别称" in path:                      # 旁支字段：narrate 按主「性质名」取，别称另存出处
            cont += "›别称"                     # （659 批实测：戊子、己丑 两格共有 3 条别名——
                                                #   L261「又曰神龙之火」两格皆得、L262「己丑为天将之火」仅己丑）
        out.append((cont, node))
    elif isinstance(node, dict):
        for k, v in node.items():
            walk(v, path + (k,), out)
    elif isinstance(node, list):
        for v in node:
            walk(v, path, out)
    return out


def reachable():
    """276 盘里可达的索引键集合：调候（月序+日干）与纳音（六十甲子）。

    干净树自足（683 批补，与 `corpus_reports.py` 同族）：`eval_all.json` 是 gitignored 生成物
    （`**/data/cache/` 整目录不入库），全新克隆上不存在。此前本函数直接 `read_text`，缺失时抛
    `FileNotFoundError` 而不是给出可读的失败或现场重生——「清掉即重生」的仓口径在它这里断了。
    现改为：缺件按 `evaluate.py` 声明过的生成路径（`--split all --save`）现场生成，生成失败即
    `SystemExit`，不静默退回空集合（空集合会让「可达键集合」恒为空，把 A 类全部误判成盘外）。
    """
    if not EVAL_ALL.exists():
        import subprocess
        print("· eval_all.json 缺失（生成物不入库）——现场调用 evaluate --split all --save 生成")
        r = subprocess.run([sys.executable, str(ROOT / "eval" / "evaluate.py"),
                            "--split", "all", "--save"], cwd=str(ROOT))
        if r.returncode != 0 or not EVAL_ALL.exists():
            raise SystemExit("FAIL：eval_all.json 现生成失败——接线报告不装绿")
    eo = json.loads(EVAL_ALL.read_text(encoding="utf-8"))
    tiao, nayin = set(), set()
    for charts in (eo.get("engine_output") or {}).values():
        for ch in charts or []:
            p = ch.get("pillars") or {}
            day = ((p.get("day") or {}).get("stem") or "")
            mb = ((p.get("month") or {}).get("branch") or "")
            if day and mb in ORDER:
                tiao.add(f"{ORDER[mb]}{day}")
            for key in ("year", "month", "day", "hour"):
                gz = (p.get(key) or {}).get("ganzhi") or ""
                if len(gz) == 2:
                    nayin.add(gz)
    return tiao, nayin


def classify_leaf(fname: str, top: str, s: str, hit_by_cont: dict,
                  obj, tiao_reach: set, nayin_reach: set) -> str:
    """一条叶子串 → A/B/C/E/F/G/D。判据与 372/390 批定性表同源，`--selftest` 直接调用它。"""
    _top1 = top.split("›")[0]     # 容器可能到二级（看命口诀›月令为命），表按一/二级都可登记
    if fname == "tiaohou_quotes.json" and top not in tiao_reach:
        return "A"
    if fname == "nayin_quxiang.json" and top not in nayin_reach:
        return "A"
    if META.search(s) or (BOOKHEAD.search(s) and "·" in s):
        return "B"
    if TPL.search(s) or s in (obj if isinstance(obj, dict) else {}):
        return "C"
    if not hit_by_cont.get(top):
        return "E"        # 同容器**一条都没被引** ⇒ 该容器在 276 盘里从未触发（盘外，正确不引）
    if (fname, top) in CLASS_B or (fname, _top1) in CLASS_B:
        return "B"        # 方法论登记／平行底本同义串（不另立判据）
    if any(s.startswith(p) for p in CLASS_G_PREFIX.get((fname, top), ())):
        return "G"        # 容器级 F 之下的逐条例外：该条已有对应判据（391 批）
    if (fname, top) in CLASS_F:
        return "F"        # 判据在库、引擎无判据 ⇒ 真欠账（已登记）
    if (fname in CLASS_G or (fname, top) in CLASS_G
            or (fname, _top1) in CLASS_G):
        return "G"        # 按题意取用，不常驻正文
    if (fname, top) in CLASS_H or (fname, _top1) in CLASS_H:
        return "H"        # 书有法、不可机械判（§六.5 结案，不再算 F 欠账）
    return "D"


def selftest() -> int:
    """负例自证：未定性的普通正文必落 D；已定性的 B/G/H 不误伤。"""
    hit = {"chapters›X": 1, "chapters›從化論－假": 1,
           "chapters›體用論": 1, "chapters›寒暖論": 1, "宫位": 1}
    obj = {"chapters": {"X": ["已在并集的句子", "一条未定性的普通正文"]}}
    cases = [
        ("fake.json", "chapters›X", "一条未定性的普通正文", hit, obj, set(), set(), "D"),
        ("ditian_sui.json", "chapters›從化論－假", "真從之像有幾人，假從亦可發其身。",
         hit, {}, set(), set(), "B"),
        ("ditian_sui.json", "chapters›體用論", "有以四柱為體，暗神為用者，必四柱俱無可用",
         hit, {}, set(), set(), "H"),
        ("ditian_sui.json", "chapters›體用論", "有以日主為體，提綱之食神財官，皆為我用",
         hit, {}, set(), set(), "G"),
        ("ditian_sui.json", "chapters›寒暖論", "陰支為寒，陽支為暖，金水為寒，木火為暖",
         hit, {}, set(), set(), "G"),
        ("xiang_layer.json", "宫位", "宫位取象随题取用……",
         hit, {}, set(), set(), "G"),
    ]
    for fname, top, s, h, o, tr, nr, want in cases:
        got = classify_leaf(fname, top, s, h, o, tr, nr)
        if got != want:
            print(f"FAIL SELFTEST：{fname}〔{top}〕应判 {want}，实判 {got}")
            return 1
    print("SELFTEST OK：未定性正文必落 D；B/G/H 已定性串不误伤")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="语料接线残差归类器（D>0 即 rc=1）")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    big = ROOT / "scratch" / "corpus_reports.txt"
    if not big.exists():
        print("FAIL：先跑 dev_tools/corpus_reports.py 生成多盘并集")
        return 1
    text = big.read_text(encoding="utf-8")
    tiao_reach, nayin_reach = reachable()
    tot = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0, "F": 0, "G": 0, "H": 0}
    unk: list[str] = []
    conts: dict[str, tuple[int, int]] = {}
    for f in sorted((ROOT / "data").glob("*.json")):
        obj = json.loads(f.read_text(encoding="utf-8"))
        leaves = [(k, s) for k, s in walk(obj) if len(s) >= 4]
        hit_by_cont: dict[str, int] = {}
        for top, s in leaves:
            if s in text or s.lstrip("，、。；：") in text:
                hit_by_cont[top] = hit_by_cont.get(top, 0) + 1
        for top, s in leaves:
            if s in text or s.lstrip("，、。；：") in text:
                continue
            cat = classify_leaf(f.name, top, s, hit_by_cont, obj, tiao_reach, nayin_reach)
            tot[cat] += 1
            if cat == "D":
                unk.append(f"{f.name}〔{top or '?'}〕{s[:60]}")
                conts[top] = (hit_by_cont.get(top, 0),
                              sum(1 for x, _ in leaves if x == top))
    print(f"接线残差归类：A 键不可达（盘外，正确）{tot['A']} ｜ B 元数据/自述串 {tot['B']} ｜ "
          f"C 键名/模板串 {tot['C']} ｜ E 容器未触发（盘外，正确）{tot['E']} ｜ "
          f"F 判据未实现（真欠账）{tot['F']} ｜ G 按题意取用（正确不常驻）{tot['G']} ｜ "
          f"H 书有法不可机械判（已结案）{tot['H']} ｜ D 未归类 {tot['D']}")
    for (fn, cn), why in CLASS_F.items():
        print(f"  F· {fn}〔{cn}〕{why[:110]}")
    print(f"可达键：调候 {len(tiao_reach)}/120 格、纳音 {len(nayin_reach)}/60 支")
    for u in unk[:12]:
        print("  D·", u)
    if not tot["D"]:
        print(f"√ D 未归类 0 条——残差已全部逐容器定性：F {tot['F']}（判据未实现，真欠账）／"
              f"G {tot['G']}（按题意取用，正确不常驻）／H {tot['H']}（书有法不可机械判，已结案）／"
              f"B 方法论登记（并入 B {tot['B']}）")
        return 0
    print(f"FAIL：D 类 {tot['D']} 条未归类（既在可达键内、又不像元数据）——"
          "每一条都须逐条点名定性；D>0 即 rc=1，不再只给提示。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
