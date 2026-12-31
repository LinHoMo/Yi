# -*- coding: utf-8 -*-
"""治理地图生成器（第一百九十四批·E2 第一半）——把两科 dev_tools 全量脚本变成可导航清单。

三档语义（定义写死在本文件与根 GOVERNANCE.md，两处须同步改）：
  blocking  check.py 每次全量必跑的门（合入前拦截层）
  nightly   不参与合入拦截、定期或按需重跑的审计/报告器
  ondemand  一次性审计与对拍器（diff_*/audit_*：有对手才跑）
  build     语料/案例构建管道（产物进 data/）
  tool      开发辅助（无守护对象）
未分类不静默：任何不在 curated 表里的 *.py 都进 unclassified 清单并 --strict 判红——
地图烂掉的方式和台账烂掉的一样，都是「新增的东西没人认领」。

本批只出地图与降档候选清单，**不删并不并任何脚本**（§四 验收在删并执行批做）。

    python dev_tools/governance_map.py                 # 两科打印+落 docs/GOVERNANCE-MAP.json
    python dev_tools/governance_map.py --strict        # 未分类即 rc=1（CI 可用）
    python dev_tools/governance_map.py --selftest
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "liuyao" / "scripts"))
from kernel_path import ensure_kernel_on_path  # noqa: E402
ensure_kernel_on_path(__file__)
from yishu_core.runtime import force_utf8_stdio  # noqa: E402
sys.path.insert(0, str(HERE))
from stable_write import write_stable  # noqa: E402  203 批：幂等写，时间戳=内容最后变化

TIERS = ("blocking", "nightly", "ondemand", "build", "tool")

# tier 归属人工初判（194 批）；guards 一句话＝它守什么。按脚本名排序便于 diff。
CURATED = {
    # ---- bazi/dev_tools ----
    "bazi": {
        "check": ("blocking", "两科总闸：全量编排+基线比较"),
        "golden": ("blocking", "40 例结论级指纹（机械+措辞）漂移看门狗"),
        "regression": ("blocking", "5 例手写出生时刻机械断言"),
        "eval_selftest": ("blocking", "评分器九场景校准"),
        "eval_unique_keys": ("ondemand", "考点折叠量尺（207 批更正：从未挂闸，194 批误标 blocking——一致性断言自抓）"),
        "check_case_dupes": ("blocking", "案例考点查重（#39 冗余防线）"),
        # 565 批：新器自落库即入表（511 批「未分类」教训）。只读工具、不进 check.py、不新增门号。
        "mine_dts_candidates": ("ondemand", "《滴天髓阐微》命造块机器认定→未开卷候选池（565 批：513 个四柱块中按关键词锚定＋四柱/原话/日主/月支四道机械校验认 15 案，与在册案例同四柱者剔除；只登记书证与强度档，不写 expected）"),
        "verify_dts_candidates": ("ondemand", "《滴天髓阐微》候选池同源复验（565 批：15 案引文逐字回底本＋四柱可复算＋归类可复算＋无 expected/verdict 反推＋未开卷（open_result 须 null）＋预注册必备＋与在册案例零同四柱；13 类内存负例，真盘零写入）"),

        # 566 批：新器自落库即入表（511 批「未分类」教训）。只读工具、不进 check.py、不新增门号。
        "mine_shenfeng_candidates": ("ondemand", "《神峰通考》命例→未开卷候选池（566 批：行首四柱＋断语体例，程序化提取 157 案（不可还原四柱与同断语重复者剔除）；四柱可复算、标签（格局后缀／性别／词表命中）机械抽取、不写 expected；与在册及滴天髓池三方去重）"),
        "verify_shenfeng_candidates": ("ondemand", "《神峰通考》候选池同源复验（566 批：157 案引文逐字回底本＋四柱/标签可复算＋无 expected/verdict 反推＋未开卷＋预注册必备＋三方零同四柱；13 类内存负例，真盘零写入）"),
        "mine_qianli_candidates": ("ondemand", "《千里命稿》命例→未开卷候选池（859 批：行首四柱＋紧随断语行体例，程序化提取 74 案入池、29 项阻塞；只登记逐字引文、四柱、断语、固定词表标签与真实时刻重建值，不写 expected/verdict/用神）"),
        "verify_qianli_candidates": ("ondemand", "《千里命稿》候选池同源复验（859 批：74 案引文逐字回底本＋四柱/标签可复算＋日期由内核历法反算＋无 expected/verdict 反推＋未开卷 open_result=null＋与在册及既有池零同四柱；18 类内存负例，真盘零写入）"),

        # 568 批：一次性开卷器，同批入表（511 批「未分类」教训）。--open 只许一次，--verify 挂 CI。
        "open_candidate_pools": ("ondemand", "八字候选池一次性开卷（568 批：主指标＝引擎 strength.strength ↔ 书载强度档；n<30 只报逐例红绿、aggregate 恒 null；开封只此一次、判卷痕迹与 result_sha 双指纹可验；5 类内存负例，真盘零写入）"),

        # 574／575 批四器（应期候选池三件＋排序探针）属**六爻**器具，原误登在本（八字）字典；
        # 577 批已按实移入 liuyao 字典并补登，此处不再重复（重复登记会让地图报「表中有序实无」）。

        # 569 批：新器自落库即入表（511 批「未分类」教训）。只读/构建器、不进 check.py、不新增门号。
        "build_dts_manual_candidates": ("ondemand", "《滴天髓阐微》人工认定版候选池构建器（569 批：12 条主语不明的旺衰逐条人工认定，档位＋逐字原话＋理由；池内容须与「源池 + 人工表」逐字节一致，片段逐字在构建时即断言）"),
        "verify_dts_manual_candidates": ("ondemand", "《滴天髓阐微》人工认定池同源复验（569 批：与「源池 + 人工表」一致、原话逐字、理由齐备、无 expected/verdict 反推、开卷记录结构与只许一次、三方零同四柱；8 类内存负例，真盘零写入）"),

        # 571 批：新器自落库即入表（511 批「未分类」教训）。只读诊断器、不进引擎输出、不新增门号。
        "book_strength_probe": ("ondemand", "原书档诊断器（571 批：按《滴天髓阐微》根元/印护/忌神克泄/从格重算日主旺衰，只读；实测 12 案命中 5/12 弱于引擎档 7/12，故不接线；5 类自检，真盘零写入）"),

        # 578 批（八字·古籍深度挖掘第四轮）：新器自落库即入表。只读/构建器、不进 check.py、不新增门号。
        "book_coverage": ("ondemand", "书源引用覆盖度可复算台账（578 批：24 份在盘底本按文件分列指针被引行/精确引/书名引/案例归属，--write 生成台账、--reconcile 逐格对账防快照漂移；5 类内存负例，真盘零写入）"),
        "check_verdict_text": ("ondemand", "verdicts.json 的 text 字段逐字回验（578 批：465 批 [12] 门只验 quote/full_quote/cond_quote/verse_quote，格局三条 text 在盲区；本器验 locator+所本+底本在册+逐字/异文只差一字，并守 _meta 不复活『原书全文未入库』假事实与『值=书源句逐字』假口径；10 类内存负例）"),
        "check_warnings_lineage": ("blocking", "warnings 码表 + 版本血缘门（[48]；808 批新增）：码表 code 唯一／severity 枚举／含义非断语词，analyze 三键齐备、版本哈希可复现、chart 不扩面、两次运行一致"),
        "check_time_input": ("blocking", "时间输入门（[49]；816 批新增）：农历转换锚点／闰月歧义拒绝／真太阳时缺参与越界／跨日标注／未知时辰不伪造时柱；默认公历路径不带 time_input 块"),
        "gen_solar_terms": ("ondemand", "节气时刻表生成器（2026-11-24 时间边界批）：由 sxtwl 生成 1900–2100 北京整秒表 data/solar_terms/；--write 落表；离线、不回写系统时区"),
        "check_case_isolation": ("blocking", "铁律二：解读路径不得触案例库"),
        "check_regex_lists": ("blocking", "正则字符类 list 展平审计（209 批：§二 静默全盲规矩的核对版）"),
        "check_case_pillars": ("blocking", "命例基准自洽（expected 四柱可反算）"),
        "check_cli_encoding": ("blocking", "中文 CLI 编码红线（cp936 行为面）"),
        "check_dayun_cases": ("blocking", "行运见证集回验"),
        "check_determinism": ("blocking", "三 seed 行为一致＋集合 join 静态扫"),
        "check_dim_lock": ("blocking", "维度适用数锁（shensha/dayun 台账双向）"),
        "check_dim_surface": ("blocking", "评测维↔报告面同名同义＋17 小节登记"),
        "check_doc_refs": ("blocking", "文档活引用可达性（死指针判红）"),
        "check_house_conventions": ("blocking", "§三 house 规矩核对版（211 批：版本名/绝对路径/scratch/产物四判据）"),
        "check_feedback": ("blocking", "现实反馈通道 schema/孪生一致"),
        "check_hidden_stems": ("blocking", "藏干独立出处回验"),
        "check_pillar_laws": ("blocking", "排盘入参历法自洽"),
        "check_rule_evidence": ("ondemand", "八字规则原文、异文与执行依据复核（根 CI）"),
        "check_rule_registry": ("blocking", "规则注册表书源/impl 指针回验"),
        "check_layer_contract": ("blocking", "分层契约：四段键白名单＋禁边表（[32]；312 批补登记）"),
        "check_source_readings": ("blocking", "书证引文逐字回验（源L行号）"),
        "check_source_provenance": ("blocking", "底本完整性门：sha256/bytes/chars/lines＋扩展统计（ganzhi_pairs/tables/headings）＋元数据（page_count/eol_on_disk/sha256_lf_text）＋已登记双口径行数须与在盘底本逐项相符，台账表（含干支对/标题列）同源（[42]；433 批新增，442–445 批扩）"),
        "corpus_reports": ("blocking", "多盘并集接线闸（[8]；缺件自愈）——207 批更正 tier：实为挂闸门"),
        "corpus_wiring_report": ("blocking", "语料进没进报告的接线读数（挂 [8] 系；207 批更正）"),
        "verdict_audit": ("blocking", "断语外置审计 [16]（207 批更正 tier：实为挂闸门）"),
        "feedback_store": ("tool", "现实反馈落盘通道（在册 0）"),
        "sync_tiaohou_engine": ("blocking", "调候表↔data 同步门（§四.6 --check 挂闸；207 批更正）"),
        "sync_nayin_engine": ("blocking", "纳音表↔data 同步门（§四.6 --check 挂闸；207 批更正）"),
        "diff_tiaohou_vs_head": ("ondemand", "改表前后逐格对拍范式"),
        "baselines": ("ondemand", "八字判断维×常数基线配对对照（187 批 A3 读数器）"),
        "audit_qtbj_batch": ("ondemand", "全局八字批审计一次性器"),
        "audit_tiaohou_gap": ("ondemand", "调候空档审计一次性器"),
        "build_bazili_cases": ("build", "bazili 案例构建"),
        "check_xiang": ("blocking", "象层门：宫位/六亲/脏腑三象齐备且带出处、六亲按性别分野、象层禁倒灌评分（[39]；362 批新增）"),
        "check_expected_coverage": ("blocking", "expected 受控字段覆盖生存线（[40]；419 批六爻事故的八字面复刻防护；420 批新增）"),
        "check_level_boundary": ("blocking", "层次边界门（[45]；767 批新增）：expected 无层次类键／神峰两造不得按 pillars 入评分集／破格期望 ≥2"),
        "run_all_tests": ("blocking", "全测面执行器（[46]；768 批新增）：161 个 *_test.py 并发跑，任一红即判门红"),
        "check_case_quotes": ("blocking", "案例引文逐字性门（source_quote 回书源逐字；不可路由/夹注段逐条披露；豁免册自洽：case_names⊆ids／未披露 id 判红；430 批恢复旧 [1k]，446 批扩）"),
        "check_expected_transcription": ("blocking", "expected 誊抄静态门（[47]；805 批新增）：A 书证逐字回验／B 书载真值＋十神/藏干/调候/大运方向定义表复算／C 枚举合法；未在册字段披露不判红；变异实验「改一位」类事故的静态闸"),
        "expected_tx_core": ("tool", "誊抄门共用引擎骨架（805 批；devkit 单一真源分发产物，非独立闸门；归一规则/统计/selftest 形态两科同构）"),
        "xiang_coverage": ("nightly", "象层覆盖读数器（只报有没有出，不报准不准；362 批新增）"),
        "build_dts_corpus": ("build", "滴天髓语料构建"),
        "build_tiaohou": ("build", "调候语料构建"),
        "build_tiaohou_cases": ("build", "调候案例构建"),
        # 337 批 A5-1：把存量未分类项按实登记（不删并不；只让地图不再报"未分类"）
        "build_dts_cases": ("build", "滴天髓案例构建"),
        "build_t2s_table": ("build", "繁简对照表构建（t2s_table.json）"),
        "build_siku_dz": ("build", "四库本转校订件（[43] 以 --check 消费；439 批挂上）"),
        "fetch_siku_sanming": ("build", "《三命通会》四库本抓取（外部三命通会会话）"),
        "diff_siku_sanming": ("ondemand", "四库本↔dz 本逐章对拍（外部三命通会会话）"),
        "scan_siku_gaps": ("ondemand", "四库本缺口扫描（外部三命通会会话）"),
        # 511 批：499 批新增的跨版本对拍器从未入表，地图一直报「未分类」（观测器，非 blocking）。
        "cross_version_collate": ("ondemand", "跨版本窗口对拍（499 批新增；观测非 blocking，只报分歧率不改判）"),
        # 943 批：版本择优台账门＋它的对勘内核（两者都是 devkit/shared 分发件，落库即入表——
        # 511 批「新增的东西没人认领」的地图教训）。旧的 40 字定步长窗口器已下线，改由台账门重算。
        "check_edition_register": ("blocking", "版本择优台账门（[50]；943 批新增）：每份 data/sources/*.txt 恰好登记一次，版本／择优理由／转录链（dual·fragment·single）齐备，单链与参照不足必写 single_chain_risk，双链覆盖率与现场重算差 >0.01 判红"),
        "collate_editions": ("tool", "版本对勘共享内核（943 批；devkit 单一真源分发产物，无独立闸门）：k=20 gram 双向覆盖率＋分歧段定位＋zhconv 折简且护住「乾」"),
        "__init__": ("tool", "包标记"),
    },
    # ---- liuyao/dev_tools ----
    "liuyao": {
        "check": ("blocking", "两科总闸：全量编排+基线比较"),
        "golden": ("blocking", "288 例指纹（含 193 批扩入的 conclusion 层）"),
        "hexagram_check": ("blocking", "爻序 P0 看门狗（23 断言）"),
        "outcome": ("blocking", "现实回填统计出口（Wilson/n<30 拒判；195 批划界：不写封存）"),
        "feedback_store": ("blocking", "应期反馈记录存储（一键闭环落盘；195 批划界：判卷归 prospective）"),
        "feedback_report": ("blocking", "反馈汇总口径门（check 362 行 import 消费；207 批更正 tier）"),
        "style_check": ("blocking", "CSS 类名有定义（报告面）"),
        "refactor_guard": ("ondemand", "零指纹漂移验收器"),
        # 656 批：641 批新建的 288 行金标准逐行指纹导出/比器自落库起未入表，地图长期报「未分类」。
        "ab_golden": ("ondemand", "金标准 288 行逐行指纹导出/比对（641 批；--out 导快照、--diff OFF ON 逐行差；只读不写引擎）"),
        "audit_readout_alignment": ("ondemand", "D2／D7 台账现算器（917 批）：只读复算五例 expected.verdict、空占题与旧六字段零基准；--check 不齐即非零，--selftest 4 条合成负例"),
        "check_bing_yao": ("blocking", "日辰并爻唯一性守卫（[27]）"),
        "check_warnings_lineage": ("blocking", "warnings 码表 + 版本血缘门（[53]；808 批新增）：码表 code 唯一／severity 枚举／含义非断语词，analyze 三键齐备、版本哈希可复现、chart 不扩面、两次运行一致"),
        # Phase D（2026-11-23）：生成叙述绝对化措辞门。集成批实测 0.007s（real run），
        # 归快档、接进 check.py [54]，tier=blocking；--selftest 六类负例自证。
        "check_certainty_language": ("blocking", "生成叙述绝对化措辞门（[54]；Phase D 集成批接快档）：只扫断语/模板 JSON 生成叙述字段，引文字段名白名单跳过，在册 B 词条登记豁免；绝对化措辞判红，--selftest 六类负例"),
        # 2026-11-24 技术修复：纳甲表文档同步器，--check 对账内核/书源、--write 回填 references；ondemand 不接门禁链。
        "sync_najia_reference": ("ondemand", "纳甲地支表参考文档同步器（2026-11-24 P1）：从内核 NAJIA_BRANCHES 生成 najia_rules.md 五张地支表，与全书 L480-483／正宗 L229-237 机读核对；--check 漂移判红、--write 回填；禁手抄"),
    "check_case_isolation": ("blocking", "铁律二静态扫描"),
        "check_regex_lists": ("blocking", "正则字符类 list 展平审计（209 批：§二 静默全盲规矩的核对版）"),
        "check_case_selfconsistency": ("blocking", "案例日辰/应期自引书文自洽"),
        "check_cli_encoding": ("blocking", "中文 CLI 编码红线"),
        "check_doc_refs": ("blocking", "文档活引用可达"),
        "check_house_conventions": ("blocking", "§三 house 规矩核对版（211 批：版本名/绝对路径/scratch/产物四判据）"),
        "check_fangwei": ("blocking", "方位层还出书自断"),
        "check_fixture_invariants": ("blocking", "fixture 声明干支/卦名可算"),
        "check_rule_evidence": ("ondemand", "六爻规则原文、进退与期限依据复核（根 CI）"),
        "check_rule_registry": ("blocking", "注册表 verified/impl 指针回验＋千金赋统计块/五态词表/registry 列表/逐联书源回指（447/457 批扩）"),
        "check_layer_contract": ("blocking", "分层契约：四段键白名单＋禁边表（[32]；312 批补登记）"),
        "check_judgment_table": ("blocking", "判定表：9 格／书证逐字／覆写表随码动（[33]；314 批新增）"),
        "check_expected_coverage": ("blocking", "expected 书证覆盖生存线（[38]；344 批新增，425/426 批扩到 8 个案例文件）"),
        "check_xiang": ("blocking", "象层门：象目带出处／类别随题类联动／象层禁倒灌评分（[39]；362 批新增）"),
        "xiang_coverage": ("nightly", "象层覆盖读数器（只报有没有出，不报准不准；362 批新增）"),
        "check_bond_polarity": ("blocking", "合绊极性门：同一条合在 step4／step5 不得反号、动用神逢合不得加分（[40]；364 批新增）"),
        "check_prose_readings": ("blocking", "prose 吉凶书证门：非空吉凶须本案断语段逐字书证、册↔案例↔分片同源（[41]；422 批新增）"),
        "check_source_provenance": ("blocking", "底本完整性门：sha256/bytes/chars/lines＋扩展统计（ganzhi_pairs/tables/headings）＋元数据（page_count/eol_on_disk/sha256_lf_text）＋已登记双口径行数须与在盘底本逐项相符，台账表（含干支对/标题列）同源（[42]；433 批新增，442–445 批扩）"),
        "check_case_source_hashes": ("blocking", "案例层源哈希门：案例 JSON 的元哈希/每例哈希须与在盘底本一致（[43]；438 批新增）"),
        "check_cases_expected_stability": ("blocking", "取用基准稳定性门（[50]）：use_god／use_god_branch"
                                        "由非空变空即判红，守「重建构建器静默清空人工回填值」这条 692"
                                        "实测事故。693 批新增。"),
    "check_use_god_pairs": ("blocking", "取用支须在卦上门（[49]）：带支的案例，其支必须属本卦六爻或本宫"
                            "首卦同位（伏神）；孤支判红。692 批新增，首跑即抓到 11 例半基准。"),
    "check_expected_transcription": ("blocking", "expected 誊抄静态门（[52]；805 批新增）：A 书证逐字回验／B 书载真值＋纳甲支/卦宫/三合/六神定义表复算／C 枚举合法；未在册字段披露不判红；变异实验「改一位」类事故的静态闸"),
    "expected_tx_core": ("tool", "誊抄门共用引擎骨架（805 批；devkit 单一真源分发产物，非独立闸门；归一规则/统计/selftest 形态两科同构）"),
    "check_rule_sources": ("blocking", "压档规则书源指针门：每条 cap 规则须有 book＋`<文件>:<行号>` 且文件在库、行号在界、该行非空（形式上拦章名/越界/缺文件；语义错指针须人工回读）（[48]；685 批新增）"),
    "run_all_tests": ("blocking", "全测面执行器（[51]；769 批新增）：9 个测试（8 个 *_test.py＋thinking_chain_tests.py）并发跑，任一红即判门红"),
        # check_docs_index 于 A0-5（331 批）上提到 devkit/root/：不再是六爻 dev_tools 的脚本，
        # 故本表删条目（"表中有序实无"从此不再报它）；门本身仍在 CI 的 root-gates 里跑。
        "check_test_sentinel": ("blocking", "考卷哨兵：只给红绿／阈值单调／开卷记账（[34]；315 批新增）"),
        "check_source_readings": ("blocking", "书证逐字回验（含代码注释）"),
        "check_verdict_external": ("blocking", "结构层断语外置审计（§一.1：判语字面量零回潮＋0 文件守卫＋verdict_texts/scripts_labels 目录无非空值；210/452 批）"),
        "check_split_ledger": ("blocking", "分片排除理由可字面重跑"),
        "check_verdict_coherence": ("blocking", "判词与得分同档"),
        "check_yingqi_information": ("blocking", "候选池信息量红线（防铺量涨分）"),
        "check_yingqi_scoring": ("blocking", "E 类评分口径双向守卫（[26]）"),
        "prospective": ("blocking", "前瞻封存哈希链判卷通道（[28]，在册 0；195 批划界：唯一封存判卷面）"),
        "harvest_verifications": ("nightly", "古籍自验盘点册构建（观察册）"),
        "graduate_verifications": ("nightly", "自注毕业三态台账（观察册）"),
        "use_god_coverage": ("nightly", "用神来源矩阵"),
        "judge_shadow": ("ondemand", "判定器影子对拍：现行/判定器/书载三方方向（317 批；不改判）"),
        "diff_jingshi_vs_core": ("ondemand", "京氏传↔内核逐格对拍"),
        "diff_shangzhan_vs_core": ("ondemand", "尚占↔内核逐格对拍"),
        "fetch_huozhulin_cases": ("build", "火珠林采集管道（通道活：评分 2<5 未入集/定性 5 在册；196 批 selftest 八件证网无盲）"),
        "fetch_wikisource_cases": ("build", "维基文库案例采集管道"),
        "fetch_zengshan_dz_cases": ("build", "《增删卜易》dz 底本案例采集管道（329 批新增，散文体卦画）"),
        "build_extra_dimensions": ("build", "额外评分维构建"),
        "build_question_use_gods": ("build", "问题→用神词典构建"),
        "build_use_god_rules": ("build", "用神法则表构建"),
        "build_usegod_position": ("build", "用神位置表构建"),
        "build_yingqi_set": ("build", "应期基准集构建"),
        "build_yiin_cases": ("build", "《易隐》dz 底本案例构建（337 批 A5-1 按实登记）"),
        "build_zengshan_dz_cases": ("build", "dz 底本案例构建（八道门）"),
        "build_bushi_zhengzong_cases": ("build", "《卜筮正宗》dz 表格式案例构建（408 批；八道门＋同案去重）"),
        # 548 批：§四 入册授权把两候选池转建为评分集，建器同批入表（511 批「未分类」教训）。
        # tier=build 与 build_yiin_cases 同档；带 --selftest（确定性变换自证）／--check（同源复验，
        # 接进 check.py [46] 同步门），与 build_yiin_cases 同构。
        "build_yilin_buyi_cases": ("build", "易林補遺候选池→可评分案例构建（548 批：七案转建 yilin_buyi_holdout；月序转月支／动爻派生／垢→姤归一；--selftest＋--check）"),
        "build_bushi_quanshu_cases": ("build", "卜筮全书候选池→可评分案例构建（548 批：八案中五案转建 bushi_quanshu_holdout，缺月支三案不入册；--selftest＋--check）"),
        "ablation": ("ondemand", "规则消融台架（182 批/186 扫掠，配对 McNemar）"),
        "abstain_report": ("ondemand", "弃权分型读数（191 批结案器）"),
        "baselines": ("ondemand", "一行规则基线×引擎对照（读数器）"),
        "build_adjudications": ("nightly", "流派裁决表构建（逐字回验）"),
        "rank_experiment": ("ondemand", "名次键预注册实验（一次性报数器）"),
        "tianhou": ("ondemand", "占天候台架（真实运行待授权）"),
        "triage_partials": ("nightly", "partial 机械预分诊（202 批：B 路与 recheck 词袋同源，15 速裁/8 真分歧并排/5 兜底/35 结案候选，不改判）"),
        "readout_ledger": ("nightly", "读数对账台（200 批：登记值 vs HEAD 重放值逐位核对，×＝分家立案）"),
        "recheck_restorable": ("nightly", "restorable 双解析器共识复核（201 批：10 共识/8 分歧标字段；202 批与分诊 B 路共用词袋=器内口径唯一）"),
        "draft_candidates": ("nightly", "共识→入册候选草稿器（204 批：10 候选含 dup 点名/question 开口，不进册不评分）"),
        "version_collate": ("ondemand", "两抄本源级对拍（185 批冲突率）"),
        # 943 批：版本择优台账门＋共享对勘内核（devkit/shared 分发件，落库即入表）。
        # 六爻侧双链只火珠林一部成立，增删／卜筮正宗／黄金策按 fragment 登记并写明风险。
        "check_edition_register": ("blocking", "版本择优台账门（[55]；943 批新增）：每份 data/sources/*.txt 恰好登记一次，版本／择优理由／转录链（dual·fragment·single）齐备，单链与参照不足必写 single_chain_risk，双链覆盖率与现场重算差 >0.01 判红"),
        "collate_editions": ("tool", "版本对勘共享内核（943 批；devkit 单一真源分发产物，无独立闸门）：k=20 gram 双向覆盖率＋分歧段定位＋zhconv 折简且护住「乾」"),
        "window_report": ("ondemand", "top-k 覆盖曲线读数器"),
        # 535 批：B 轻门 reconcile 器——README 关键数字↔readout_ledger 真值对账（21 项），挂 CI root-gates；
        # 与 window_report 同属「声明↔数据」对账家族，故 tier 同为 ondemand（非 check.py blocking、非 nightly）。
        "readme_reconcile": ("ondemand", "README 关键数字↔readout_ledger 真值对账（535 批 B 轻门，挂 CI root-gates；21 项）"),
        # 897 批：同案重复与跨片泄漏报表（只读）。与 readme_reconcile/window_report 同属
        # 「声明↔数据」对账家族，tier=ondemand、不进 check.py（守 528 约定不新增门号）。
        # 901 批：引文归属核查报表（只读）。同为「声明↔数据」对账家族：把册内引文里
        # 「前面已排过一整卦」的条目列出来供逐例核归属，tier=ondemand、不判红、不进 check.py。
        "report_quote_scope": ("ondemand", "引文归属核查报表（901 批：六爻项 >12 提示引文前已有整卦，供核引文是否属本案例那一卦；--selftest 单卦不提示/双卦提示正负例）"),
        "report_duplicate_cases": ("ondemand", "同案重复与跨分片泄漏报表（897 批：指纹=本卦/变卦/动爻/日期，确凿重复=题面归一相同；--scores 内存重算去重前后读数，零写入；--selftest 三类负例）"),
        # 537 批：静卦增强回归守卫——逐静卦断言 advanced_analysis 含 enhance_reading 经典增强签名键，
        # 536 类「静默吞异常→增强段缺失」缺陷的常驻齿，挂 CI root-gates（守 528 约定不新增 check.py 门号）。
        "static_enhancement_guard": ("ondemand", "静卦增强回归守卫（537 批：逐静卦 advanced_analysis 经典增强签名键在场，536 缺陷态即缺失；--selftest 注入空增强判红有齿）"),
        # 542 批：新器自落库即入表（511 批「未分类」教训）。挂 CI root-gates、不进 check.py，
        # 与 535/537 批同型故 tier=ondemand 非 blocking；守 528 约定不新增门号。
        "verify_yilin_candidates": ("ondemand", "《易林補遺》L1279 候选池同源复验（542 批：7 案引文逐字回底本＋ID 零泄漏进评分集＋无 expected 反推＋开卷状态合法；10 类内存负例，真盘零写入）"),
        # 546 批：新器自落库即入表（511 批「未分类」教训）。挂 CI root-gates、不进 check.py，
        # 与 535/537/542/543 批同型故 tier=ondemand 非 blocking；守 528 约定不新增门号。
        "verify_bushi_candidates": ("ondemand", "《卜筮全书》候选池同源复验（546 批：8 案引文逐字回底本对应行＋ID 零泄漏进评分集＋无 expected 反推＋5 项 excluded 带《黄金策》承袭同案证据；11 类内存负例，真盘零写入）"),
        # 543 批：一次性开卷器，同批入表（511 批教训）。--verify 只读挂 CI，--open 只许一次。
        "open_yilin_candidates": ("ondemand", "易林候选池机读重建＋一次性开卷（543 批：卦名归一化／月序转月支／动爻反推变卦全归代码；top-1 逐例红绿、n<30 不出率值、7 类负例）"),
        # 547 批：一次性开卷器，同批入表（511 批教训）。--verify 只读挂 CI，--open 只许一次；
        # 与 open_yilin_candidates 同构（546 批 bushi 候选池机械重建＋top-1 逐例判卷）。
        "open_bushi_candidates": ("ondemand", "卜筮全书候选池机读重建＋一次性开卷（547 批：卦名归一化／月序转月支／动爻反推变卦全归代码；top-1 逐例红绿、n=2<30 不出率值、7 类负例）"),
        # 564 批：新器自落库即入表（511 批「未分类」教训）。挂 CI（558 批 root-gates 已下线，
        # 改由 CI 工作流直呼，只读、不进 check.py，不新增门号）。
        "verify_bushi_paiyan_candidates": ("ondemand", "《卜筮全书》占验段候选池同源复验（564 批：8 案引文逐字回底本对应行＋行锚可达＋无 expected／verdict／yingqi 反推＋未开卷（open_result 须 null）＋预注册必备＋ID 零泄漏进分片＋与在册案例按「干支日＋卦名」零同案；12 类内存负例，真盘零写入）"),
        # 577 批（六爻·古籍深度挖掘第五轮）：新器自落库即入表（511 批「未分类」教训）。
        # 只读报表／对账器，不进 check.py，不新增门号。
        "book_coverage_report": ("ondemand", "古籍被引覆盖只读报表（577 批：12 部底本同名双底本合并、_dz 优先；带书名源L＋同行承接＋案例 provenance 行锚；--json 落 data/cache、--selftest 验同行承接/区间展开/未登记书名不计数；真盘零写入）"),
        "use_god_two_present_audit": ("ondemand", "用神两现六例逐案对账（577 批：书取支/引擎支/一致性/书取之理；实测『世先于应』净负（holdout 90.2→88.7）故不接线；--selftest 验计数口径；真盘零写入）"),
        # 577 批补登记：574／575 批四器落库时误入 bazi 字典／未入表，地图连续两批报「未分类」。
        # 按实归位（六爻器具），不改任何实现、不接线。
        "build_bushi_yingqi_candidates": ("build", "《易冒》系应期候选池构建器（574 批：扫 12 部底本取「两干支日＋卦名＋应期标记」17 行，程序化切句、应期支须逐字在引文内；不写 expected／吉凶方向）"),
        "verify_bushi_yingqi_candidates": ("ondemand", "应期候选池只读复验（574 批：底本哈希／引文逐字／应期支在引文／无 expected／未开卷／预注册齐备；4 类内存负例，真盘零写入）"),
        "open_bushi_yingqi_candidates": ("ondemand", "应期候选池一次性开卷（574 批：判卷痕迹＋result_sha 双指纹；n=16<30 aggregate 恒 null；--verify 挂 CI）"),
        "yingqi_order_probe": ("ondemand", "应期排序口径离线试验（575 批：七种排序口径×16 案对比；最高 4/16、候选覆盖 9/16，n=16 太小不构成结论故不接线；只读不改引擎不动读数；4 类自检）"),
        "governance_map": ("tool", "本器：治理地图生成"),
        "stable_write": ("tool", "观察册幂等写共享模块（203 批：时间戳=内容最后变化，杜绝空转脏文件）"),
        "sweep_selftests": ("nightly", "器具全体检扫描器（213 批：声明面 53 器具逐真跑，注入损坏负例即体检；自身与编排器豁免；242 批增 rc×输出互验与 classify 五态）"),
        "check_raise_regression": ("nightly", "--raise 回归守卫（244 静态双钉+六爻秒档；246 八字慢档=入口拒绝守卫+失败零副作用——两科病防在不同层）"),
        "adjudication_brief": ("nightly", "待裁简报生成器（226 批：六册汇编一页 81 事项，纯装配零新判断、决策勾选不授权）"),
        "batchnum_audit": ("ondemand", "批次号标题级体检（230 批常设化：唯一+单调，锚与字符类教训铸成 fixture；审计非门）"),
        # 511 批：ontology 三件自建图起就在库，却从未入表——地图连续多批报「未分类」，无人回改。
        # 按实登记（不接线、不删并）：check_ontology 是看门狗但没挂进 check.py，只能手工跑。
        "check_ontology": ("blocking", "易学图谱本体看门狗：孤儿／父链到根／幽灵引用／engine_impl 锚定（511 批登记，512 批接线进 check.py [44]）"),
        "ontology_subgraph": ("tool", "图谱 AI subgraph 检索出口（按 kid 取概念上下文；511 批登记）"),
        "render_ontology": ("build", "图谱人读卡片生成器（docs/ONTOLOGY-CARDS.md；511 批登记）"),
        "__init__": ("tool", "包标记"),
    },
}


def scan_disc(disc: str, curated: dict, dev_dir: Path, check_py: Path):
    rows, unclassified = [], []
    gate_text = check_py.read_text(encoding="utf-8", errors="replace") if check_py.exists() else ""
    for p in sorted(dev_dir.glob("*.py")):
        stem = p.stem
        src = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r'"""[ \t]*\n?(.{0,72})', src)
        desc = (m.group(1).strip() if m else "")[:72]
        # 挂闸两源（207 批）：子进程路径字面量 OR 模块 import——只查其一会把
        # `from feedback_store import ...` 这类真闸门读成未挂（实测漏报两例）。
        in_check = (('dev_tools/%s.py' % stem) in gate_text
                    or re.search(r"\b(?:import|from)\s+%s\b" % re.escape(stem), gate_text) is not None)
        if stem in curated:
            tier, guards = curated[stem]
        else:
            tier, guards = "UNCLASSIFIED", ""
            unclassified.append(p.name)
        rows.append({"script": p.name, "tier": tier, "guards": guards,
                     "run_by_check_py": in_check, "doc": desc})
    ghost = [k for k in curated if not (dev_dir / (k + ".py")).exists()]
    return rows, unclassified, ghost


