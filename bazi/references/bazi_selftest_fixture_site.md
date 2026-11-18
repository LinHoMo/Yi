# 自检夹具的落点：负例不许写进真源目录（711 批）

> 真源：两科 `dev_tools/*.py` ＋ `devkit/shared/*.py` 里"固定名 `_selftest_*` 文件 ＋ 真源目录"的写点。
> 机器断言：`bazi/tests/selftest_fixture_site_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读源码文本与盘面，不执行、不写六爻目录。

## 一、§四.8 的口径

`AGENTS.md` §四.8：**自检夹具只走临时目录**（各 `dev_tools` 里写作"铁律二"）。理由是负例要故意造坏
东西——造在真源目录里，等于把"故意坏"和"真数据"放在同一个篮子里。

## 二、实测：6 处写在真源目录

| 门 | 夹具 | 落点 |
|---|---|---|
| `check_case_isolation.py:87` | `_selftest_isolation_core_leak.py` | **`<科>/core/`**（产物目录） |
| `check_doc_refs.py:244` | `_selftest_deadref.md` | **`<科>/references/`**（留存区，计入 `FLOOR_REFS`） |

两科 `dev_tools/` ＋ `devkit/shared/` 各一份 ＝ **6 处**，全部**固定名**。都在写后 `unlink` 清理
（当前盘上**无残留**，已核）。

## 三、代价：两个实测后果

1. **并发互踩**：同时起两个 `check.py --fast` → **两个都 rc=1**，点名
   `[11] 文档活引用可达性` 与 `[13] 案例库隔离`；单跑则绿。原因就是两个进程往同一批固定名文件上写。
2. **残留污染计数**：若某次跑到一半被杀，`_selftest_deadref.md` 留在 `references/`，把"实存 133 份"
   顶成 134，`references_index` 的三向对账当场红——一条与真实缺陷无关的红。

## 四、为什么不就地修

`check_case_isolation.py`／`check_doc_refs.py` 都是 **`devkit/shared/` 的生成产物**（两科副本
由 `sync_devkit.py --write` 写出、`[37]` 门做字节比对）。改它要动 `devkit/shared/` 并两科一起
`--write`，**六爻侧也会跟着变**——需 owner 点头。所以本批只登记：

- `KNOWN_FIXED` 6 条（文件 ＋ 夹具名 ＋ 目录桶），**新增一处即红**；
- 每个写点必须有 `unlink`；
- **盘上不许有残留**（这三个固定名此刻存在就是"上次被杀"的证据）。

## 五、触发线

哪天有人把这 6 处挪进临时目录，登记会**变空** → 门判红，要求同批删登记并在这里写"已修"。
防"修好了却没人改账"（§六.2）。

## 六、负例自证（`--selftest`，只改内存）

① 多一处未登记夹具；② 假残留；③ 写点没有 `unlink`；④ 扫描面清空。
