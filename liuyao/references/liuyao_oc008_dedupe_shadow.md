# OC008 去重影子：三套政策、真实分母与 916 收口（914 立／915 影子键／916 收口）

> **这篇解决什么**：OC008 一直是「97 组同案、独立占例 ≈342」的量化结论，但没有回答
> 「按建议保留 dz 主源后，各分片还剩多少样本、读数变成多少」。本批把三套去重政策
> 在同一批内存读数上并排跑出来，只做决策依据，**不改案例、不改分片、不改 expected**。

## 一、事实底座（897／898 口径，914 复跑）

- 在库案例 **441**；按「本卦／变卦／动爻集合／起卦日期」四要素分组后 **342 组**。
- 同案组 **97**（题面亦同 39／题面有差 58）；冗余计数 **99**；独立占例 **342**。
- 同案且跨分片 **72 组**；`wikisource_holdout` 44/50、`wikisource_direction` 25/31、
  `zengshan_dz_holdout` 21/29、`zengshan_dz_prose_holdout` 56/69 例有跨片同案。

## 二、三套政策（同一批引擎输出，只换「同组留哪一例」）

> 下表是 `report_duplicate_cases.py --scores` 的**加权估算口径**，便于横向比较政策；
> 它不等于 `eval/evaluate.py` 的官方平均分（后者按可评案例取均值）。两套都列，禁止混用。

| 政策 | 保留例数 | 估算 strict | 估算 legacy | 剔除 | 关键后果 |
|---|---:|---:|---:|---:|---|
| 不去重（现状 441） | 441 | 83.30% | 85.60% | 0 | 同一案例在多个「独立」分片重复计分 |
| `id 最小`（897 `--scores` 现行） | 342 | 84.95% | 88.51% | 99 | **反向**：id 小者多为 WS，反而把 dz 主源剔掉；`zengshan_dz_prose_holdout` 69→13 |
| dz 主源，只剔 WS 副本 | 372 | 83.75% | 84.51% | 69 | dz 两片保留（prose 69、dz 表 29）；WS 两片塌到 6/6 |
| dz 优先，每组一例 | 342 | 83.03% | 83.63% | 99 | 真去重；WS 两片 7/6、dz 表 29→8、bushi_zhengzong 38→36、yiin 56→53、prose 69→68 |

**官方 `eval/evaluate.py` 对照（915 实跑）：**

| 分片 | 例数 | strict 平均 | strict 可评 n | legacy 平均 |
|---|---:|---:|---:|---:|
| `all`（现状 441） | 441 | 80.1% | 386 | 85.6% |
| `oc008_core_shadow`（真独立 342） | 342 | 80.0% | 288 | 83.6% |
| `oc008_corroboration_shadow`（副本 99） | 99 | 80.3% | 98 | — |

- 真独立核心 strict **80.0** vs 现状 **80.1**：几乎持平（−0.1），不是「去重后大涨」；
- legacy 从 85.6 降到 83.6（−2.0），主要是副本减少后空白基准/应期保底的满分区缩小；
- 可评案例从 386 降到 288，**分母少了 98 例**——这才是去重的真实代价。

逐片关键数字（报告估算口径，前三套政策）：

| 分片 | 现状 | id 最小 | 只剔 WS | dz 优先 |
|---|---:|---:|---:|---:|
| `wikisource_holdout` | 50 | 49 | 6 | 7 |
| `wikisource_direction` | 31 | 31 | 6 | 6 |
| `zengshan_dz_holdout` | 29 | 29 | 29 | 8 |
| `zengshan_dz_prose_holdout` | 69 | 13 | 69 | 68 |
| `bushi_zhengzong_holdout` | 38 | 38 | 38 | 36 |
| `yiin_holdout` | 56 | 56 | 56 | 53 |
| `bushi_quanshu_holdout` | 5 | 5 | 5 | 3 |
| `tune` | 20 | 18 | 20 | 18 |

## 三、结论

1. **`id 最小` 不能拿去当「dz 主源」的证据**：它按字典序留下 WS、删掉 ZDP，
   于是 `zengshan_dz_prose_holdout` 从 69 例塌到 13 例。这是政策选错，不是去掉重复。
2. **只剔 WS 副本是「半去重」**：dz 片完整保留，但 ZD 与 ZDP 之间仍有 21 组同案，
   且 WS 两片只剩 6 例，已不足以当独立 holdout。
3. **dz 优先每组一例才是「独立 342」的真分母**：官方 strict 80.0%、legacy 83.6%。
   它把 WS、ZD 表、BQS、YI 的重复副本剔掉，但代价是 `wikisource_holdout`／
   `wikisource_direction`／`zengshan_dz_holdout` 都塌到个位数，可评案例少 98 例。
4. **不能拿 441 的 80.1% 与 342 的 80.0% 比高低**：分母与样本不同；
   前者含副本稀释，后者才是独立占例。任何「去重后跌了/涨了」的说法都必须带
   「新旧不可比」声明（AGENTS §四.4）。

## 四、建议与 915 影子落地

- **不建议**一步把 `case_splits.json` 的旧键改成 342 例：`wikisource_*`、
  `zengshan_dz_holdout` 会失去统计意义，且全部历史读数作废。
- **建议**做成两层：
  - **评分核心**：每组一例（dz 优先），342 例；这是唯一可称「独立占例」的分母；
  - **对拍层**：99 例副本单独放 `corroboration` 非评分分片，用来做跨底本一致性核对，
    不参与均值。
- **915 已生成影子键（非破坏）**：`case_splits.json` 增
  `oc008_core_shadow=342`、`oc008_corroboration_shadow=99`、`note_oc008_shadow`；
  旧 keys 与历史读数未改。两集合已断言无交集、并集 441。
  可直接跑 `python eval/evaluate.py --split oc008_core_shadow` 复现官方 80.0（n=288）。
- **916 收口口径**：默认主评分**仍为 `all` 441 例**；两个 `*_shadow` 键只作审计与对拍，
  不进门禁、不替换 README 头牌值。主切是评分口径变更（AGENTS §四.4），仍须 owner 单独授权，
  并同批声明 915 之前的全部 `all` 读数作废——本批不越过这条授权线。

## 五、复现

```powershell
cd C:\Users\31103\Desktop\Yi\liuyao
python dev_tools/report_duplicate_cases.py --scores
python eval/evaluate.py --split oc008_core_shadow
python eval/evaluate.py --split oc008_corroboration_shadow
```

工具已扩为三套政策并排输出；估算数字来自 914 批实跑，官方 80.0/83.6 与
影子键来自 915 批实跑（2026-11-20）。
