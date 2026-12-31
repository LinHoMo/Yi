/**
 * Yi（六爻 / 八字）DSH 插件宿主端入口。
 *
 * 三件事，都走官方扩展点：
 *  1. `ctx.tools.register(...)` —— 模型直接调用起卦/排盘，不必自己敲 python。
 *  2. `ctx.skills.registerProvider(...)` —— 把 SKILL.md 作为技能交给模型按需加载。
 *  3. `ctx.systemPrompt.section(...)` —— 告诉模型这套工具何时用、边界在哪。
 *
 * 设计约束（继承本仓 AGENTS.md，插件不得放宽）：
 *  · 机械运算归代码：Node 端不含任何象数算法，全部委托给随包 Python 引擎。
 *  · 口径诚实：工具描述与技能正文不得出现「预测准确率」一类表述。
 *  · 找不到 Python 时**不装作能用**：插件照常加载，工具如实报错并给出补救路径。
 */
import { homedir } from 'node:os'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'

const HERE = dirname(fileURLToPath(import.meta.url))
export const PKG_ROOT = resolve(HERE, '..')
const ENGINE_DIR = join(PKG_ROOT, 'engine')

export const name = 'yi'

/** 工具和提示服务由宿主注入，技能服务通过 ctx.get 按需取得。 */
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

/** 优先使用指定的解释器文件，缺省按系统在 PATH 查找。 */
export function resolvePython() {
  const explicit = process.env.DSH_PYTHON
  if (explicit && existsSync(explicit)) return { cmd: explicit, args: [] }
  return { cmd: process.platform === 'win32' ? 'python' : 'python3', args: [] }
}

/** 引擎入口：<pkg>/engine/bin/yi.py（构建产物，由 scripts/build.mjs 生成）。 */
export function engineEntry() {
  return join(ENGINE_DIR, 'bin', 'yi.py')
}

/** 用户文件独立于 npm 安装目录，更新插件时可继续按原编号读取。 */
export function engineWorkspace() {
  return resolve(process.env.YI_DSH_WORKSPACE || join(homedir(), '.yi', 'dsh'))
}

/**
 * 跑一次引擎。返回 {ok, stdout, stderr, code}。
 * 超时 180s：六爻带全量古籍增强时实测最慢约 20s，留足余量。
 */
