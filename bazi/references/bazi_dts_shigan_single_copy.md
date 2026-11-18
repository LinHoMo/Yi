# 天干十诗单源化：删 `chapters["天干論"].stems` 的逐干副本（640 批）

> 本批是**数据＋构建器改动批**（第二次真改动），无新增古籍引文；所引《滴天髓》文字为 635 批已回验内容，
> 本批未改一字，故不重复声明底本。
> 机器断言：`bazi/tests/dts_shigan_single_copy_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，5 组）。

## 一、635 批的三副本，本批拆成「一处源＋一处投影」

| 存储位置 | 形状 | 读者 | 640 处置 |
|---|---|---|---|
| `day_stem[干].{verse,notes,location}` | 十干各一，带 location | `narrate._day_stem_block` | **保留为唯一源** |
| `chapters["天干論"].stems[干].{verse,notes}` | 十干各一，无 location | **零读者** | **删除** |
| `chapters["天干論"].{verse,notes}` | 摊平 10 条原文／11 条注文 | 通用章节接口 `_dts_verse`／`_dts_block`／`_dts_line` 的形状 | **保留**，加等式锁 |

**删的是第 2 项**：它与第 1 项字节级完全相同，却没有 location、没有读者——纯粹的重复。
**留第 3 项**是因为它不是副本而是**摊平投影**（形状不同），是章节接口的通用形态：今天没人对
天干論调用 `_dts_verse`，但接口对九章一视同仁，删了它反而让「天干論能不能像别的章一样取原文」变成特例。

## 二、等式锁：两份不会再各改一边

测试钉住两条恒等式（实证盘逐项比对）：

```
chapters["天干論"].verse == [v for s in 十干 for v in day_stem[s].verse]
chapters["天干論"].notes == [n for s in 十干 for n in day_stem[s].notes]
```

即：章节层的摊平文本**必须**是十干的摊平结果。任一方向改动而不同步，即判红。

## 三、构建器同步（否则 `--check` 会判红）

`dev_tools/build_dts_corpus.py` 原本把逐干切分同时写进 `entry["stems"]`，再读回来造 `day_stem`。
改为：切分只存局部变量 `stems_split`，直接造 `day_stem`，不再写进章节。

不改构建器只改 JSON，会让「入库与重算不一致」——这正是 `check.py` 里 `ditian_sui.json`
可复现性门要抓的。改完后：

```
章 9｜原文行 27｜注文行 43｜十日干 10
√ ditian_sui.json 与重算一致（可复现）
```

**27／43 未变**：删的是逐干副本，不影响章节级原文行数与注文行数——这一点本身也是证据。

## 四、零行为变更：三张盘的正文指纹

改动前后各跑一遍 `narrate` 与 `render`（实证盘／甲日／庚日）：

| 盘 | narrate | render |
|---|---|---|
| 实证盘 | 6174 字 `e96b7cf584e943b2` | 6629 字 `dd7a8c88437eccad` |
| 甲日 | 6266 字 `892c7913fe27bf4f` | 6724 字 `c95058eaf416af47` |
| 庚日 | 6040 字 `f4dd4aa24307192e` | 6498 字 `e31fcddebe8f22c3` |

**前后完全相同**（长度与 sha256 全等）。理由也直白：`_day_stem_block` 读的是 `day_stem`，
被删的 `stems` 没有任何读者。

## 五、机器断言（5 组）

1. **章节键面**：`chapters["天干論"]` 恰五键（`章序`／`verse`／`notes`／`location`／`source_lines`）、
   **不得有 `stems`**；`章序` 仍是 `02`；`source_lines` 仍指 `data/sources/…`；章数仍 9；
2. **`day_stem` 完整**：十干齐全、每干 `verse`／`notes` 非空、`location` 含「天干論·<干>」；
3. **等式锁**：章节 `verse`／`notes` 逐项等于十干摊平；原文总条数 10；
4. **零读者**：`scripts`／`eval`／`dev_tools` 三目录内对 `stems` 键的取用**零命中**
   （正则只认 `["stems"]`／`.get("stems")`／`.stems`，避免把 `hidden_stems` 等同名不同义的东西误判）；
5. **变异自证**：塞回 `stems`（键面判红）、抽一条章节 verse（等式判红）、改 `day_stem` 注文
   （等式判红）、往源码注入 `stems` 取用（读者扫描判红）——只改内存不落盘。

## 六、同步改锁

635 批的 `tests/dts_shigan_copy_test.py` 原本断「三处副本字节级一致」——它守的正是本批删掉的东西。
改锁方式：`day_stem` 唯一源 ＋ `chapters.stems` **不得复现**（反向锁）＋ 章节摊平仍等式成立。
**旧断言不能留着**：留一个「三副本一致」的断言，等于以后有人把副本加回来还判绿。

## 七、待裁（637 清单余下一项）

`expected.dayun` ↔ 评分器 `dayun_direction`／`dayun_start_age` 的**双端断链**（633 批）。
它要动评分口径，按 §四.4 须声明新旧读数不可比，代价远大于本批。
