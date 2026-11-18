# 摘要投影登记：`chart_summary` 九子项谁是源、谁是投影、谁有损（639 批）

> 本批是**登记批**（把 637 清单的第 2、3、4 项落成契约），无古籍引文，故不声明底本。
> 真值源：`bazi/data/rules/summary_projections.json`；机器判据：`bazi/tests/summary_projection_test.py`
> （`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，5 组）。契约条文：`CONTRACT.md` §四-bis。

## 一、要治的病

637 批实测：`chart_summary` 九个子项**全部**是顶层键的副本或投影。但**此前没有任何文件写过这件事**。

后果只有一个：**改顶层、不改摘要，就会静默漂移而无人察觉**。今天两者恰好一致，纯属没赶上——而不是设计保证。

## 二、九项按**键**登记（copy 5／projection 2／lossy 2）

| 摘要键 | 源 | kind | 映射 |
|---|---|---|---|
| `四柱` | `pillars[*].ganzhi` | projection | dict → 干支串 |
| `日主` | `pillars.day.stem` | projection | → 日干单字 |
| `命宫` | chart 层 `ming_shen_gong.ming_gong` | copy | 三分支逐项相同 |
| `身宫` | chart 层 `ming_shen_gong.shen_gong` | copy | 同上 |
| `强弱` | `strength.strength` | copy | 同值字符串 |
| `格局` | `strength.pattern` | copy | 同值字符串（三处同值之一） |
| `喜用` | `conclusion.useful_gods` | **lossy** | list → `"、"` 拼接 |
| `空亡` | `xunkong` | copy | 同一 list |
| `胎元` | `tai_yuan.ganzhi` | **lossy** | 结构体 → 干支串，**丢 basis 与书证** |

> 计数口径：637 批按「组」称作「4 组纯副本＋4 组投影」，是把命宫与身宫合为一组；本表按**键**登记，故
> copy 是 5（强弱／格局／空亡／命宫／身宫）。测试里锁了直方图 `5/2/2`，文字与实表不许各说各的。

## 三、两处「有损」为什么必须标出来

| 项 | 损在哪 | 后果 | 允许的改法 |
|---|---|---|---|
| `喜用` | `["印","比劫"]` → `"印、比劫"` | 神名若**含顿号**即无法还原为 list；下游若按「、」切分会切错 | 把摘要改成 list、由报告层自己拼（**唯一**方向）；**禁止**把字符串拆回 list |
| `胎元` | 丢了 `basis`（取法出处与书证） | 报告若要引出处，读摘要读不到，且不会报错 | 报告引出处必须读顶层 `tai_yuan`，不得读摘要 |

「有损」标注的价值就在于**阻止反向使用**——没有这行字，下一个人很可能就把 `"印、比劫"` 拆回去了。

## 四、`conclusion.pattern` 是只读投影

`analyze.py` 里 `conclusion` 的 `pattern` 只由 `sp.get("pattern")` 赋值（测试锁「唯一赋值处」）。

这条登记针对的是「算出来的格」与「说出来的格」分家：若某天有人给 `conclusion.pattern` 另开一条赋值，
`strength.pattern` 与它就会各自漂移，而报告印的是后者、评分读的是前者——**读数和说法会同时错，且互相不报错**。

## 五、契约条文（`CONTRACT.md` §四-bis）

新增两条不许越的界：

1. 摘要里的键**不得由引擎二次计算**——只能是取数或格式转换；
2. 报告层**只读**摘要，不得回写、不得据摘要反推顶层。

并写明：改任一副本或投影，**必须同批改** `summary_projections.json`。

## 六、机器断言（5 组）

1. **声明完整性**：九项与 `chart_summary` 实跑键面逐一对应（顺序也对）、无重复、kind 合法、
   每项必须有 `note`（**只写结论不写依据＝以后没人敢改**）、kind 直方图必须 `5/2/2`；
2. **copy 组**：空亡↔`xunkong`、强弱↔`strength.strength`、格局↔`strength.pattern`、
   命宫/身宫↔chart 层 `ming_shen_gong`，逐项判等；
3. **projection／lossy 组**：四柱↔各柱 `ganzhi`、日主↔`pillars.day.stem`、
   喜用**必须是字符串**且＝`"、".join(useful_gods)`、胎元＝`tai_yuan.ganzhi` 且摘要**不得**带 `basis`；
4. **只读投影**：`conclusion.pattern`＝`strength.pattern`；`analyze.py` 里 `"pattern":` 赋值**恰一处**且源为
   `sp.get("pattern")`；`readonly` 段必须声明该键；
5. **变异自证**：改摘要空亡（copy 判红）、删声明项（完整性判红）、让结论值分家（只读判红）、
   往源码注入第二处赋值（唯一处判红）——只改内存不落盘。

## 七、本批不动的部分

`喜用` 改 list 属于**真改动**（动 `analyze.py` 的摘要装配与报告拼串），会改报告层一行字的生成方式；
本批只登记「有损」并禁止反向使用，把改不改留作待裁。

同样留待裁的还有 637 清单的第 5 项（天干十诗 chapter 层副本删除）与第 6 项（`dayun` 双端断链）。
