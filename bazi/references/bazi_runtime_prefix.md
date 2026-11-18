# 运行期引用别带学科前缀：清一次 `scratch/` 就成死链（721 批）

> 真源：`bazi/dev_tools/check_doc_refs.py` 的 `RUNTIME_DIRS`（整类豁免）与被检视的路径写法。
> 机器断言：`bazi/tests/runtime_prefix_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读文档与源码文本，不执行、不写六爻目录。

## 一、冷启动实测（本批的取证人）

710 批说过「`scratch/` 能随手清，删了现场重生」。721 把这句话真跑了一遍：把整个 `bazi/scratch/`
与 `bazi/logs/` 删掉，再跑 `bazi/dev_tools/check.py`。

- **第一次（改文档前）：EXIT=1**。6 条死链全部指向 `scratch/` 里的一次性探针——
  `scratch/_probe714b.py`（2 处）、`scratch/_probe698d.py`、`scratch/_probe702.py`、
  `scratch/_chlog_append.py`（2 处）。也就是说：**照仓库自己的口径清一次 `scratch/`，门禁就红**。
- **第二次（改文档后）：EXIT=0**，`八字科质量门通过`。现场重生的只有 4 件：
  `scratch/_check_run.log`、`scratch/analyze.json`、`scratch/chart.json`、`scratch/corpus_reports.txt`；
  `scratch/_check_crash.txt` 与 `logs/check_crash.log` **不重生**——它们只在崩栈时才写（707／716 的设计）。

## 二、为什么同一份文件两种写法命运不同

死链门只把**不带学科前缀**的运行期目录整类豁免：

- `scratch/_check_run.log` —— 落在豁免里，清掉也不判红；
- 带学科前缀的 `<科>/scratch/_check_run.log` —— 按**真路径**校验，`scratch/` 一清就成死链。

文档里两种写法混用，于是"能随手清"这条结论对一半引用成立、对另一半不成立。

## 三、口径

说明性文档（`README.md`／`SKILL.md`／`references/*.md`／`docs/*.md`，历史 `CHANGELOG*` 除外）
与 `dev_tools/`／`eval/` 的注释里，运行期路径一律写**学科内相对形式**（`scratch/…`、`logs/…`、
`assets/…`、`outputs/…`），不带 `bazi/` 前缀。

实测现状（721）：203 份文件里相对写法 **55 处**、带学科前缀 **0**。跨科只读的实测记录单列
`KNOWN_CROSS` 一条（`docs/EVAL-PLAN.md` 对照六爻侧 `logs/` 下 `divination_events.jsonl` 的 2167 B
——那是六爻侧真实在盘的文件，清本书科的 `scratch/` 不会让它失效）。

## 四、判据

1. 说明性文档与源码注释里带学科前缀的运行期引用 **0**；
2. 相对写法条数非零（否则说明扫描面或正则不对）；
3. `KNOWN_CROSS` 之外的跨科前缀同样判红。

## 五、自咬

① 加 `bazi/tests/` 到扫描面会让本门自己写的例子（`bazi` + `/scratch/` 拼接的负例串）暴露，
故测试文件不在扫描面、负例串在代码里用拼接而不写字面量；
② 把 `docs/CHANGELOG.md` 也扫进来，会让历史条目（记着当时真实的探针名）判红——历史记录只读，
按 `HISTORIC` 排除；
③ 第一版本门的 docstring 直接写了 4 个裸文件名，被死链门当场抓（`裸文件名在盘上不存在`）——
改成 `scratch/…` 相对写法。

## 六、影响面

零生产代码改动；只改 6 处文档／注释写法、新增一份门与一份文档。分数、指纹、`[44]` 不动。