def build(strict=False) -> int:
    out = {"schema": "yi-governance-map/1", "tiers": list(TIERS),
           "_policy": "三档定义见根 GOVERNANCE.md；blocking→ondemand 降档须连续一季 0 判红且负例仍可跑，逐批执行；新门仍按 §四.8 负例自证。",
           "disciplines": {}}
    rc = 0
    for disc in ("bazi", "liuyao"):
        dev = ROOT / disc / "dev_tools"
        rows, unc, ghost = scan_disc(disc, CURATED[disc], dev, ROOT / disc / "dev_tools" / "check.py")
        # 一致性断言（第两百零七批）：tier 定义的机器化。分两级是诚实的分层：
        # 硬断言 blocking⇒被 check 引用（漏引用＝假闸门，--strict 判红）；
        # 软清单 引用⇏blocking（被 required 存在性清单提及但未执行属合法形态——
        # bazi diff_tiaohou_vs_head 实例——但清单内容入账，冒出没见过的条目账台即红）。
        bnl = [r["script"] for r in rows if r["tier"] == "blocking" and not r["run_by_check_py"]]
        lnb = sorted(r["script"] for r in rows if r["run_by_check_py"] and r["tier"] != "blocking")
        from collections import Counter
        tc = Counter(r["tier"] for r in rows)
        out["disciplines"][disc] = {"count": len(rows), "by_tier": dict(tc),
                                    "unclassified": unc, "curated_but_missing": ghost,
                                    "tier_link_violations": {"blocking_not_referenced": bnl,
                                                            "referenced_not_blocking": lnb},
                                    "rows": rows}
        dst = ROOT / disc / "docs" / "GOVERNANCE-MAP.json"
        write_stable(dst, out["disciplines"][disc])
        print("%s：%d 脚本｜blocking %s｜nightly %s｜ondemand %s｜build %s｜tool %s"
              % (disc, len(rows), tc.get("blocking", 0), tc.get("nightly", 0),
                 tc.get("ondemand", 0), tc.get("build", 0), tc.get("tool", 0)))
        if unc or ghost:
            print("  × 未分类 %r｜表中有序实无 %r" % (unc, ghost))
            rc = 1 if strict else rc
        if bnl:
            print("  × %s blocking 未挂闸（假闸门）：%r" % (disc, bnl))
            rc = 1 if strict else rc
        if lnb:
            print("  · %s 被引用但非 blocking（存在性引用合法，清单已入账）：%r" % (disc, lnb))
    print("（本批只出地图，不删并不；降档候选＝nightly/ondemand 中连续一季零判红者，逐批走 §四）")
    return rc


