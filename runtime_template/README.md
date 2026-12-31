# Yi 运行区（L3 模板）

本目录是 `runtime_template/` 的复制件，构成 **L3 运行区**：本机配置、用户输入、
输出报告、日志、运行态与已安装技能包都只落本区。**运行区不存放工程源码、
案例库或 expected 基准，也不向 L1 源码仓回写任何文件。**

## 从模板创建运行区

1. 把本模板整体复制到仓内运行区 `workspace/`；
2. 从 L2 发布面安装技能包：
   - `dist/bazi-skill/` → `skills/bazi/`
   - `dist/liuyao-skill/` → `skills/liuyao/`
3. 复制 `config/local.example.json` 为 `config/local.json`，按需改本机偏好。

`inbox/`、`out/`、`logs/`、`state/` 不必手工创建：首次运行由入口脚本自动生成。

## 配置（`config/local.json`）

- `skills_dir`：技能包目录，相对 `config/` 解析（默认 `../skills`）；
- `default_profile`：两科默认口径 id；启动器**仅在命令行显式 `--profile <id>` 时透传**，
  缺省不传旗标，由脚本按注册面 `default_profile` 解析（797 批契约）。若注册面
  的实际 id 与示例不一致，以包内 registry 取到的默认为准；
- `timezone`：本机时区（示例 `Asia/Shanghai`）；
- `out_dir`：报告/JSON 产物目录（默认 `out`）；
- `logs_dir`：运行日志目录（默认 `logs`）。

## 调用入口

唯一入口是 `bin/yi.py`，子命令 `bazi`／`liuyao`：

```bash
python bin/yi.py bazi --datetime "1990-05-20 12:00" --gender 男 --view summary
python bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "自检"
python bin/yi.py bazi --print-paths
```

- 默认使用单进程，保留 `--inproc` 供旧命令使用。若需让排盘、推演和报告各用独立进程，改用 `--subprocess`。两个选项互斥，任一步失败都会停止，不会自动重排。
- 两种模式都可加 `--save-run` 保存独立记录。用 `--from-run` 搭配原编号和 `--fmt` 导出时，只读取已有报告或用已存分析补出缺少的格式。
- 工作目录固定为技能包目录；所有 `-o` 产物落 `<out_dir>/<YYYY-MM-DD>/`；
  运行摘要写 `<logs_dir>/run-<UTC时间>.log`；
- 找不到 `skills/<科>` 或包不完整 → rc=2 明确报错，不回落 L1 源码树；
- `--print-paths` 打印解析后的技能目录、产物与日志路径后照常运行。

## 目录约定

| 目录 | 内容 | 是否公开 |
|---|---|---|
| `config/local.json` | 本机配置、个人偏好 | 永不公开 |
| `inbox/` | 用户输入（出生信息、求测问题等） | 永不公开 |
| `out/` | 报告与 JSON 产物 | 按需，含个人信息则不公开 |
| `logs/` | 运行日志 | 永不公开 |
| `state/` | 可变运行态 | 永不公开 |
| `skills/` | 从 L2 安装的技能包副本 | 可随包分发，但不含个人数据 |

## 边界与能力

- 本运行区只读使用 L2 技能包；升级走仓库根 `python bin/yi-init.py`：校验发布清单后
  整体装入新的不可变安装代并原子切换 `runtime/current.json`，`config/local.json`、
  `out/`、`logs/`、`state/` 保持不动，旧代保留可用 `--rollback` 回滚。
- 八字可用 --calendar lunar --lunar 输入农历，闰月加 --leap。真太阳时需 --true-sun、经度与时区或标准时差。六爻用公历起卦，农历节日可作问题期限。
- 两科都支持 --fmt html、--profile 与同盘 --compare-profile。导出原始记录用 --from-run 搭配 --fmt。
- 古籍对齐分不等于现实预测命中率，医疗、法律、投资与重大决策以专业意见为准。
