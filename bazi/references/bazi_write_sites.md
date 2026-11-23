# 全仓写入点总表：谁往哪儿写（689 批；批次 816 加强为逐行比对）

> 真源：`bazi/**/*.py` 里的落盘写操作（`write_text`／`write_bytes`／`json.dump`／
> `.dump`／`.mkdir`／`makedirs`／`open(..., w|a|b)`／`shutil.copy`／`csv.writer`／
> `.writer`／`jsonlines`）＋ 各文件内的桶字面量。机器断言：
> `bazi/tests/write_sites_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么要有这张表

683–688 六批把五类落点**按目录**钉成了门：`data/cache/`（可重生）、`scratch/`（工作目录）、`docs/`（留存样例）、
运行期输出区（`outputs/`／`logs/`／`assets/`）、跨科读写。但**按写方**的索引一直空着：哪些模块会写盘、写到哪个桶，
此前没人列过。这张表补的就是这个视角，它同时是后面"数据修正型"批次的落点地图。

## 二、实测快照（批次 816 同步）

> 写方数、写操作行数与桶归属均以 `python bazi/tests/write_sites_test.py` 实跑输出为准（门内 `WRITERS`／
> `WRITE_LINES` 表是机械扫描后钉死的真源）；下表只是本次同步时的快照，桶集合或写操作行一变门即判红、届时同批改账。

**43 个写方、94 行写操作**（本次实跑）。桶字面量只统计写留存区（`data/`／`docs/`／`references/`／`cache/`）；
空桶写方表示写操作目标由调用方 `-o` 给定，文件内无固定桶字面量。

| 写留存桶 | 代表写方 |
|---|---|
| `data/` | `build_*` 系列、`sync_tiaohou_engine.py`、`check_dayun_cases.py`、`eval/evaluate.py` |
| `docs/` | `book_coverage.py`、`check_doc_refs.py`、`corpus_reports.py` |
| 空桶（目标由调用方给定） | `scripts/chart.py`／`analyze.py`／`narrate.py`／`render.py`／`core/report/html.py`／`core/yishu_core/golden_kit.py` 等 |

（一个文件可能命中多个桶。）

### 零写点脚本（纯函数／只读，不在 `WRITERS`／`WRITE_LINES` 登记行内）

门内两张表只收**有落盘写操作命中**的文件；零写点脚本不登记行（登记即幽灵行，判据①②会红）。下列脚本经
`write_sites_test.py` 扫描面实测零写操作，如实注明归属：

- `scripts/input_normalize.py`：**纯函数、无写点**。只做 CLI 入参归一并装配输入状态／警告，
  只读 `data/narrative_templates.json`，不向任何目录写盘；
- `scripts/pattern.py`、`scripts/xiang.py`、`scripts/bazi_factors/`（`_common.py`／`bingyao.py`／
  `combinations.py`／`congrge.py`／`dayun.py`／`pattern_conditions.py`／`strength.py`）：
  只读 data 表，stdout 打印结果，无写盘点；
- `scripts/chart.py`／`analyze.py`／`narrate.py`／`render.py`：有写操作但目标由调用方 `args.out`
  给定，文件内无固定桶字面量，已在门内 `WRITERS` 登记为空桶。

**逐行比对口径（批次 816 起）**：除文件级桶集合外，门把每个已登记写方文件内的**写操作行集合**与
`WRITE_LINES` 注册表按行指纹多重集逐项比对——指纹 = `sha1(去首尾空白后的行文本)[:12]`，重复行按多重集
保留次数。盘上多出一行未登记写操作 → 红；注册表有、盘上消失一行 → 红（防漏登／删行未回写注册表）。
新增／改动／删除任何一行写操作，必须同批重生成 `WRITE_LINES` 并回写本门；**不许为让门变绿而放宽桶集合
或行指纹比对**。

## 三、判据

1. **写方集合双向一致**：盘上有写操作却没登记 → 红（新器偷偷写盘没人知道）；登记了却没有写操作 → 红（幽灵行）。
2. **桶集合必须与登记一致**：某份文件从此也开始出现写留存区字面量就红——逼人复核"它是不是开始写留存区了"。
3. **留存区（`docs/`／`references/`）写方必须显式登记**：新出现的即红。留存区是仓库里"要长期保留"的东西，
   往里写的入口越少越好。
4. **扫描面非零**：写方数与写操作行数都要 > 0——防"扫了 0 个文件也算绿"。
5. **逐行指纹多重集比对**（批次 816 新增）：已登记文件内写操作行与 `WRITE_LINES` 逐行对指纹；
   多一行、少一行、改一行都红，逼登记人同批回写注册表。

### 写操作识别口径（不计入项）

- `str.replace`／`datetime.replace` 等字符串方法、`errors="replace"` 编码参数，**不是**落盘写操作，不计入；
- 临时夹具／陈旧结果的 `unlink`／`rmtree` 清理是删除动作，不在本写点表内（由案例隔离门另守）；
- 探针源码字符串里出现的 `.write(...)` 字样（如 `bad.write_text("...buffer.write(...)...")`）随外层
  `write_text` 行计入，不单列。

## 四、这张表**不**声称什么（重要）

登记的是**文件级字面量＋行指纹**，不是"这份文件语义上写到哪儿"。`scripts/chart.py` 的桶是空的，因为它把 `-o` 的
目标交给调用方；`analyze.py` 同理。**归属仍靠人**，表保证的是"变了必须有人看见"，不是"语义已判定"。
本表是**快照**——它会被判据②⑤在每次变化时强制复核，所以它不会烂成"没人对的旧表"。

## 五、判据边界

- 只扫 `bazi/**/*.py`，排除 `tests/`（负例靶子会写这些名字）与 `scratch/`（一次性脚本，归 685 批）。
- 不判 `liuyao/` 侧：六爻侧无同类写点登记文档与门（第九百二十九批裁定：不新设，避免为绿造门）；
  跨科写需 owner 点头。
- 不覆盖"运行时才创建"的目录（`outputs/`／`assets/` 在 688 批里另有判据）。

## 六、负例自证（`--selftest`，只改内存）

① 塞一个写 `data/` 的未登记假器 → 点名"新写方必须登记"；② 塞一条盘上不存在的登记行 → 点名"幽灵行"；
③ 给已登记文件偷偷加一行写留存区（`docs/`）的写操作 → 逐行比对点名"新增写点须补登"；
④ 幽灵豁免写方 → 点名"幽灵行"；⑤a 往已登记文件注入一行新写操作指纹 → 判红（批次 816 回归靶）；
⑤b 从已登记文件删掉一行写操作 → 判红（防漏登）。正例：注册表与盘上行数／指纹一致 → 放行。
