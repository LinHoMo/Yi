/**
 * Yi（六爻 / 八字）DSH 插件宿主端入口。
 *
 * 三件事，都走官方扩展点：
 *  1. `ctx.tools.register(...)` —— 模型直接调用起卦/排盘，不必自己敲 python。
 *  2. `ctx.skills.registerProvider(...)` —— 把 SKILL.md 作为技能交给模型按需加载。
 *  3. `ctx.systemPrompt.section(...)` —— 告诉模型这套工具何时用、边界在哪。
 *
 * 设计约束（继承本仓 AGENTS.md，插件不得放宽）：
 *  · 机械运算归代码：node 半不含任何象数算法，全部委托给随包 Python 引擎。
 *  · 口径诚实：工具描述与技能正文不得出现「预测准确率」一类表述。
 *  · 找不到 Python 时**不装作能用**：插件照常加载，工具如实报错并给出补救路径。
 */
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'

const HERE = dirname(fileURLToPath(import.meta.url))
export const PKG_ROOT = resolve(HERE, '..')
const ENGINE_DIR = join(PKG_ROOT, 'engine')

export const name = 'yi'

/**
 * 依赖注入。
 *
 * ⚠ `systemPrompt` / `skills` 必须写在 `inject` 里：Cordis 的服务属性只有在声明后
 * 才可读，未声明就访问会抛 `cannot get property "X" without inject`——整条插件
 * 会变成「did not activate」，而宿主**只打印一行 warning 就继续启动**。
 */
export const inject = ['tools', 'systemPrompt']

const SKILL_NAME = 'yi-divination'
const PROVIDER_NAME = 'yi-bundled'

/** 取 defineTool：dsh-tools 的具名导出，由宿主提供（插件不打包它）。 */
function loadDefineTool() {
  try {
    const require = createRequire(import.meta.url)
    const mod = require('@deepseek-ai/dsh-tools')
    return typeof mod?.defineTool === 'function' ? mod.defineTool : null
  } catch {
    return null
  }
}

// ---------------------------------------------------------------------------
// Python 引擎调用
// ---------------------------------------------------------------------------

const PY_CANDIDATES = process.platform === 'win32' ? ['python', 'py', 'python3'] : ['python3', 'python']

/**
 * 找可用解释器。返回 {cmd, args} 或 null。
 * 顺序：$DSH_PYTHON → 随包/宿主 python → PATH。
 */
export function resolvePython() {
  const explicit = process.env.DSH_PYTHON
  if (explicit && existsSync(explicit)) return { cmd: explicit, args: [] }
  return { cmd: PY_CANDIDATES[0], args: [] }
}

/** 引擎入口：<pkg>/engine/bin/yi.py（构建产物，由 scripts/build.mjs 生成）。 */
export function engineEntry() {
  return join(ENGINE_DIR, 'bin', 'yi.py')
}

/** 运行区根：<pkg>/engine（与 L3 workspace 同形：bin/ config/ skills/ out/ logs/）。 */
export function engineWorkspace() {
  return ENGINE_DIR
}

/**
 * 跑一次引擎。返回 {ok, stdout, stderr, code}。
 * 超时 180s：六爻带全量古籍增强时实测最慢约 20s，留足余量。
 */
export async function runEngine(argv, { cwd = PKG_ROOT, timeoutMs = 180000 } = {}) {
  const entry = engineEntry()
  if (!existsSync(entry)) {
    return {
      ok: false,
      code: -1,
      stdout: '',
      stderr:
        `引擎未构建：${entry} 不存在。` +
        '源码安装请先跑 `node scripts/build.mjs`；发布版请重装插件包。',
    }
  }
  const py = resolvePython()
  const { spawn } = await import('node:child_process')
  return await new Promise((res) => {
    let stdout = ''
    let stderr = ''
    let done = false
    const child = spawn(py.cmd, [...py.args, entry, ...argv], {
      cwd,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1' },
      windowsHide: true,
    })
    const timer = setTimeout(() => {
      if (done) return
      done = true
      try { child.kill() } catch { /* 已退出 */ }
      res({ ok: false, code: -2, stdout, stderr: stderr + `\n超时 ${timeoutMs}ms 被终止` })
    }, timeoutMs)
    child.stdout.on('data', (b) => { stdout += b.toString('utf8') })
    child.stderr.on('data', (b) => { stderr += b.toString('utf8') })
    child.on('error', (err) => {
      if (done) return
      done = true
      clearTimeout(timer)
      res({
        ok: false,
        code: -3,
        stdout,
        stderr:
          `找不到可用的 Python 解释器（试过 ${py.cmd}）：${err.message}\n` +
          '补救：装 Python 3.12+，或设 DSH_PYTHON 指向解释器绝对路径。',
      })
    })
    child.on('close', (code) => {
      if (done) return
      done = true
      clearTimeout(timer)
      res({ ok: code === 0, code: code ?? -1, stdout, stderr })
    })
  })
}

