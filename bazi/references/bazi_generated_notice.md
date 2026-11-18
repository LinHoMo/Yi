# 入库的生成物必须自报身份（725 批）

> 真源：`bazi/dev_tools/regression.py`（`payload()` 与 `REGRESSION` 常量）、`bazi/data/cases/bazi_cases.json`。
> 机器断言：`bazi/tests/generated_notice_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、699 留下的半截账

699 批抓到：`bazi/data/cases/bazi_cases.json` 是**生成物**，却躺在受 git 管的真源目录里。
当时的修法是把写点收进 `write_cases()`、内容收进 `payload()`（内容相同则不落盘），事故链断在代码侧。

但**文件本身**没说自己是谁：`_meta` 只有「说明」与「用途」，没有一句"别手改，这是生成物"。于是任何人
（包括 Agent）都可能把它当手写真源去编辑——改完下一次跑 `regression.py` 就被静默覆盖，改动蒸发
且无人知情。699 的账因此只结了一半：**代码不再覆盖真源，但真源长得像手写的**。

## 二、本批处置

把这句话写进文件自己身上：

```json
"_meta": {
  "说明": …,
  "用途": …,
  "生成": "本文件由 dev_tools/regression.py 的 payload() 生成；内容即 REGRESSION 常量本身，勿手改——下一次跑 regression 会覆盖"
}
```

这是 **metadata 层**的改动（`data/cases` 只允许 metadata 变化的规程之内），不动任何 case 条目。
实测：`payload()` 与盘上文件仍**字节级完全相同**（2,778 字节），`REGRESSION` 仍 5 例；`--json` 复跑报
`unchanged`——幂等守卫照旧。

## 三、判据

1. `payload()` 与盘上文件字节级完全相同（生成物不许漂移成"第二真源"）；
2. `_meta` 有 `生成` 键，且同时写明「勿手改」与生成者（`regression`）；
3. `write_cases()` 幂等：内容一致时返回 `False` 且 **mtime 不变**（699 消掉的 mtime 噪声不许回来）；
4. `CASES` 在盘、`REGRESSION` 非空。

负例自证（只改内存）：① 盘上多一个字节；② 去掉 `生成` 键；③ `REGRESSION` 为空；④ 文件不在盘。四个全红。

## 四、边界

- 本门只管**这一份**入库生成物。同类问题的其他候选（`bazi/core/yishu_core/` 的内核产物由 `[35]` 字节比对、
  `dev_tools/` 的共享门由 `[37]` 比对）已有门，不重复；
- 本门不判"这份生成物该不该入库"——那是 owner 的提交边界，本批只把身份说清；
- 若将来 `payload()` 与盘上文件出现差异，门会判红且**不会**自动写入（写入是 `regression.py` 的事）。
