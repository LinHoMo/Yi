# 自检夹具的落点：负例不许写进真源目录（711 批）

> 真源：两科 `dev_tools/*.py` ＋ `devkit/shared/*.py` 里"固定名 `_selftest_*` 文件 ＋ 真源目录"的写点。
> 机器断言：`bazi/tests/selftest_fixture_site_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读源码文本与盘面，不执行、不写六爻目录。

## 一、§四.8 的口径

`AGENTS.md` §四.8：**自检夹具只走临时目录**（各 `dev_tools` 里写作"铁律二"）。理由是负例要故意造坏
东西——造在真源目录里，等于把"故意坏"和"真数据"放在同一个篮子里。

## 二、第七百一十一批实测的旧落点

| 门 | 夹具 | 落点 |
|---|---|---|
| `check_case_isolation.py:87` | `_selftest_isolation_core_leak.py` | **`<科>/core/`**（产物目录） |
| `check_doc_refs.py:244` | `_selftest_deadref.md` | **`<科>/references/`**（留存区，计入 `FLOOR_REFS`） |

两科 `dev_tools/` ＋ `devkit/shared/` 各一份 ＝ **6 处**，全部**固定名**。都在写后 `unlink` 清理
（当批盘上无残留）。

## 三、历史实测后果

1. **并发互踩**：同时起两个 `check.py --fast` → **两个都 rc=1**，点名
   `[11] 文档活引用可达性` 与 `[13] 案例库隔离`；单跑则绿。原因就是两个进程往同一批固定名文件上写。
2. **残留污染计数**：若某次跑到一半被杀，`_selftest_deadref.md` 留在 `references/`，把"实存 133 份"
   顶成 134，`references_index` 的三向对账当场红——一条与真实缺陷无关的红。

## 四、第八百六十七批处置

两科文档引用、案例隔离、书证和规约自检都使用系统临时目录。每次运行独立创建，退出后由上下文管理器清理。文档引用正例仍按原学科与仓库解析。案例隔离在临时树内验证脚本、内核和评测目录缺件。书证门 `check_source_readings.py` 只读现有底本。

用 `python bazi/tests/selftest_fixture_site_test.py --selftest` 检查两科生成件和共享门。自检覆盖扫描目标缺失、残留、缺少临时目录、直接和经变量拼接的固定名写入。旧固定名落点登记已撤销。