def selftest() -> int:
    fails = []
    fails.append("注入损坏")  # noqa
    with tempfile.TemporaryDirectory(prefix="yi_gov_st_") as td:
        tdp = Path(td)
        dev = tdp / "dev_tools"
        dev.mkdir()
        (dev / "known.py").write_text('"""已知器。"""\n', encoding="utf-8")
        (dev / "lonely_gate.py").write_text('"""声称挂了闸其实没有。"""\n', encoding="utf-8")
        (dev / "brand_new_thing.py").write_text('"""新来的没人认领。"""\n', encoding="utf-8")
        check = tdp / "runner_check.py"          # 编排器不放进被扫描目录，否则自己变未分类
        # 运行时拼出完整字面量写入临时文件：本 .py 源码任何处（含注释）都不出现
        # 「dev_tools/known 加后缀」的全文——[11] 把带斜杠串当路径声明，194 批首跑即抓，
        # 夹具与产品同规矩。
        token = "dev_tools/known" + ".py"
        check.write_text("x = %r\nimport lonely_gate\n" % token, encoding="utf-8")
        rows, unc, ghost = scan_disc("t", {"known": ("blocking", "x"),
                                           "lonely_gate": ("ondemand", "y"),
                                           "vanished": ("tool", "z")}, dev, check)
        if unc != ["brand_new_thing.py"]:
            fails.append("未分类显形错：%r" % unc)
        if ghost != ["vanished"]:
            fails.append("幽灵条目（表里有实无）显形错：%r" % ghost)
        if not any(r["script"] == "known.py" and r["run_by_check_py"] for r in rows):
            fails.append("run_by_check 关联失效（子进程字面量源）")
        if not any(r["script"] == "lonely_gate.py" and r["run_by_check_py"] for r in rows):
            fails.append("import 源关联失效（模块 import 也须算挂闸，207 批）")
        # 一致性断言的负例：blocking 却没被任何一种源抓到
        fake = [dict(r) for r in rows]
        # 把 known 的关联关掉——blocking 且无关联必须显形
        for r in fake:
            if r["script"] == "known.py":
                r["run_by_check_py"] = False
        bnl = [r["script"] for r in fake if r["tier"] == "blocking" and not r["run_by_check_py"]]
        if bnl != ["known.py"]:
            fails.append("blocking未挂闸负例未显形：%r" % bnl)
    real_rc = build(strict=True)
    if fails:
        print("× selftest：" + "；".join(fails))
        return 1
    # 361 批：真实 strict 扫描的 rc 此前只打印、不返回——真仓出现未分类/幽灵/blocking
    # 未挂闸时 selftest 照样退 0，「自证」因此不可信。真实扫描失败必须传播出去。
    if real_rc != 0:
        print("× selftest：真实仓 strict 扫描 rc=%s（未分类/幽灵/挂闸不一致），负例过不代表本图可用" % real_rc)
        return real_rc
    print("√ selftest：未分类/幽灵/双源关联/挂闸硬断言 负例全过；真实扫描 strict rc=0")
    return 0


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="治理地图生成器（E2 第一半）")
    ap.add_argument("--strict", action="store_true", help="未分类/幽灵条目即 rc=1")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    return build(args.strict)


if __name__ == "__main__":
    raise SystemExit(main())
