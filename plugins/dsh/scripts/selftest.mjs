#!/usr/bin/env node
/**
 * 插件包自检（判红即 exit≠0）。
 *
 * 五段：
 *  1. 产物齐备（入口／配置／两科技能／对外技能正文）
 *  2. 案例库零泄漏（铁律二）：包内不得出现 data/cases 或 case_library.md
 *  3. 口径措辞（铁律三）：不得以肯定语气把对齐分说成预测率
 *  4. 引擎真跑：两科各跑一次，断言 rc=0 且产出报告文件
 *  5. 负例自证：移走一份产物 → 第 1 段必须判红（证明这段有齿）
 */
import { existsSync, rmSync, readdirSync, readFileSync, renameSync } from 'node:fs'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { runEngine, parseReportPath } from '../src/index.js'

const HERE = dirname(fileURLToPath(import.meta.url))
const PKG = resolve(HERE, '..')
const ENGINE = join(PKG, 'engine')
const SELF = fileURLToPath(import.meta.url)

const FORBIDDEN_PHRASES = ['预测准确率', '断事如神', '预测率 99', '命中率 99']
const NEGATION_MARKERS = ['不得', '禁止', '不是', '不声称', '不要', '勿', '禁', '不做', '不输出', '严禁', 'FORBIDDEN']
const CASE_MARKERS = ['case_library.md', 'data/cases', 'data\\cases']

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

function checkArtifacts() {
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
  for (const f of walk(ENGINE)) {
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
  for (const f of walk(PKG)) {
    if (!/\.(md|js|mjs|json)$/.test(f)) continue
    if (f === SELF) continue
    if (f.includes(`${join(PKG, 'engine')}`)) continue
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
  const problems = []
  const cases = [
    ['bazi', ['bazi', '--datetime', '1990-05-20 12:00', '--gender', '男']],
    ['liuyao', ['liuyao', '--mode', 'manual', '--yao', '7,8,9,7,6,8', '--question', '自检用占问']],
  ]
  for (const [label, argv] of cases) {
    const r = await runEngine(argv)
    if (!r.ok) {
      problems.push(`${label} 引擎 rc=${r.code}：${(r.stderr || r.stdout).trim().slice(0, 300)}`)
      continue
    }
    const report = parseReportPath(r.stdout)
    if (!report || !existsSync(report)) {
      problems.push(`${label} 未产出报告文件（stdout=${r.stdout.trim().slice(0, 200)}）`)
    }
  }
  return problems
}

/** 负例自证：临时移走一份产物，产物段必须判红；无论成败都复原。 */
function negativeProbe() {
  const probe = join(ENGINE, 'config', 'local.example.json')
  if (!existsSync(probe)) return false
  const backup = probe + '.selftest-bak'
  rmSync(backup, { force: true })
  try {
    renameSync(probe, backup)
    return checkArtifacts().some((p) => p.includes('local.example.json'))
  } finally {
    if (existsSync(backup)) renameSync(backup, probe)
  }
}

async function main() {
  const sections = [
    ['产物齐备', checkArtifacts()],
    ['案例库隔离', checkCaseIsolation()],
    ['口径措辞', checkWording()],
    ['引擎真跑', await checkEngineRuns()],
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

  const negativeOk = negativeProbe()
  console.log(`  ${negativeOk ? '√' : '×'} 负例自证（移走 local.example.json → 产物段判红）`)
  if (!negativeOk) bad += 1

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
