# `docs/` 是"要留存的样例"：生成物三界的第三界（686 批）

> 真源：AGENTS §三 表最后一行（"需要留存样例的进 `docs/` 并说明"）＋ `.gitignore` ＋ git 跟踪状态。
> 机器断言：`bazi/tests/docs_artifacts_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、三界

生成物有三个落点，三批各钉一个：

| 落点 | 性质 | 门 |
|---|---|---|
| `data/cache/` | 可重生，整目录 gitignore | `cache_artifacts_test.py`（683） |
| `scratch/` | 工作目录，整目录 gitignore（一次性脚本与夹具） | `scratch_ledger_test.py`（685） |
| `docs/` | **要留存的样例，必须入库** | `docs_artifacts_test.py`（本批） |

`docs/` 与前两者性质相反：前两者不入库、清掉即重生；`docs/` **不入库就不叫留存样例**——下次清
`scratch/`／`cache/` 时它照样消失。所以它判的是"你到底留没留住"。

## 二、三条判据（全用真 git）

1. **全部被 git 跟踪**：`bazi/docs/` 下每个文件都要出现在 `git ls-files bazi/docs` 里。
2. **非 `.md` 件必须在册**：文档区默认只放 Markdown；结构化件必须登记在门的 `REGISTERED` 并写明用途。
3. **不得被 `.gitignore` 命中**：`git check-ignore` 命中即"既被 ignore 又被跟踪"，口径自相矛盾。

实测（686 批）：**5 个文件**——Markdown 4（`CHANGELOG.md`／`CHANGELOG-HISTORY-INDEX.md`／`EVAL-PLAN.md`／
`SANMING-SIKU-COLLATION.md`）＋机器件 1（`GOVERNANCE-MAP.json`，治理表的机器真源，
六爻侧的账台与治理表脚本都读它（跨科只读，具体路径见 `liuyao/dev_tools/` 下同名两件））。全部入库、无 ignore 命中、机器件已登记。

## 三、为什么不做"反向"判据（诚实写清）

`bazi/scratch/` 现有 63 个 `.md`（`_entry` 加批号命名的草稿、`__bak_*` 是改前备份）、
8 个 `.json`、2 个 `.txt`——**这些正是"不该入库"的那类**。反向判据（"scratch 里是否有该留存的样例"）
判不了语义，硬写只会造出一条永远绿的假门。所以**不做**：样例该不该留靠人决定，机制只管"进了 docs 就必入库"这半边。

## 四、判据①②③互补

①防"以为自己留了其实没入库"；②防"把 20MB 评测明细拷进文档区"；③防"目录改名后旧路径仍被 ignore
却还挂在库里"。三者任一单独都不足以定义"留存样例"。

## 五、实现注意（本机坑）

本机 `git` 不在 PATH（`C:\Program Files\Git\cmd\git.exe` 在盘上）。门里**不能依赖调用方先设 PATH**：
`git()` 用 `shutil.which` 失败后回落固定路径，再失败即 `SystemExit` 而不是静默放过——静默放过等于门永远绿。

## 六、负例自证（`--selftest`，只改内存）

① 让一个文件不在 `ls-files` 里 → 点名"未跟踪"；② 塞一个未登记的机器件 → 点名"说明在哪儿"；
③ 塞一个被 ignore 命中的名字 → 点名"口径打架"。
