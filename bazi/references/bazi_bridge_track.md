# `bridge_test.py` 的名单与版本库：`HEAD` 上 `pytest` 会红多少条（692 批）

> 真源：`bridge_test.py` 的 `MAIN_STYLE_TESTS`（`conftest.py` 的 `collect_ignore` 与桥接用例都由它派生）
> ＋ `git ls-tree HEAD`。机器断言：`bazi/tests/bridge_track_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、机制（为什么这个缺口会"响"）

`bridge_test.py` 里的桥接用例是：

```python
@pytest.mark.parametrize("rel", MAIN_STYLE_TESTS)
def test_main_style_module(rel):
    path = _ROOT / rel
    proc = subprocess.run([sys.executable, str(path)], ...)
    assert proc.returncode == 0
```

**没有存在性守卫**。名单里任何一条在盘上不存在，`pytest -q` 就红出一条（python 跑不存在的文件 `rc=2`）。
`conftest.py` 又把名单整个塞进 `collect_ignore`，所以这些文件**不会被自动收集**——桥接是它们唯一的入口。

## 二、实测（692 批）

- 名单 **114** 条（八字 109 ／六爻 5），**盘上全部存在**；
- 其中约一百条尚未进版本库（`git ls-tree HEAD` 里没有）——全部在八字侧，且**含本段每批新增的那一份**（精确值取门里的 `KNOWN_UNTRACKED`）；
- `dev_tools/check.py` 只跑 2 条（`tests/smoke_test.py`、`tests/regression_test.py`），两条都在名单、都已入库。

**推论（这就是"失败面"）**：从仓库克隆出来的工作树里，`pytest -q` 会因为那 107 条路径不存在而**红 107 条**；
而 `check.py`（已入库）照样能过——因为它只跑那 2 条老测试。也就是说：

- **本机**（工作树有文件）：`pytest` 绿、`check.py` 绿；
- **克隆**（只有 `HEAD`）：`pytest` **红 106 条**、`check.py` 绿（覆盖少 107 项）。

这与 691 批的读数同源（`bazi/tests` 盘 111 ／`HEAD` 4；`bazi/references` 盘 119 ／`HEAD` 11），处置也同一条边界：
**`git add` 200+ 个文件＝替 owner 决定提交范围，不做**。

> **归档批（owner 授权后）**：这条边界已解除——158 件测试与 159 篇判据文档分三批入库，
> `KNOWN_UNTRACKED` 由 158 归 **0**。此后的口径不再是「登记缺口有多大」，而是
> 「新增测试必须与名单同批入库」：非 0 即红，没有中间态。克隆态下 `pytest` 与 `check.py` 的
> 覆盖面差异也随之消失（两侧都 166 条）。

## 三、门把缺口钉成数字（而不是钉成"待办"）

`KNOWN_UNTRACKED`（初始 107，此后每批新增一份八字测试 +1）是**登记值**，门每次跑都拿它与实际未入库数比对：

- **变多** → 红："又有新测试没进版本库"（每批新增一份八字测试，都要同批把这个数 +1，并在文档里同步）；
- **变少** → 也红："有人提交了，请下调登记值并改写本文档"。

这是本仓 §六.6「现在时数字不钉会变数」的一个**例外用法**：数字在这里不是叙述，是**判据的靶子**——
它唯一的作用就是让"这个缺口"不能悄悄变大或悄悄消失。文档里的数字与门里的常量必须同批一起改。

## 四、另两条判据

1. 名单里每一条都必须**盘上存在**（否则本机 `pytest` 也会红）；
2. `dev_tools/check.py` 里跑的测试必须都在名单里——门里跑的测试不能游离于清单（否则"清单"不成其为清单）。

## 五、判据边界

- 只看 `MAIN_STYLE_TESTS` 里形如 `<科>/tests/*.py` 的条目；原生 pytest 文件（如六爻的
  `six_god_wang_shuai_test.py`）由 pytest 直接收集，不入本名单，也不归本门。
- 本门不改任何 `git` 状态：只读 `ls-tree`。
- 不判六爻侧（它现在是 9/9 全入库）；若哪天六爻也出现同类缺口，`KNOWN_UNTRACKED` 的比对会把数字推到红。

## 六、负例自证（`--selftest`，只改内存）

① 名单塞一条不存在路径 → 点名"`pytest` 会因 `rc≠0` 红出这一条"；② 把登记值改小 → 点名"≠ 登记"；
③ 让 `check.py` 跑一个不在名单里的测试 → 点名"游离于清单"。