// ---------------------------------------------------------------------------
// 输出解析：引擎把 JSON 落在 out 目录，stdout 只回一行「√ xx 完成：<报告路径>」
// ---------------------------------------------------------------------------

/** 从 stdout 里取报告路径。 */
export function parseReportPath(stdout) {
  const m = /完成：(.+\.(?:md|html))\s*$/mu.exec(stdout)
  return m ? m[1].trim() : null
}

/** 读引擎落盘的 JSON（chart / analyze）。读不到返回 null，不静默造空对象。 */
export function readJsonIfExists(path) {
  try {
    if (!path || !existsSync(path)) return null
    return JSON.parse(readFileSync(path, 'utf8'))
  } catch {
    return null
  }
}

// ---------------------------------------------------------------------------
// 工具定义
// ---------------------------------------------------------------------------

const YAO_HELP = '六爻值从初爻到上爻共 6 个，逗号分隔：6=老阴(动)、7=少阳、8=少阴、9=老阳(动)。'

const LIUYAO_PARAMS = {
  type: 'object',
  properties: {
    question: { type: 'string', description: '所问何事（一卦一事，写具体的一件事）。' },
    mode: {
      type: 'string',
      enum: ['coin', 'time', 'number', 'manual'],
      description: '起卦方式。manual 须同时给 yao；number 须给 numbers；coin/time 可给 seed 复现。',
    },
    datetime: { type: 'string', description: '起卦时刻，公历 "YYYY-MM-DD HH:MM"。省略则用当前时刻。' },
    yao: { type: 'string', description: `手动起卦的六个爻值。${YAO_HELP}` },
    numbers: { type: 'string', description: '数字起卦的两个或三个数，逗号分隔（仅 mode=number）。' },
    seed: { type: 'integer', description: '摇卦随机种子，给了即可复现同一卦（仅 coin/time）。' },
    tz: { type: 'string', description: 'IANA 时区名（如 Asia/Shanghai）；按历史规则扣 DST。' },
    utc_offset: { type: 'integer', description: '标准时偏移（分钟，东经为正），不含 DST；不得与 tz 同给。' },
  },
  required: ['question'],
}

const BAZI_PARAMS = {
  type: 'object',
  properties: {
    datetime: { type: 'string', description: '出生时刻，公历 "YYYY-MM-DD HH:MM"。' },
    date: { type: 'string', description: '只知日期时的公历 "YYYY-MM-DD"（时辰未知，按受限读法）。' },
    hour_branch: { type: 'string', description: '只知时辰时的十二支之一：子丑寅卯辰巳午未申酉戌亥。' },
    gender: { type: 'string', enum: ['男', '女'], description: '性别，定大运顺逆。' },
    calendar: { type: 'string', enum: ['solar', 'lunar'], description: '输入历法，默认 solar。' },
    lunar: { type: 'string', description: '农历日期 "YYYY-M-D"（仅 calendar=lunar）。' },
    leap: { type: 'boolean', description: '标记 lunar 为闰月。' },
    longitude: { type: 'number', description: '出生地经度（东经为正）；配合 true_sun 才参与校正。' },
    true_sun: { type: 'boolean', description: '启用真太阳时校正；须同时给 longitude 与 tz 或 utc_offset。' },
    tz: { type: 'string', description: 'IANA 时区名；按历史规则扣 DST 后归一标准时。' },
    utc_offset: { type: 'number', description: '标准时偏移（小时，东经为正），不含 DST；不得与 tz 同给。' },
  },
  required: [],
}

