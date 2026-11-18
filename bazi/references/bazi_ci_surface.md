# CI 直呼的脚本与门内引用：每一条都得真在盘上（693 批）

> 真源：`.github/workflows/ci.yml` 的 `python <路径>` 行 ＋ `bazi/dev_tools/check.py` 里
> `dev_tools/… py`／`scripts/… py`／`tests/… py` 的引用 ＋ `git ls-tree HEAD`。
> 机器断言：`bazi/tests/ci_surface_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么值得单独上门

692 批算的是"`pytest` 在克隆态会红多少条"。但 CI 的顺序是：六爻门 → 八字门 → 候选池只读复验 →
**八字书源对齐门** → pytest。前面任何一步炸，后面的就都不跑——**先炸的那一步决定你看到什么**。
而这些"命令行承诺"（路径写死在 workflow 与门里）平时没人核：本机文件都在，一路绿；换了机器或改了名，
报的是"这一步 rc≠0"，不是"这个路径不存在"。

## 二、实测（693 批）

- `ci.yml` 直呼 **21** 条（八字 10 ／六爻 11），**盘上全在**；
- `check.py` 引用 **40** 条（子门 34 ＋ 四段脚本 4 ＋ tests 2），**盘上全在**；
- `python -m pytest -q` 这一步在；
- **其中 2 条 CI 直呼脚本未入库**：`bazi/dev_tools/book_coverage.py`、`bazi/dev_tools/check_verdict_text.py`。

**推论（比 692 更早断）**：克隆态 CI 会停在「八字书源对齐门」——那一步的 4 条命令里，
`book_coverage.py --reconcile`／`--selftest` 与 `check_verdict_text.py`（含 `--selftest`）**全部**
`python: can't open file`（rc=2）。也就是说 **pytest 那 106 条红根本轮不到显形**——
先看到的是"书源对齐门挂了"。

## 三、四条判据

1. `ci.yml` 点名的每条路径**盘上存在**（本机就不该有死引用）；
2. `check.py` 点名的每条路径**盘上存在**（否则门报"缺件"而不是报"失败"，两种红长得很不一样）；
3. `ci.yml` 必须真有 `python -m pytest` —— 有人删了它，整套桥接静默不跑而 CI 仍绿；
4. **钉账**：`ci.yml` 直呼但未入库的条数 == `KNOWN_UNTRACKED_CI`（现为 **2**）。变多＝CI 又点了没进库的脚本；
   变少＝有人提交了，请下调并改本文档。

## 四、判据边界

- 只解析 `python <路径>` 与 `python -m <模块>` 两种形态；`pip install`、`actions/*` 一律不管。
- 只判"路径存在／入库"，不判脚本行为（那是各子门自己的事）。
- 本门只读 `git ls-tree`，**不改任何 git 状态**；`book_coverage.py` 与 `check_verdict_text.py`
  的入库与否属 owner 的提交边界（与 691／692 同一条边）。

## 五、负例自证（`--selftest`，只改内存）

① ci 列表塞不存在脚本 → 点名"CI 到这一步会以 rc≠0 退出"；② 门内列表塞不存在子门 → 点名"报缺件而不是报失败"；
③ 登记值改小 → 点名"≠ 登记"；④ 抹掉 pytest 步骤 → 点名"静默不跑"。
