#!/usr/bin/env node
/**
 * 插件包自检（判红即 exit≠0）。
 *
 * 五段：
 *  1. 产物齐备（入口／配置／两科技能／对外技能正文）
 *  2. 案例库零泄漏（铁律二）：包内不得出现 data/cases 或 case_library.md
 *  3. 口径措辞（铁律三）：不得以肯定语气把对齐分说成预测率
 *  4. 临时运行区并发调用两科工具，按原记录导出，核对前后盘面。
 *  5. 临时缺件夹具和坏输入必须被拒绝。
 */
import assert from 'node:assert/strict'
import { cpSync, existsSync, mkdirSync, mkdtempSync, realpathSync, rmSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, join, resolve, dirname } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const PKG = process.env.YI_DSH_PACKAGE_ROOT
  ? resolve(process.env.YI_DSH_PACKAGE_ROOT) : resolve(HERE, '..')
const ENGINE = join(PKG, 'engine')
const SELF = fileURLToPath(import.meta.url)

const FORBIDDEN_PHRASES = ['预测准确率', '断事如神', '预测率 99', '命中率 99']
const NEGATION_MARKERS = ['不得', '禁止', '不是', '不声称', '不要', '勿', '禁', '不做', '不输出', '严禁', 'FORBIDDEN']
const CASE_MARKERS = ['case_library.md', 'data/cases', 'data\\cases', 'case_quote_exempt.json',
  'pattern_book_cases.json', 'test_seal.json']

function walk(dir, out = []) {
  let entries = []
  try { entries = readdirSync(dir, { withFileTypes: true }) } catch { return out }
  for (const e of entries) {
    const p = join(dir, e.name)
    if (e.isDirectory()) walk(p, out)
    else out.push(p)
  }
  return out
}

function checkArtifacts(PKG = resolve(HERE, '..')) {
  const ENGINE = join(PKG, 'engine')
  const problems = []
  const need = [
    join(ENGINE, 'bin', 'yi.py'),
    join(ENGINE, 'config', 'local.example.json'),
    join(ENGINE, 'skills', 'liuyao', 'SKILL.md'),
    join(ENGINE, 'skills', 'bazi', 'SKILL.md'),
    join(PKG, 'skills', 'yi-divination', 'SKILL.md'),
    join(PKG, 'src', 'index.js'),
    join(PKG, 'cordis.patch.yml'),
    join(PKG, 'locale', 'zh.json'),
    join(PKG, 'icon.svg'),
  ]
  for (const p of need) if (!existsSync(p)) problems.push(`缺件：${p.replace(PKG, '<pkg>')}`)
  return problems
}

function checkCaseIsolation() {
  const problems = []
  for (const f of walk(join(ENGINE, 'skills'))) {
    const rel = f.replace(PKG, '').replace(/\\/g, '/')
    for (const marker of CASE_MARKERS) {
      if (rel.includes(marker)) problems.push(`案例库泄漏进包：${rel}`)
    }
  }
  return problems
}

/**
 * 口径措辞：判「以肯定语气使用该词」，不是「出现该词」。
 * 禁令原文（「不得出现预测准确率」「不是现实命中率」）必须放行——
 * 否则这道门会逼人删掉口径声明本身（同 AGENTS §四.8 的负例落点纪律）。
 */
function checkWording() {
  const problems = []
  for (const f of ['src', 'scripts', 'skills', 'docs', 'locale', 'README.md', 'package.json']
    .flatMap(rel => rel.includes('.') ? [join(PKG, rel)] : walk(join(PKG, rel)))) {
    if (!/\.(md|js|mjs|json)$/.test(f)) continue
    if (f === SELF) continue
    const text = readFileSync(f, 'utf8')
    for (const phrase of FORBIDDEN_PHRASES) {
      let idx = text.indexOf(phrase)
      while (idx >= 0) {
        const ctx = text.slice(Math.max(0, idx - 40), idx + phrase.length + 40)
        const negated = NEGATION_MARKERS.some((m) => ctx.includes(m))
        if (!negated) {
          problems.push(`口径措辞违规（${phrase}，非禁令语境）：${f.replace(PKG, '<pkg>')}`)
          break
        }
        idx = text.indexOf(phrase, idx + 1)
      }
    }
  }
  return problems
}

