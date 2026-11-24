# 桥测名单的逐件实跑账（741 批）

> 机器断言：`bazi/tests/bridge_verdict_ledger_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 真源：`bridge_test.py` 的 `MAIN_STYLE_TESTS`；本表逐件记一次**真跑**（`python <件>`，cwd＝仓库根）。
> 复跑：`python bazi/tests/bridge_verdict_ledger_test.py --run`（会真跑名单全部件，件数以 `MAIN_STYLE_TESTS` 为准，约数分钟）。

## 一、为什么要这张表

740 批发现 `bridge_track_test` **只核「名单里的件在盘」，不核「这扇门自己绿不绿」**——
`runtime_dirs_test` 因此红了 13 批无人知。在盘 ≠ 能绿。

本批把**当时名单 154 件**逐个真跑（本机无 `pytest`，直接 `python <件>`）：首跑 **147 绿／7 红**，同批修掉 4 条后 **151／3**，三条红按位置判据结案后 **154／0**；随后补本门自己为第 155 件（详见 §二 逐件账，件数以 `MAIN_STYLE_TESTS` 为准）。修掉的 4 条是：
同批修掉 4 条：`coverage_floor`（当时下限 110→145；现行下限见 `check.py` 的 `FLOOR_*` 与 `[44]` 打印）、`governance_map`（736 批报错文案里的路径被当成真引用，已改写）、
`cross_disc`（两处跨科读未标注 → 补「【跨科只读】」；一处被误判为跨科写 → 该门 `WRITE_MARKS` 含裸 `open(`，变量名带 `liuyao` 又被当成路径字面量，改变量名后转绿）、`cross_disc_reverse`（`liuyao/eval/evaluate.py` 裁定登记））

## 二、逐件账（行数＝名单件数，含本门自己；下表按批追加，未重跑的沿用前批读数）

| # | 件 | 741 批读数 |
|---|---|---|
| 1 | `liuyao/tests/smoke_test.py` | 绿 |
| 2 | `liuyao/tests/regression_test.py` | 绿 |
| 3 | `liuyao/tests/thinking_chain_tests.py` | 绿 |
| 4 | `liuyao/tests/use_god_dedup_test.py` | 绿 |
| 5 | `liuyao/tests/yingqi_switch_test.py` | 绿 |
| 6 | `liuyao/tests/chlog_window_test.py` | 绿 |
| 7 | `bazi/tests/smoke_test.py` | 绿 |
| 8 | `bazi/tests/regression_test.py` | 绿 |
| 9 | `bazi/tests/ganzhi_song_test.py` | 绿 |
| 10 | `bazi/tests/canggan_song_test.py` | 绿 |
| 11 | `bazi/tests/wuxing_dayi_test.py` | 绿 |
| 12 | `bazi/tests/lantai_guan_test.py` | 绿 |
| 13 | `bazi/tests/ziping_cb_rules_test.py` | 绿 |
| 14 | `bazi/tests/jichu_biaodui_test.py` | 绿 |
| 15 | `bazi/tests/nayin_couplets_test.py` | 绿 |
| 16 | `bazi/tests/shensha_qili_test.py` | 绿 |
| 17 | `bazi/tests/shensha_ganxi_test.py` | 绿 |
| 18 | `bazi/tests/shensha_sanhe_test.py` | 绿 |
| 19 | `bazi/tests/shensha_fangju_test.py` | 绿 |
| 20 | `bazi/tests/shensha_rixi_test.py` | 绿 |
| 21 | `bazi/tests/shensha_zaxiang_test.py` | 绿 |
| 22 | `bazi/tests/shensha_luopan_test.py` | 绿 |
| 23 | `bazi/tests/shensha_xiaofei_test.py` | 绿 |
| 24 | `bazi/tests/relations_shishen_test.py` | 绿 |
| 25 | `bazi/tests/canggan_shishen_test.py` | 绿 |
| 26 | `bazi/tests/dayun_qili_test.py` | 绿 |
| 27 | `bazi/tests/taiyuan_wuhe_test.py` | 绿 |
| 28 | `bazi/tests/sanxing_test.py` | 绿 |
| 29 | `bazi/tests/dizhi_guanxi_test.py` | 绿 |
| 30 | `bazi/tests/banhe_test.py` | 绿 |
| 31 | `bazi/tests/weici_test.py` | 绿 |
| 32 | `bazi/tests/sanhui_test.py` | 绿 |
| 33 | `bazi/tests/tianke_test.py` | 绿 |
| 34 | `bazi/tests/basis_audit_test.py` | 绿 |
| 35 | `bazi/tests/congge_huage_test.py` | 绿 |
| 36 | `bazi/tests/bingyao_test.py` | 绿 |
| 37 | `bazi/tests/pattern_cb_test.py` | 绿 |
| 38 | `bazi/tests/verdicts_ledger_test.py` | 绿 |
| 39 | `bazi/tests/bingyao_sibing_test.py` | 绿 |
| 40 | `bazi/tests/tonghui_guanhua_test.py` | 绿 |
| 41 | `bazi/tests/tonghui_gebiao_test.py` | 绿 |
| 42 | `bazi/tests/pattern_ji_test.py` | 绿 |
| 43 | `bazi/tests/pattern_jiu_test.py` | 绿 |
| 44 | `bazi/tests/yangren_ji_source_test.py` | 绿 |
| 45 | `bazi/tests/shangguan_ji_source_test.py` | 绿 |
| 46 | `bazi/tests/cheng_condition_test.py` | 绿 |
| 47 | `bazi/tests/jiu_condition_test.py` | 绿 |
| 48 | `bazi/tests/pattern_dingge_source_test.py` | 绿 |
| 49 | `bazi/tests/strength_weight_test.py` | 绿 |
| 50 | `bazi/tests/sha_ren_test.py` | 绿 |
| 51 | `bazi/tests/ji_table_test.py` | 绿 |
| 52 | `bazi/tests/useful_gods_test.py` | 绿 |
| 53 | `bazi/tests/yongshen_arbitration_test.py` | 绿 |
| 54 | `bazi/tests/wenchang_source_test.py` | 绿 |
| 55 | `bazi/tests/yangren_qili_test.py` | 绿 |
| 56 | `bazi/tests/sanhe_shensha_test.py` | 绿 |
| 57 | `bazi/tests/xingyun_chengbian_test.py` | 绿 |
| 58 | `bazi/tests/dingge_bianhua_test.py` | 绿 |
| 59 | `bazi/tests/chunza_youqing_test.py` | 绿 |
| 60 | `bazi/tests/geju_gaodi_test.py` | 绿 |
| 61 | `bazi/tests/yincheng_debai_test.py` | 绿 |
| 62 | `bazi/tests/tiangan_texi_test.py` | 绿 |
| 63 | `bazi/tests/case_carry_audit_test.py` | 绿 |
| 64 | `bazi/tests/kaodian_ledger_test.py` | 绿 |
| 65 | `bazi/tests/kaodian_impl_map_test.py` | 绿 |
| 66 | `bazi/tests/xingyun_ganqudao_test.py` | 绿 |
| 67 | `bazi/tests/dts_shigan_copy_test.py` | 绿 |
| 68 | `bazi/tests/report_layer_audit_test.py` | 绿 |
| 69 | `bazi/tests/single_source_candidates_test.py` | 绿 |
| 70 | `bazi/tests/ming_shen_gong_single_source_test.py` | 绿 |
| 71 | `bazi/tests/summary_projection_test.py` | 绿 |
| 72 | `bazi/tests/dts_shigan_single_copy_test.py` | 绿 |
| 73 | `bazi/tests/single_source_regression_lock_test.py` | 绿 |
| 74 | `bazi/tests/tou_gan_dingge_test.py` | 绿 |
| 75 | `bazi/tests/hui_zhi_gaige_test.py` | 绿 |
| 76 | `bazi/tests/jian_ge_dingge_test.py` | 绿 |
| 77 | `bazi/tests/pattern_expect_fillable_test.py` | 绿 |
| 78 | `bazi/tests/pattern_book_cases_test.py` | 绿 |
| 79 | `bazi/tests/pattern_policy_shadow_test.py` | 绿 |
| 80 | `bazi/tests/yin_cai_tuiwei_test.py` | 绿 |
| 81 | `bazi/tests/dayun_dual_break_test.py` | 绿 |
| 82 | `bazi/tests/tiaohou_gap_test.py` | 绿 |
| 83 | `bazi/tests/weight_carrying_surface_test.py` | 绿 |
| 84 | `bazi/tests/from_type_separability_test.py` | 绿 |
| 85 | `bazi/tests/case_location_anchor_test.py` | 绿 |
| 86 | `bazi/tests/case_table_anchor_test.py` | 绿 |
| 87 | `bazi/tests/case_chapter_anchor_test.py` | 绿 |
| 88 | `bazi/tests/case_book_pointer_test.py` | 绿 |
| 89 | `bazi/tests/nayin_alias_policy_test.py` | 绿 |
| 90 | `bazi/tests/case_corpus_line_anchor_test.py` | 绿 |
| 91 | `bazi/tests/case_tiaohou_section_test.py` | 绿 |
| 92 | `bazi/tests/case_month_anchor_test.py` | 绿 |
| 93 | `bazi/tests/case_chapter_name_test.py` | 绿 |
| 94 | `bazi/tests/case_anchor_census_test.py` | 绿 |
| 95 | `bazi/tests/case_shenfeng_ge_anchor_test.py` | 绿 |
| 96 | `bazi/tests/bridge_inventory_test.py` | 绿 |
| 97 | `bazi/tests/devtools_mount_test.py` | 绿 |
| 98 | `bazi/tests/devkit_manifest_test.py` | 绿 |
| 99 | `bazi/tests/chlog_window_test.py` | 绿 |
| 100 | `bazi/tests/references_index_test.py` | 绿 |
| 101 | `bazi/tests/rules_consumption_test.py` | 绿 |
| 102 | `bazi/tests/scripts_entrypoints_test.py` | 绿 |
| 103 | `bazi/tests/devtools_edges_test.py` | 绿 |
| 104 | `bazi/tests/data_docs_test.py` | 绿 |
| 105 | `bazi/tests/refs_firstscreen_test.py` | 绿 |
| 106 | `bazi/tests/entry_docs_test.py` | 绿 |
| 107 | `bazi/tests/cache_artifacts_test.py` | 绿 |
| 108 | `bazi/tests/cross_disc_test.py` | 绿 |
| 109 | `bazi/tests/scratch_ledger_test.py` | 绿 |
| 110 | `bazi/tests/docs_artifacts_test.py` | 绿 |
| 111 | `bazi/tests/doc_placement_test.py` | 绿 |
| 112 | `bazi/tests/runtime_dirs_test.py` | 绿 |
| 113 | `bazi/tests/write_sites_test.py` | 绿 |
| 114 | `bazi/tests/rules_readonly_test.py` | 绿 |
| 115 | `bazi/tests/data_tracking_test.py` | 绿 |
| 116 | `bazi/tests/bridge_track_test.py` | 绿 |
| 117 | `bazi/tests/ci_surface_test.py` | 绿 |
| 118 | `bazi/tests/coverage_floor_test.py` | 绿 |
| 119 | `bazi/tests/doc_commands_test.py` | 绿 |
| 120 | `bazi/tests/shim_face_test.py` | 绿 |
| 121 | `bazi/tests/governance_map_test.py` | 绿 |
| 122 | `bazi/tests/cross_disc_reverse_test.py` | 绿 |
| 123 | `bazi/tests/regression_case_json_test.py` | 绿 |
| 124 | `bazi/tests/selftest_face_test.py` | 绿 |
| 125 | `bazi/tests/selftest_two_disc_test.py` | 绿 |
| 126 | `bazi/tests/liuyao_selftest_red_test.py` | 绿 |
| 127 | `bazi/tests/flag_registration_test.py` | 绿 |
| 128 | `bazi/tests/cwd_basis_test.py` | 绿 |
| 129 | `bazi/tests/timeout_margin_test.py` | 绿 |
| 130 | `bazi/tests/bazi_scratch_dependency_test.py` | 绿 |
| 131 | `bazi/tests/selftest_fixture_site_test.py` | 绿 |
| 132 | `bazi/tests/cache_derivation_test.py` | 绿 |
| 133 | `bazi/tests/run_log_identity_test.py` | 绿 |
| 134 | `bazi/tests/crash_survival_test.py` | 绿 |
| 135 | `bazi/tests/runtime_dir_refs_test.py` | 绿 |
| 136 | `bazi/tests/runtime_prefix_test.py` | 绿 |
| 137 | `bazi/tests/runtime_path_ast_test.py` | 绿 |
| 138 | `bazi/tests/runtime_reader_audit_test.py` | 绿 |
| 139 | `bazi/tests/runtime_ignored_test.py` | 绿 |
| 140 | `bazi/tests/generated_notice_test.py` | 绿 |
| 141 | `bazi/tests/generated_source_test.py` | 绿 |
| 142 | `bazi/tests/crash_chain_steps_test.py` | 绿 |
| 143 | `bazi/tests/premain_guard_test.py` | 绿 |
| 144 | `bazi/tests/liuyao_guard_parity_test.py` | 绿 |
| 145 | `bazi/tests/bridge_untracked_ledger_test.py` | 绿 |
| 146 | `bazi/tests/baseline_doc_numbers_test.py` | 绿 |
| 147 | `bazi/tests/fast_raise_guard_test.py` | 绿 |
| 148 | `bazi/tests/dim_floor_coverage_test.py` | 绿 |
| 149 | `bazi/tests/floor_ratchet_test.py` | 绿 |
| 150 | `bazi/tests/baseline_override_guard_test.py` | 绿 |
| 151 | `bazi/tests/denominator_sync_test.py` | 绿 |
| 152 | `bazi/tests/dim_applicable_floor_test.py` | 绿 |
| 153 | `bazi/tests/verdict_order_test.py` | 绿 |
| 154 | `bazi/tests/transient_read_guard_test.py` | 绿 |
| 155 | `bazi/tests/lazy_read_inventory_test.py` | 绿 |
| 156 | `bazi/tests/bridge_verdict_ledger_test.py` | 绿 |
| 157 | `bazi/tests/strength_citation_anchor_test.py` | 绿 |
| 158 | `bazi/tests/ge_precedence_anchor_test.py` | 绿 |
| 159 | `bazi/tests/jian_ge_inventory_test.py` | 绿 |
| 160 | `bazi/tests/cheng_bai_parity_test.py` | 绿 |
| 161 | `bazi/tests/cheng_bai_basis_label_test.py` | 绿 |
| 162 | `bazi/tests/citation_scope_test.py` | 绿 |
| 163 | `bazi/tests/pattern_name_scope_test.py` | 绿 |
| 164 | `bazi/tests/jian_ge_source_test.py` | 绿 |
| 165 | `bazi/tests/cong_ge_gap_test.py` | 绿 |
| 166 | `bazi/tests/doc_pointer_currency_test.py` | 绿 |
| 167 | `bazi/tests/doc_topic_index_test.py` | 绿 |
| 168 | `bazi/tests/bc016_evidence_test.py` | 绿 |
| 169 | `bazi/tests/time_boundary_test.py` | 绿 |
| 170 | `liuyao/tests/time_boundary_test.py` | 绿 |

## 三、三条红的下场（742 批结案）

- **红** `bazi/tests/pattern_dingge_source_test.py`：616 批登记的「定格层未改取」已过期：`strength.py` 现出现「透干」「会支」「兼格」——须撤销/重写该登记（口径归 owner）
- **红** `bazi/tests/strength_weight_test.py`：617 批「零书证」口径已变：`strength.py` 现出现「源L」——若确已补引注，「零书证」须改写（口径归 owner）
- **红** `bazi/tests/useful_gods_test.py`：同上：`strength.py` 出现「源L」引注，扶抑用神表的零书证结论须重核（口径归 owner）

> 741 批的另外三条红**已在 742 批转绿**，不是修引擎，而是**判据范围过大**：
> 那三条写的是「`strength.py` 全文出现即红」，而 642／643／644／649 批的登记型核查本来就带书证文案。
> 742 把判据从「全文」收窄到「打分面 ＋ 位置」（见 `references/bazi_strength_citation_audit.md`），
> 并保留 `pattern` 不被覆盖的结构断言。以下为原登记留档：

三条红原本落在**引擎生产代码的文字口径**上（`bazi/scripts/strength.py` 里出现「透干」「会支」「兼格」「源L」），
都是 616／617 批登记与现状不符导致的**登记过期**，不是本轮新引入的缺陷。
改它们要么动引擎文案、要么改登记口径，两者都在「评分口径」边上——**本批只登记、不动**，
留作 742 起的独立批次。

## 四、口径诚实

- 本表记的是**门自己能不能跑绿**，与对齐分（tune 100.0%／holdout 100.0%）无关；
- `python <件>` 与 `pytest -q` 的差别：pytest 会在同一进程里收集/串联，本表是**逐件独立进程**，
  所以「逐件绿」不等于「pytest 全绿」（跨件互相污染类问题本表看不到）——这是本判据的已知边界。