/** 把参数对象转成引擎 argv（只收已给的值，不塞默认）。 */
function toArgv(args, mapping) {
  const out = []
  for (const [key, flag] of Object.entries(mapping)) {
    const v = args?.[key]
    if (v === undefined || v === null || v === '') continue
    if (v === true) { out.push(flag); continue }
    if (v === false) continue
    out.push(flag, String(v))
  }
  return out
}

const LIUYAO_MAP = {
  question: '--question', mode: '--mode', datetime: '--datetime', yao: '--yao',
  numbers: '--numbers', seed: '--seed', tz: '--tz', utc_offset: '--utc-offset',
}

const BAZI_MAP = {
  datetime: '--datetime', date: '--date', hour_branch: '--hour-branch', gender: '--gender',
  calendar: '--calendar', lunar: '--lunar', leap: '--leap', longitude: '--longitude',
  true_sun: '--true-sun', tz: '--tz', utc_offset: '--utc-offset',
}

/**
 * 统一执行：跑引擎 → 取报告路径 → 读 analyze.json → 返回有界结果。
 * 返回结构刻意小：正文（narrative）与结构化要点，不整份 JSON 塞回上下文。
 */
async function runChart(subject, args, mapping, outNames) {
  const argv = [subject, ...toArgv(args, mapping)]
  const r = await runEngine(argv)
  if (!r.ok) {
    return {
      ok: false,
      error: (r.stderr || r.stdout || '引擎调用失败').trim().slice(0, 2000),
      exit_code: r.code,
    }
  }
  const reportPath = parseReportPath(r.stdout)
  const outDir = reportPath ? dirname(reportPath) : null
  const analyze = outDir ? readJsonIfExists(join(outDir, outNames.analyze)) : null
  const chart = outDir ? readJsonIfExists(join(outDir, outNames.chart)) : null
  return {
    ok: true,
    report_path: reportPath,
    out_dir: outDir,
    chart,
    analyze,
    warnings: analyze?.warnings ?? [],
    rule_set_version: analyze?.rule_set_version ?? null,
    lineage: analyze?.lineage ?? null,
  }
}

/**
 * 有界渲染：只取该科最要紧的字段，附产物路径供进一步读取。
 *
 * 六爻 analyze.conclusion 的键是中文（吉凶／verdict／说明／应期…）——按真实键面读取，
 * 不猜英文别名；缺键就跳过，不造值。
 */
function renderLiuyao(res) {
  if (!res.ok) return `六爻排盘失败：${res.error}`
  const a = res.analyze ?? {}
  const lines = []
  if (a.question) lines.push(`问题：${a.question}`)
  const orig = a.original_hexagram ?? {}
  const chg = a.changed_hexagram ?? {}
  if (orig.name) {
    const tail = chg.name ? ` → 变卦：${chg.name}` : ''
    const trig = orig.upper_trigram && orig.lower_trigram ? `（${orig.upper_trigram}上${orig.lower_trigram}下）` : ''
    lines.push(`本卦：${orig.name}${trig}${tail}`)
  }
  if (orig.palace) lines.push(`卦宫：${orig.palace}${orig.palace_element ? `·${orig.palace_element}` : ''}`)
  if (Array.isArray(a.empty_branches) && a.empty_branches.length) {
    lines.push(`旬空：${a.empty_branches.join('、')}`)
  }
  const concl = a.conclusion
  if (concl && typeof concl === 'object') {
    const verdict = concl['吉凶'] ?? concl.verdict
    const why = concl['说明']
    if (verdict) lines.push(`判定：${verdict}`)
    if (why) lines.push(`说明：${String(why).slice(0, 500)}`)
    const score = concl['综合得分']
    if (score !== undefined) lines.push(`综合得分：${score}`)
    const ying = concl['应期']
    if (Array.isArray(ying) && ying.length) {
      lines.push(`应期候选：${ying.slice(0, 4).join('；')}`)
    }
  }
  if (Array.isArray(res.warnings) && res.warnings.length) {
    lines.push(`告警：${res.warnings.map((w) => w.code ?? w).join('、')}`)
  }
  if (res.report_path) lines.push(`报告：${res.report_path}`)
  lines.push('（分数口径：古籍案例对齐分，不是现实命中率。）')
  return lines.join('\n')
}