async function checkEngineRuns() {
  // 引擎会在技能目录写计算缓存。连同配置、报告、日志一起隔离到临时运行区。
// 临时根必须先规范化：Windows 上 tmpdir() 可能是 8.3 短名（CI runner 的 `RUNNER~1`），
// 而引擎侧 `bin/yi.py` 对工作区做了 `Path.resolve()`，会把它展开成长名；两份字符串
// 就对不上，`brief.includes(join(dir, ...))` 会误红（第八百九十一批修）。
const TMP = (() => {
  try { return realpathSync.native(resolve(tmpdir())) } catch { return resolve(tmpdir()) }
})()
const root = mkdtempSync(join(TMP, 'yi-dsh-test-'))
  const workspace = join(root, 'private')
  const previous = process.env.YI_DSH_WORKSPACE
  process.env.YI_DSH_WORKSPACE = workspace
  try {
    for (const rel of ['package.json', 'src', 'skills/yi-divination/SKILL.md', 'engine/bin/yi.py']) {
      cpSync(join(PKG, rel), join(root, rel), { recursive: true })
    }
    assert(checkArtifacts(root).some(p => p.includes('local.example.json')), '缺件自检没有判红')
    const skills = join(root, 'engine', 'skills')
    cpSync(join(ENGINE, 'skills'), skills, {
      recursive: true,
      filter: path => !['cache', '__pycache__'].includes(basename(path)) && !/\.py[co]$/u.test(path),
    })
    const configDir = join(root, 'engine', 'config')
    mkdirSync(configDir)
    const config = JSON.parse(readFileSync(join(ENGINE, 'config', 'local.example.json')))
    writeFileSync(join(configDir, 'local.json'), JSON.stringify({
      ...config, skills_dir: skills, out_dir: 'out', logs_dir: 'logs',
    }))
    const { apply } = await import(pathToFileURL(join(root, 'src', 'index.js')))
    const restricted = []
    let prompt, limited
    apply({
      effect: register => register(),
      tools: { register: tool => restricted.push(tool.name) },
      systemPrompt: { section: section => { prompt = section.text } },
      get: () => ({ registerProvider: factory => { limited = factory() } }),
    }, { enableBazi: false })
    assert.deepEqual(restricted, ['yi_liuyao', 'yi_kb', 'yi_report'])
    const [candidate] = await limited.list()
    const guide = (await limited.get(candidate)).content
    assert.match(guide, /yi_report.*run_id/u)
    assert.doesNotMatch(prompt + candidate.description + guide, /yi_bazi|八字/u)
    const tools = new Map()
    let provider
    apply({
      effect: register => register(),
      tools: { register: tool => tools.set(tool.name, tool) },
      get: () => ({ registerProvider: factory => { provider = factory() } }),
    })
    const [skill] = await provider.list()
    assert.match((await provider.get(skill)).content, /yi_report.*run_id/u)
    const call = (name, args) => tools.get('yi_' + name).execute(args)
    for (const { parameters } of tools.values()) {
      assert.equal(parameters.type, 'object')
      assert.equal(parameters.additionalProperties, false)
      assert(!Object.hasOwn(parameters, 'anyOf'), 'DSH 对象参数不支持 anyOf')
    }
    assert.match(await call('kb', {}), /检索关键词或规则编号/u)
    const query = { discipline: 'liuyao', query: 'B001-A07' }
    assert.match(await call('kb', query), /用神章第八 第525行\n复核参照.*第452、527行/u)
    assert.doesNotMatch(await call('kb', { ...query, query: '用神' }), /复核参照/u)
    assert.match(await call('kb', { discipline: 'bazi', rule_id: 'qianli.pattern' }), /B010-A08[^]*复核参照.*1385、1386行/u)
    const catalog = join(skills, 'liuyao', 'data', 'rules', 'reviewed.json')
    const originalCatalog = readFileSync(catalog)
    const changed = JSON.parse(originalCatalog)
    changed.entries[0].summary = '未经审定的替代内容'
    writeFileSync(catalog, JSON.stringify(changed))
    assert.match(await call('kb', query), /校验失败/u)
    writeFileSync(catalog, originalCatalog)
    const run = async (name, args) => {
      const brief = await call(name, args)
      const id = /^run_id：(.+)$/mu.exec(brief)?.[1]
      assert(id, brief.slice(0, 300))
      assert(!brief.includes('Traceback') && !brief.includes('[WARN]'))
      const dir = join(workspace, 'out', id)
      assert(brief.includes(join(dir, name + '_report.md')))
      const analysis = JSON.parse(readFileSync(join(dir, name + '_analyze.json')))
      return { id, dir, brief, analysis }
    }
    const [year, unknown, manual, numbers] = await Promise.all([
      run('bazi', { datetime: '1990-05-20 12:00', gender: '男', profile: 'bazi.profile.engine_default', compare_profile: 'bazi.profile.qianli_minggao', question: '1990年出生，2026年换工作如何' }),
      run('bazi', { date: '1990-05-20' }),
      run('liuyao', { datetime: '2026-12-10 15:00', question: '下周面试能收到录用通知吗', compare_profile: 'liuyao.profile.yimao', yao: '7，8，9，7，6，8' }),
      run('liuyao', { datetime: '2026-12-18 08:43', question: '本周还有回款吗', numbers: '1,3,9' }),
    ])
    assert.equal(new Set([year.id, unknown.id, manual.id, numbers.id]).size, 4)
    assert.deepEqual(year.analysis.conclusion.liunian.map(y => y.year), [2026])
    assert.match(year.brief, /丙午/u)
    assert.match(year.brief, /新旧岗位/u)
    assert.match(await call('bazi', { datetime: '1990-05-20 12:00', question: '2026年换工作', year: 2025 }), /不一致/u)
    assert.match(unknown.brief, /三柱/u)
    const period = await call('bazi', { date: '1990-05-20', period: '上午' })
    assert.match(period, /候选时支.*卯、辰、巳、午/u)
    assert(!period.includes('run_id'))
    assert.match(await call('bazi', { date: '1990-05-20', lunar: '2024-1-1' }), /只能选一项/u)
    assert.match(manual.brief, /求职|录用/u)
    assert.match(numbers.brief, /款/u)
    assert.equal(year.analysis.profile.source, 'explicit')
    assert.equal(year.analysis.profile_comparison.profile.id, 'bazi.profile.qianli_minggao')
    assert.equal(manual.analysis.profile_comparison.profile.id, 'liuyao.profile.yimao')
    for (const [discipline, rule_id] of [['bazi', 'ming.strength'], ['liuyao', 'liuyao.wealth_use']]) {
      const result = await call('kb', { discipline, rule_id })
      assert(result.includes(rule_id) && /第\d+行/u.test(result), result)
      assert.equal(await call('kb', { discipline, query: rule_id }), result)
    }
    assert(!existsSync(join(root, 'engine', 'logs')))
    assert(!existsSync(join(root, 'engine', 'out')))
    const legacy = join(root, 'engine', 'out', year.id)
    cpSync(year.dir, legacy, { recursive: true })
    const htmlBazi = { discipline: 'bazi', run_id: year.id, format: 'html' }
    const exports = await Promise.all([call('report', htmlBazi), call('report', htmlBazi)])
    for (const result of exports) assert.equal(result, '报告：' + join(year.dir, 'bazi_report.html'))
    assert(!readdirSync(year.dir).some(name => name.startsWith('.bazi_')))
    assert.match(readFileSync(join(year.dir, 'bazi_report.html'), 'utf8'), /2026/u)
    process.env.YI_DSH_WORKSPACE = join(root, 'fresh')
    assert.equal(await call('report', htmlBazi), '报告：' + join(legacy, 'bazi_report.html'))
    process.env.YI_DSH_WORKSPACE = workspace
    assert.match(await call('kb', { rule_id: 'unknown' }), /没有匹配/u)
    const original = () => ['chart.json', 'analyze.json', 'report.md'].map(s =>
      readFileSync(join(manual.dir, 'liuyao_' + s), 'utf8'))
    const before = original()
    const params = { discipline: 'liuyao', run_id: manual.id, format: 'html' }
    const html = join(manual.dir, 'liuyao_report.html')
    assert.equal(await call('report', params), '报告：' + html)
    assert.match(readFileSync(html, 'utf8'), /录用通知/u)
    assert.deepEqual(original(), before)
    // 旧包缺少新书证与年月投影。原记录必须在交回编号前已经包含两种格式。
    const [debt, months] = await Promise.all([
      run('liuyao', { datetime: '2026-12-25 15:00', question: '索债能否收回欠款',
        yao: '7,7,7,7,8,8', compare_profile: 'liuyao.profile.yimao' }),
      run('liuyao', { datetime: '2026-09-15 12:00', question: '回款几月份到账？', yao: '7,9,8,7,7,8' }),
    ])
    const savedLogs = readdirSync(join(workspace, 'logs'))
    for (const [saved, marker] of [[debt, 'B009-A14'], [months, '月份参考']]) {
      const path = join(saved.dir, 'liuyao_report.html')
      const snapshot = readFileSync(path, 'utf8')
      assert(snapshot.includes(marker) && readFileSync(join(saved.dir, 'liuyao_report.md'), 'utf8').includes(marker))
      assert.equal(await call('report', { ...params, run_id: saved.id }), '报告：' + path)
      assert.equal(readFileSync(path, 'utf8'), snapshot)
    }
    assert.deepEqual(readdirSync(join(workspace, 'logs')), savedLogs)
    assert.match(await call('report', { discipline: 'liuyao' }), /run_id/u)
    assert.match(await call('report', { ...params, run_id: year.id }), /完整分析/u)
    assert.match(await call('liuyao', { question: '明天会下雨吗', mode: 'time', seed: 1 }), /seed/u)
    const out = join(workspace, 'out')
    const records = () => readdirSync(out, { recursive: true }).filter(name => dirname(name) !== '.').sort()
    const prior = records()
    assert.match(await call('liuyao', { question: '明天会下雨吗', numbers: '3,5' }), /未完成/u)
    assert.deepEqual(records(), prior)
    return []
  } catch (err) {
    return [err.stack || err.message]
  } finally {
    if (previous === undefined) delete process.env.YI_DSH_WORKSPACE
    else process.env.YI_DSH_WORKSPACE = previous
    if (dirname(root) === resolve(tmpdir()) && basename(root).startsWith('yi-dsh-test-')) {
      rmSync(root, { recursive: true, force: true, maxRetries: 3 })
    }
  }
}

async function main() {
  const sections = [
    ['产物齐备', checkArtifacts()],
    ['案例库隔离', checkCaseIsolation()],
    ['口径措辞', checkWording()],
    ['并发推演、原盘导出与负例', await checkEngineRuns()],
  ]
  let bad = 0
  for (const [label, problems] of sections) {
    if (problems.length) {
      bad += 1
      console.log(`  × ${label}：${problems.length} 项`)
      for (const p of problems.slice(0, 6)) console.log(`      - ${p}`)
    } else {
      console.log(`  √ ${label}`)
    }
  }

  if (bad) {
    console.log(`× 自检未过：${bad} 段红`)
    process.exit(1)
  }
  console.log('√ 插件包自检全绿（产物／案例隔离／措辞／引擎真跑／负例）')
}

main().catch((err) => {
  console.error(`自检异常：${err.message}`)
  process.exit(1)
})
