# plugins/dsh — 易（Yi）的 DeepSeek Harness 插件

两科（六爻／八字）对外分发的**唯一插件形态**。本目录是插件壳（入库）；`engine/` 与
`skills/` 是构建产物（gitignore），由 `scripts/build.mjs` 从 L1 真源生成。

> 第 833 批起只保留 DSH 一个宿主：claude / codex / gemini / yan 四家适配器与
> `plugins/` 共享层已在第 497、557 批删除，不复活。

```
plugins/dsh/
├── package.json          # dsh.bundle.patch 指向 cordis.patch.yml；engines.dsh 钉运行版本
├── cordis.patch.yml      # 补丁层：- insert: [{ id: yi, name: dsh-yi-divination }]
├── src/index.js          # 宿主端入口：注册 4 个工具 + 技能 provider + 系统提示段
├── locale/{zh,en}.json   # 插件管理器显示元数据（title/description/detail）
├── icon.svg              # 插件图标（36×36，六爻卦画）
├── docs/DETAIL.md        # 插件详情页
├── README.md
├── scripts/build.mjs     # 构建：运行区模板与新构建的发布包 → engine/，DETAIL.md → skills/
├── scripts/selftest.mjs  # 自检：产物／案例隔离／措辞／引擎真跑／负例自证
├── engine/               # 【产物】与 L3 workspace 同形的运行区
│   ├── bin/yi.py  config/local.example.json  dist/VERSION
│   └── skills/{liuyao,bazi}/   ← dist/<科>-skill
└── skills/yi-divination/SKILL.md   # 【产物】两科 SKILL 合成的一份对外技能
```

## 四个工具

| 工具 | 作用 |
|---|---|
| `yi_liuyao` | 六爻纳甲：起卦 → 装卦（世应／六亲／六神／旬空／伏藏／动变）→ 断卦与应期 |
| `yi_bazi` | 八字四柱：排盘 → 藏干十神、空亡、强弱、格局、大运流年 |
| `yi_kb` | 按 query 或 rule_id 检索已独立复核的释义和原书位置 |
| `yi_report` | 按 `discipline`、原 `run_id` 取回 Markdown，两科均可用 `format=html` 导出原盘 |

工具只回**有界要点 + 产物路径**，不把整份 JSON 灌进上下文；完整产物落在
`~/.yi/dsh/out/<日期>/<记录号>/`（`*_chart.json`／`*_analyze.json`／`*_report.md`）。

新运行区可用 `YI_DSH_WORKSPACE` 指定。优先读取运行区本地配置，其次兼容旧插件配置及旧记录。传 `profile` 指定口径，`compare_profile` 在同一原盘上对照另一套已实现口径。

## 构建、自检、安装

```bash
node plugins/dsh/scripts/build.mjs --dry-run # 在临时目录构建、自检并列出差异
node plugins/dsh/scripts/build.mjs      # 通过自检后只同步有变化的生成文件
node plugins/dsh/scripts/selftest.mjs   # 五段自检（判红 exit≠0）
node plugins/dsh/scripts/build.mjs --check   # 只校验产物是否齐备
```

构建不清空运行区，已有报告、日志和本地配置均不参与同步。自检用临时运行区。使用方法见 [工具说明](docs/DETAIL.md)。

安装走宿主官方通道（不要手写 profile 的 `package.json` 或 `cordis.patch.yml`）：

- DSH 内：`plugin_manager` `action: install_bundle`，`target` = 本目录绝对路径；
- 或 CLI：`dsh plugin --profile <profile> add "link:<本目录绝对路径>"`。

改过 `src/` 后要让运行中的宿主重新组合：对插件行调 `set_plugin`（`enabled: true`），
或 `set_bundle`（`enabled: true`）——`install_bundle` 对已安装 spec 只回 `already-installed`。

## 设计约束（继承根 AGENTS.md，插件不得放宽）

1. **机械运算归代码**：`src/index.js` 不含任何象数算法，全部委托给随包 Python 引擎；
   找不到解释器时工具如实报错并给补救路径（`DSH_PYTHON`），**不装作能用**。
2. **案例库永不随包**（铁律二）：构建按目录名排除 `data/cases/`、`case_library.md`，
   `selftest.mjs` 第 2 段逐文件扫包内残留。
3. **口径诚实**（铁律三）：工具描述、技能正文与详情页不得把对齐分说成预测率；
   `selftest.mjs` 第 3 段按「肯定语气使用」判定（禁令原文豁免——否则会逼人删掉口径声明本身）。
4. **跨科旗标显式拒绝**：六爻参数表不提供 `gender` 等八字专用旗标；引擎侧另有 rc=2 拒绝兜底。

## 与发布面的关系

`engine/` 的内容来自 `dist/`（`build_release.py` 的产物）与 `runtime_template/`，
**不在插件里另存第二份引擎真源**。改两科引擎后：先 `python bin/yi-init.py` 重建 `dist/`，
再 `node plugins/dsh/scripts/build.mjs`，然后 `selftest.mjs`。