/** 四柱：chart.pillars 是 {year,month,day,hour} 对象，每柱带 ganzhi／stem／branch／nayin／ten_god。 */
function renderPillars(pillars) {
  if (!pillars) return null
  if (typeof pillars === 'string') return pillars
  if (Array.isArray(pillars)) {
    return pillars.map((p) => (typeof p === 'string' ? p : (p?.ganzhi ?? `${p?.stem ?? ''}${p?.branch ?? ''}`))).join(' ')
  }
  const order = ['year', 'month', 'day', 'hour']
  const parts = order
    .map((k) => pillars[k]?.ganzhi ?? (pillars[k] ? `${pillars[k].stem ?? ''}${pillars[k].branch ?? ''}` : ''))
    .filter(Boolean)
  return parts.length ? parts.join(' ') : null
}

function renderBazi(res) {
  if (!res.ok) return `八字排盘失败：${res.error}`
  const c = res.chart ?? {}
  const a = res.analyze ?? {}
  const lines = []
  const txt = renderPillars(c.pillars ?? a.pillars)
  if (txt) lines.push(`四柱：${txt}`)
  const dayMaster = c.pillars?.day?.stem ?? c.day_master ?? a.day_master
  if (dayMaster) lines.push(`日主：${dayMaster}`)
  const dayGod = c.pillars?.day?.ten_god
  if (dayGod) lines.push(`日柱十神：${dayGod}`)
  if (c.xunkong) lines.push(`旬空：${Array.isArray(c.xunkong) ? c.xunkong.join('、') : c.xunkong}`)
  if (a.strength?.strength) lines.push(`强弱：${a.strength.strength}`)
  if (a.pattern?.name) lines.push(`格局：${a.pattern.name}`)
  const status = c.input_status ?? a.input_status
  if (status?.precision) lines.push(`输入精度：${status.precision}`)
  if (Array.isArray(res.warnings) && res.warnings.length) {
    lines.push(`告警：${res.warnings.map((w) => w.code ?? w).join('、')}`)
  }
  if (res.report_path) lines.push(`报告：${res.report_path}`)
  lines.push('（分数口径：古籍案例对齐分，不是现实命中率。）')
  return lines.join('\n')
}

const SECTION_TEXT = `## Yi（六爻 / 八字）

本机装有一套确定性术数引擎，通过工具调用。**排盘与推演全部由内置 Python 代码完成，
你不得自己心算或推算任何卦象、干支、纳甲、旺衰、应期。**

- \`yi_liuyao\`：六爻纳甲。起卦（铜钱/时间/数字/手动）→ 装卦 → 断卦 → 出正文。
- \`yi_bazi\`：八字四柱。排盘 → 十神/藏干/强弱/格局/大运流年 → 出正文。
- \`yi_kb\`：判据知识库关键词检索（纳甲/用神/格局/应期等判据表），返回 文件:行 + 摘录。
- \`yi_report\`：把某次结果另存为单文件报告，返回文件路径。

使用要点：

1. **先把人话变成可算输入**：问的是什么事、求测者性别与身份、起卦时刻。
   占感情时性别会改变用神（男占婚取妻财、女占婚取官鬼），务必问清再起。
2. **一卦一事**：同一问题不重复占卜（再三则渎）。用户换了实质角度（换用神、换层面、
   假设未来、比较两人、测人心）时，提议**另起一卦**，不要在原卦里硬推。
3. **照工具输出讲**：把结构化字段与引擎正文翻译成当事人听得懂的话，不要重写判据、
   不要补工具没给的结论。
4. **边界**：这是象征推演与方向参考，不是预言。凶象用「偏向／有…信号／结构上」，
   不用「注定／一定／绝无可能」。医疗、法律、投资、重大决策一律提示以专业意见为准。
5. **口径**：库内一切分数是「古籍案例对齐分」，不是现实命中率；不得声称预测能力。
`