export async function runEngine(argv, {
  cwd = PKG_ROOT, timeoutMs = 180000, python = resolvePython(), workspace = engineWorkspace(),
} = {}) {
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
  const { spawn } = await import('node:child_process')
  return await new Promise((res) => {
    let stdout = ''
    let stderr = ''
    let done = false
    const child = spawn(python.cmd, [...python.args, entry, ...argv], {
      cwd,
      env: { ...process.env, YI_DSH_WORKSPACE: workspace, YI_RUNTIME_WORKSPACE: workspace,
        YI_RUNTIME_GENERATION: ENGINE_DIR, PYTHONIOENCODING: 'utf-8', PYTHONUTF8: '1', PYTHONDONTWRITEBYTECODE: '1' },
      windowsHide: true,
    })
    const timer = setTimeout(() => {
      if (done) return
      done = true
      try { child.kill() } catch { /* 已退出 */ }
      res({ ok: false, code: -2, stdout, stderr: stderr + `\n超时 ${timeoutMs}ms 被终止` })
    }, timeoutMs)
    child.stdout.setEncoding('utf8').on('data', (b) => { stdout += b })
    child.stderr.setEncoding('utf8').on('data', (b) => { stderr += b })
    child.on('error', (err) => {
      if (done) return
      done = true
      clearTimeout(timer)
      res({
        ok: false,
        code: -3,
        stdout,
        stderr:
          `找不到可用的 Python 解释器（试过 ${python.cmd}）：${err.message}\n` +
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
// 运行区默认 CLI 返回一行路径，独立记录返回 JSON。
export function parseReportPath(stdout) {
  try { return JSON.parse(stdout)?.report_path ?? null } catch {
    return /完成：(.+\.(?:md|html))\s*$/mu.exec(stdout)?.[1]?.trim() ?? null
  }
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

const PROFILE_PARAMS = {
  profile: { type: 'string', description: '已实现的口径编号。省略使用学科默认口径。' },
  compare_profile: { type: 'string', description: '同一原盘对照的另一已实现口径编号。' },
}

const LIUYAO_PARAMS = {
  type: 'object',
  properties: {
    ...PROFILE_PARAMS,
    question: { type: 'string', description: '所问何事（一卦一事，写具体的一件事）。' },
    mode: {
      type: 'string',
      enum: ['coin', 'time', 'number', 'manual'],
      description: '有爻值用 manual，有三数用 number，按时起卦用 time，默认 coin。',
    },
    datetime: { type: 'string', description: '起卦时刻，公历 "YYYY-MM-DD HH:MM"。省略则用当前时刻。' },
    yao: { type: 'string', description: `手动起卦的六个爻值。${YAO_HELP}` },
    numbers: { type: 'string', description: '数字起卦需三个正整数，用逗号分隔。' },
    seed: { type: 'integer', description: '仅 coin 可给随机种子用于复现。' },
    tz: { type: 'string', description: 'IANA 时区名（如 Asia/Shanghai）；按历史规则扣 DST。' },
    utc_offset: { type: 'integer', description: '标准时偏移（分钟，东经为正），不含 DST；不得与 tz 同给。' },
  },
  additionalProperties: false,
  required: ['question'],
}

const BAZI_PARAMS = {
  type: 'object',
  additionalProperties: false,
  properties: {
    ...PROFILE_PARAMS,
    question: { type: 'string', description: '保留用户的原问题，说明关注格局、调候、行运等哪一项。' },
    year: { type: 'integer', description: '单独查询的流年公历年份，从该年立春起，非出生年参数。' },
    period: { type: 'string', enum: ['凌晨', '上午', '下午', '晚上'], description: '只能确定宽泛时段时与 date 一起传入，返回候选时辰。' },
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
    utc_offset: { type: 'number', description: '真太阳时校正用的标准时偏移（小时，东经为正），不含 DST，不与 tz 同给。' },
  },
  required: [],
}

/** 参数名与 Python CLI 一一对应。使用 --key=value 保留以短横线开头的问句。 */
function toArgv(args, schema) {
  const argv = []
  for (const [key, value] of Object.entries(args)) {
    if (!Object.hasOwn(schema.properties, key)) throw new Error(`不支持参数 ${key}，请按工具说明传入。`)
    if (value == null || value === false) continue
    const flag = '--' + key.replaceAll('_', '-')
    if (value === true) argv.push(flag)
    else argv.push(`${flag}=${String(value).trim()}`)
  }
  return argv
}

const RUN_ID = /^\d{4}-\d{2}-\d{2}\/[0-9a-f]{32}$/u

async function resultOf(run, subject, flags, runId) {
  const r = await run([subject, '--inproc', ...flags])
  if (!r.ok) throw new Error((r.stderr || r.stdout || '引擎调用失败').trim().slice(-1200))
  let data
  try { data = JSON.parse(r.stdout) } catch { throw new Error('引擎未返回有效的记录，请检查插件构建。') }
  if (!RUN_ID.test(data?.run_id) || (runId && data.run_id !== runId) ||
      !data.report_path || !existsSync(data.report_path)) {
    throw new Error('报告或记录编号缺失，无法确认本次结果。')
  }
  const dir = dirname(data.report_path)
  const analysis = readJsonIfExists(join(dir, subject + '_analyze.json'))
  if (!analysis?.chart_summary || !analysis?.conclusion || (!runId && !data.brief?.trim())) {
    throw new Error('本次分析不完整，无法给出解读。')
  }
  return data
}

async function runChart(run, subject, input = {}) {
  const args = { ...input }
  try {
    const schema = subject === 'liuyao' ? LIUYAO_PARAMS : BAZI_PARAMS
    if (subject === 'liuyao') {
      if (!args.question?.trim()) return '请先说明具体想问的一件事。'
      args.mode ??= args.yao != null ? 'manual' : args.numbers != null ? 'number' : 'coin'
      if (args.numbers != null && args.mode !== 'number') return 'numbers 只用于数字起卦，不能与其他起卦方式混用。'
      if (args.yao != null && args.mode !== 'manual') return 'yao 只用于手动起卦，不能与其他起卦方式混用。'
      if (args.seed != null && args.mode !== 'coin') return 'seed 仅供铜钱起卦使用。'
      for (const key of ['yao', 'numbers']) {
        if (typeof args[key] === 'string') args[key] = args[key].replaceAll('，', ',')
      }
    } else if (args.lunar && !args.calendar) {
      args.calendar = 'lunar'
    }
    const data = await resultOf(run, subject, ['--save-run', ...toArgv(args, schema)])
    return [data.brief, `run_id：${data.run_id}`, `报告：${data.report_path}`].join('\n')
  } catch (err) {
    return `${subject === 'liuyao' ? '六爻' : '八字'}未完成。${err.message}`
  }
}

async function exportReport(run, args, enableBazi) {
  const { discipline, run_id: runId, format = 'md' } = args ?? {}
  if (!['bazi', 'liuyao'].includes(discipline) || (!enableBazi && discipline === 'bazi')) return '请指定已启用的科目。'
  if (!RUN_ID.test(runId)) return '请提供原盘的 run_id，不能通过重新排盘导出。'
  if (!['md', 'html'].includes(format)) return '两科均支持 md 和 html。'
  if (Object.keys(args).some(k => !['discipline', 'run_id', 'format'].includes(k))) {
    return '导出只接受 discipline、run_id 和 format，请勿重复传入排盘参数。'
  }
  try {
    const data = await resultOf(run, discipline, ['--from-run', runId, '--fmt', format], runId)
    return `报告：${data.report_path}`
  } catch (err) {
    return `报告导出失败。${err.message}`
  }
}

export function sectionText(enableBazi = true) {
  const bazi = enableBazi ? '八字调用 yi_bazi，单问流年传 year，未知时辰用 date。' : ''
  return `## Yi 易学工具
先确定用户所问的一件事。六爻调用 yi_liuyao。` + bazi + `原问题写入 question。
所问对象、关系或时间范围会影响判断时先澄清。
先回答问题，再说支持与制约各一条。只用工具算出的盘面、取用、强弱、格局与应期，保留候选和分歧。
一卦一事，禁止同问重摇。导出用 yi_report 和原 run_id。引擎异常不得心算替代，禁止用案例佐断。
医疗、法律、投资及重大决策以专业意见为准。古籍对齐分不代表现实命中率。`
}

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

/** 两个宿主共享参数、校验和执行逻辑，解释器和记录目录由各自入口选择。 */
export function createYiTools({ enableBazi = true, run = runEngine } = {}) {
  const tools = [
    {
      name: 'yi_liuyao',
      description: '六爻纳甲排盘与推演：起卦、装卦、世应六亲六神、旬空伏藏、动变格局与应期。返回要点与报告路径。',
      parameters: LIUYAO_PARAMS,
      execute: (args) => runChart(run, 'liuyao', args),
    },
  ]

  if (enableBazi) {
    tools.push({
      name: 'yi_bazi',
      description: '八字四柱排盘与机械推演：四柱、藏干十神、空亡、强弱、格局、大运流年。返回要点与报告路径。',
      parameters: BAZI_PARAMS,
      execute: (args) => runChart(run, 'bazi', args),
    })
  }

  tools.push({
    name: 'yi_kb',
    description: '检索经独立复核的释义与直接出处。按完整规则或书证编号查询时另列复核参照行，可能包含反例。',
    parameters: {
      type: 'object',
      properties: {
        rule_id: { type: 'string', description: '推演记录中的完整规则编号。' },
        query: { type: 'string', description: '关键词或完整书证编号（如 B001-A07）。' },
        discipline: { type: 'string', enum: enableBazi ? ['liuyao', 'bazi'] : ['liuyao'], description: '限定科目，默认搜已启用的科目。' },
        limit: { type: 'integer', description: '最多返回条数，默认 8。' },
      },
      additionalProperties: false,
    },
    execute: async (args) => searchKnowledge(args, enableBazi),
  })

  tools.push({
    name: 'yi_report',
    description: '用推演工具返回的 run_id 导出原盘。不会再起卦或重排。',
    parameters: {
      type: 'object',
      additionalProperties: false,
      properties: {
        discipline: { type: 'string', enum: enableBazi ? ['liuyao', 'bazi'] : ['liuyao'], description: '原科目。' },
        run_id: { type: 'string', description: '原工具返回的完整记录编号。' },
        format: { type: 'string', enum: ['md', 'html'], description: '默认 md，可选 html 单文件报告。' },
      },
      required: ['discipline', 'run_id'],
    },
    execute: (args) => exportReport(run, args, enableBazi),
  })

  return tools
}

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
  const tools = createYiTools({ enableBazi }).map((tool) => {
    const base = {
      ...tool,
      output: {
        schema: { type: 'string' },
        render: (_a, v) => [{ type: 'text', text: String(v) }],
      },
    }
    if (!defineTool) return base
    try {
      return defineTool(base)
    } catch {
      return base
    }
  })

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
  if (meta && !enableBazi) {
    meta.description = '六爻纳甲起卦、占问、解卦与应期。使用 Yi 工具解读并导出原盘。'
    meta.body = meta.body.split(/(?=^## )/mu).filter(section => !section.startsWith('## 八字\n')).join('')
  }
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
      text: sectionText(enableBazi),
    }))
  }
}

// ---------------------------------------------------------------------------
// 知识库检索
// ---------------------------------------------------------------------------

// 索引只含文本、整数、布尔值和空值。按生成器的顺序排列对象键，保留数组顺序。
function catalogDigest(index) {
  const { catalog_sha256, ...payload } = index
  const text = JSON.stringify(payload, (_, value) =>
    value && typeof value === 'object' && !Array.isArray(value)
      ? Object.fromEntries(Object.keys(value).sort().map(key => [key, value[key]]))
      : value)
  return createHash('sha256').update(text, 'utf8').digest('hex')
}

function searchKnowledge(args = {}, enableBazi) {
  const query = String(args.query ?? '').trim()
  const rule = String(args.rule_id ?? '').trim()
  if (!query && !rule) return '请给出检索关键词或规则编号。'
  const limit = Math.max(1, Math.min(30, Number(args.limit) || 8))
  const enabled = enableBazi ? ['liuyao', 'bazi'] : ['liuyao']
  if (args.discipline && !enabled.includes(args.discipline)) return '请指定已启用的科目。'
  const hits = []
  const unavailable = []
  for (const subject of args.discipline ? [args.discipline] : enabled) {
    const file = join(ENGINE_DIR, 'skills', subject, 'data', 'rules', 'reviewed.json')
    const index = readJsonIfExists(file)
    if (index?.schema !== 'yi-reviewed/1' || index.subject !== subject || !Array.isArray(index.entries)
        || !index.catalog_sha256 || catalogDigest(index) !== index.catalog_sha256) {
      unavailable.push(subject === 'bazi' ? '八字' : '六爻')
      continue
    }
    for (const entry of index.entries) {
      if (!['independent_model', 'external'].includes(entry?.review_status)) continue
      if (!['concept', 'quote', 'rule'].includes(entry.kind)) continue
      if (!['source_sha256', 'review_sha256'].every(k => /^[0-9a-f]{64}$/u.test(entry[k]))) continue
      if (!['claim_id', 'summary', 'book', 'edition'].every(k => typeof entry[k] === 'string' && entry[k].trim())) continue
      if (!Array.isArray(entry.locations) || !entry.locations.length ||
          !entry.locations.every(p => p?.anchor && p.chapter && Number.isInteger(p.line) && p.line > 0)) continue
      if (rule && rule !== entry.rule_id) continue
      const source = entry.locations.map(p => p.chapter + ' 第' + p.line + '行').join('、')
      const label = [entry.rule_id, entry.claim_id].filter(Boolean).join(' · ')
      let hit = [label, entry.summary, entry.book + ' ' + entry.edition + ' ' + source].join('\n')
      if (/^B\d{3,}-A\d{2,}$/u.test(query) ? entry.claim_id !== query : !hit.includes(query)) continue
      const refs = index.review_lines?.[entry.claim_id]
      if ((rule || query === entry.claim_id || query === entry.rule_id) && Array.isArray(refs) && refs.length) {
        hit += '\n复核参照（含上下文或反例）　同版第' + refs.join('、') + '行'
      }
      hits.push(hit)
      if (hits.length >= limit) return hits.join('\n\n')
    }
  }
  if (unavailable.length) hits.push(unavailable.join('、') + '书证索引缺失或校验失败，暂不引用。')
  return hits.join('\n\n') || '已复核的知识索引中没有匹配条目。'
}
