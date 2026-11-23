# 封存证据可逆备份 · sealed-evidence-2026-11-23

## 用途

本目录保留 **2026-11-23 对账时点**两份已开卷候选池的在盘旧件。官方生成器／构建器的
`--write` 会把 `open_result` 开封记录整体置为 `null`（无 overlay 保留机制），并把逐例
`enroll_status` 重置回未开卷态；本备份用于：

1. 复原演练：证明旧件可逐字节还原；
2. 授权后基线化／重新开卷之前，与重生成结果逐格对拍；
3. 封存证据防误清（对应回执 `scratch/batch-sealed-evidence-2026-11-23.md`，R8/R9、R11/R12）。

> 口径：本仓所有分数均为古籍案例对齐分，不是现实世界预测命中率；n<30 只报逐例红绿，不出率值。

## 备份清单（与原件逐字节一致）

| 标签 | 原件（仓内路径） | 备份路径 | 开封行 | result_sha |
|---|---|---|---:|---|
| R8/R9 | `bazi/data/cases/shenfeng_candidates.json` | `sealed/bazi/data/cases/shenfeng_candidates.json` | 157 | `9e138af337f9b5b5` |
| R11/R12 | `liuyao/data/cases/bushi_yingqi_candidates.json` | `sealed/liuyao/data/cases/bushi_yingqi_candidates.json` | 16 | `196bd18e835640fd` |

每件的 SHA256／字节数／物理行数／EOL 与开卷元数据见同目录 `MANIFEST.json`。
定位参考脚本（生成器／复验器／开卷器／构建器）身份也登记在 `MANIFEST.json` 的
`reference_scripts`，**未复制进本目录、未改动**。

## 复原（把备份写回原件）

> 仅在授权处置封存记录之后，或需要回退误清的旧件时执行；执行前建议再核一次 `MANIFEST.json`。

PowerShell（在仓根执行）：

```powershell
$root = (Get-Location).Path
$bak  = Join-Path $root "docs\archive\2026-11\sealed-evidence-2026-11-23\sealed"

Copy-Item -LiteralPath (Join-Path $bak "bazi\data\cases\shenfeng_candidates.json") `
  -Destination (Join-Path $root "bazi\data\cases\shenfeng_candidates.json") -Force

Copy-Item -LiteralPath (Join-Path $bak "liuyao\data\cases\bushi_yingqi_candidates.json") `
  -Destination (Join-Path $root "liuyao\data\cases\bushi_yingqi_candidates.json") -Force
```

## 复原校验（逐字节对账）

```powershell
$root = (Get-Location).Path
$bak  = Join-Path $root "docs\archive\2026-11\sealed-evidence-2026-11-23\sealed"
$pairs = @(
  "bazi\data\cases\shenfeng_candidates.json",
  "liuyao\data\cases\bushi_yingqi_candidates.json"
)
foreach ($rel in $pairs) {
  $a = (Get-FileHash -Algorithm SHA256 (Join-Path $root $rel)).Hash
  $b = (Get-FileHash -Algorithm SHA256 (Join-Path $bak $rel)).Hash
  "{0}  {1}" -f $rel, ($(if ($a -eq $b) { "IDENTICAL" } else { "DIFFER" }))
}
```

或用 Python 复跑回执中的复原演练脚本（复制到系统临时目录比对，不回写原件）：
`scratch/_sealed_restore_drill.py`（演练产物不落仓内）。

## 边界与纪律

- 本备份**不含** expected／案例正文／评分分片；未改任何 `expected`、案例、评分、split。
- 开封记录的 `result_sha` 只作只读指纹登记，**不得手改回填**；历史开卷读数不得按新引擎反推覆盖。
- 本目录之外，神峰池／应期相关数据与 `liuyao/dev_tools` 代码的处置见上述回执。