/** 读 SKILL.md 的 frontmatter description（CRLF 归一）。 */
function readSkillMeta() {
  const candidates = [
    join(PKG_ROOT, 'skills', SKILL_NAME, 'SKILL.md'),
    join(PKG_ROOT, 'SKILL.md'),
  ]
  const path = candidates.find((p) => existsSync(p))
  if (!path) return null
  const raw = readFileSync(path, 'utf8').replace(/\r\n/g, '\n')
  const end = raw.indexOf('\n---\n', 4)
  if (!raw.startsWith('---\n') || end < 0) return { path, description: null, body: raw }
  const front = raw.slice(4, end)
  const m = /^\s*description\s*:\s*(.+?)\s*$/mu.exec(front)
  const description = m
    ? m[1].replace(/^['"]|['"]$/gu, '').replace(/^>-?\s*/u, '').trim()
    : null
  return { path, description, body: raw.slice(end + 5) }
}

// ---------------------------------------------------------------------------
// 插件主体
// ---------------------------------------------------------------------------

export function apply(ctx, config = {}) {
  const defineTool = loadDefineTool()
  const enableBazi = config.enableBazi !== false

  /**
   * 组装一条 ToolDefinition。
   *
   * 有 `defineTool` 就用它（宿主会补默认值、校验 schema）；没有就交原始定义——
   * 两条路都带齐 ToolDefinition 必需字段（name/description/parameters/output/execute），
   * 不依赖宿主补字段，避免「少一个字段 → 整条工具不注册」。
   */
  const make = (schema, execute) => {
    const base = {
      ...schema,
      output: {
        schema: { type: 'string' },
        render: (_a, v) => [{ type: 'text', text: String(v) }],
      },
      execute,
    }
    if (!defineTool) return base
    try {
      return defineTool(base)
    } catch {
      return base
    }
  }

  const tools = [
    make(
      {
        name: 'yi_liuyao',
        description: '六爻纳甲排盘与推演：起卦、装卦、世应六亲六神、旬空伏藏、动变格局与应期。返回要点与报告路径。',
        parameters: LIUYAO_PARAMS,
      },
      async (args) => renderLiuyao(await runChart('liuyao', args, LIUYAO_MAP, {
        chart: 'liuyao_chart.json', analyze: 'liuyao_analyze.json',
      })),
    ),
  ]

  if (enableBazi) {
    tools.push(make(
      {
        name: 'yi_bazi',
        description: '八字四柱排盘与机械推演：四柱、藏干十神、空亡、强弱、格局、大运流年。返回要点与报告路径。',
        parameters: BAZI_PARAMS,
      },
      async (args) => renderBazi(await runChart('bazi', args, BAZI_MAP, {
        chart: 'bazi_chart.json', analyze: 'bazi_analyze.json',
      })),
    ))
  }

  tools.push(make(
    {
      name: 'yi_kb',
      description: '在随包判据知识库中按关键词检索，返回 文件:行 与摘录，供进一步读取节段。',
      parameters: {
        type: 'object',
        properties: {
          query: { type: 'string', description: '检索关键词（如 纳甲、用神、应期、调候）。' },
          discipline: { type: 'string', enum: ['liuyao', 'bazi'], description: '限定科目；省略则两科都搜。' },
          limit: { type: 'integer', description: '最多返回条数，默认 8。' },
        },
        required: ['query'],
      },
    },
    async (args) => searchKnowledge(args),
  ))

  tools.push(make(
    {
      name: 'yi_report',
      description: '对已算过的一盘另存报告文件（Markdown 或单文件 HTML），返回文件绝对路径。',
      parameters: {
        type: 'object',
        properties: {
          discipline: { type: 'string', enum: ['liuyao', 'bazi'], description: '科目。' },
          format: { type: 'string', enum: ['md', 'html'], description: '输出格式，默认 md。' },
          datetime: { type: 'string', description: '公历 "YYYY-MM-DD HH:MM"。' },
          question: { type: 'string', description: '六爻所问何事。' },
          mode: { type: 'string', enum: ['coin', 'time', 'number', 'manual'], description: '六爻起卦方式。' },
          yao: { type: 'string', description: `六爻值。${YAO_HELP}` },
          numbers: { type: 'string', description: '数字起卦（仅 mode=number）。' },
          seed: { type: 'integer', description: '摇卦种子，复现同一卦。' },
          gender: { type: 'string', enum: ['男', '女'], description: '性别。' },
        },
        required: ['discipline'],
      },
    },
    async (args) => {
      const subject = args.discipline === 'bazi' ? 'bazi' : 'liuyao'
      const mapping = subject === 'bazi' ? BAZI_MAP : LIUYAO_MAP
      const argv = [subject, ...toArgv(args, mapping)]
      if (args.format === 'html') argv.push('--fmt', 'html')
      const r = await runEngine(argv)
      if (!r.ok) return `报告生成失败：${(r.stderr || r.stdout).trim().slice(0, 1500)}`
      const p = parseReportPath(r.stdout)
      return p ? `报告已生成：${p}` : `引擎已运行但未识别到报告路径：\n${r.stdout.slice(0, 800)}`
    },
  ))

  ctx.effect(() => {
    const disposers = tools.map((t) => ctx.tools.register(t))
    return () => { for (const d of disposers) d() }
  })

  // 技能：官方 skill provider（随包 SKILL.md）
  //
  // 接口（@deepseek-ai/dsh-skill 的 SkillProvider）：
  //   registerProvider(create: (control) => { name, list(options), get(candidate, options) })
  // `skills` 不在 inject 里（避免硬依赖让整条插件不激活）：用可选访问，没有该服务就跳过技能通道，
  // 工具通道照常工作——「少一个通道」好过「整条插件静默不激活」。
  const skills = typeof ctx.get === 'function' ? ctx.get('skills') : undefined
  const meta = readSkillMeta()
  if (skills && meta && meta.description && typeof skills.registerProvider === 'function') {
    ctx.effect(() => skills.registerProvider(() => ({
      name: PROVIDER_NAME,
      async list() {
        return [{
          name: SKILL_NAME,
          description: meta.description,
          invocation: { modelInvocable: true, userInvocable: true },
          source: 'bundled',
          provider: PROVIDER_NAME,
          rank: 600,
          path: meta.path,
          resourceBase: { kind: 'directory', path: PKG_ROOT },
          locator: { path: meta.path },
        }]
      },
      async get(candidate) {
        return { ...candidate, content: meta.body }
      },
    })))
  }

  if (typeof ctx.systemPrompt?.section === 'function') {
    ctx.effect(() => ctx.systemPrompt.section({
      name: 'yi-divination',
      order: ctx.systemPrompt.getSectionOrder?.('tools') ?? 500,
      text: SECTION_TEXT,
    }))
  }
}

// ---------------------------------------------------------------------------
// 知识库检索
// ---------------------------------------------------------------------------

function searchKnowledge(args) {
  const query = String(args?.query ?? '').trim()
  if (!query) return '请给出检索关键词。'
  const limit = Math.max(1, Math.min(30, Number(args?.limit ?? 8) || 8))
  const subjects = args?.discipline ? [args.discipline] : ['liuyao', 'bazi']
  const hits = []
  for (const subject of subjects) {
    // 随包布局：engine/skills/<科>/references（由 scripts/build.mjs 从 dist/<科>-skill 复制）
    const refDir = join(ENGINE_DIR, 'skills', subject, 'references')
    if (!existsSync(refDir)) continue
    for (const f of listMd(refDir)) {
      const rel = `${subject}/references/${f}`
      const text = readFileSync(join(refDir, f), 'utf8')
      const lines = text.split('\n')
      for (let i = 0; i < lines.length; i += 1) {
        if (lines[i].includes(query)) {
          hits.push(`${rel}:${i + 1}\n  ${lines[i].trim().slice(0, 160)}`)
          if (hits.length >= limit) break
        }
      }
      if (hits.length >= limit) break
    }
    if (hits.length >= limit) break
  }
  if (!hits.length) return `未检索到「${query}」。可换更短的关键词，或省略 discipline 两科同搜。`
  return hits.join('\n')
}

function listMd(dir) {
  try {
    return readdirSync(dir).filter((f) => f.endsWith('.md')).sort()
  } catch {
    return []
  }
}
