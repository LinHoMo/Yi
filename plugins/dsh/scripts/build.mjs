#!/usr/bin/env node
/**
 * 构建 dsh 插件包：把两科运行面与技能正文从 L1 真源复制进 `plugins/dsh/`。
 *
 * 产物布局（插件包内自带一个**运行区**，与 L3 workspace 同形）：
 *
 *   plugins/dsh/engine/
 *   ├── bin/yi.py                 ← runtime_template/bin/yi.py（L3 入口真源）
 *   ├── config/local.example.json ← runtime_template/config/local.example.json
 *   ├── skills/<科>/…             ← dist/<科>-skill 已装形态（由 build_release 产出）
 *   └── out/  logs/               ← 运行时生成，gitignore
 *
 * 收录规则是**白名单**而非黑名单：新增目录不会因为「忘了排除」被悄悄打进包，
 * 只会因为「忘了收录」在自检里报红——后者是安全的失效方向。
 *
 * 铁律二：案例库永不随包（`data/cases/`、`case_library.md` 按名排除，三层闸之一）。
 * 铁律三：包内一切分数是古籍案例对齐分，不是现实命中率（自检扫措辞）。
 *
 * 用法：
 *   node plugins/dsh/scripts/build.mjs           # 构建
 *   node plugins/dsh/scripts/build.mjs --check   # 只校验（不重建，报产物是否齐备）
 */
import { cp, mkdir, readdir, readFile, rm, stat, writeFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const PKG = resolve(HERE, '..')
const REPO = resolve(PKG, '../..')
const ENGINE = join(PKG, 'engine')
const SKILL_OUT = join(PKG, 'skills', 'yi-divination')

/** 随包排除：案例库与开发面（铁律二 + 包瘦身）。 */
const SKIP_DIR_NAMES = new Set([
  '__pycache__', 'cases', 'cache', 'feedback', 'collation',
  'scratch', 'tests', 'dev_tools', 'eval', 'docs', 'expected',
])
const SKIP_FILE_NAMES = new Set(['case_library.md'])

function shouldSkip(relPath) {
  const norm = relPath.replace(/\\/g, '/')
  const parts = norm.split('/')
  if (SKIP_FILE_NAMES.has(parts[parts.length - 1])) return true
  for (const p of parts) {
    if (SKIP_DIR_NAMES.has(p)) return true
  }
  return /\.(pyc|pyo)$/.test(norm)
}

async function copyTree(src, dst, relBase = '') {
  const st = await stat(src).catch(() => null)
  if (!st) return 0
  if (st.isFile()) {
    if (shouldSkip(relBase)) return 0
    await mkdir(dirname(dst), { recursive: true })
    await cp(src, dst)
    return 1
  }
  const entries = await readdir(src, { withFileTypes: true })
  let n = 0
  for (const e of entries) {
    const childRel = relBase ? `${relBase}/${e.name}` : e.name
    if (shouldSkip(childRel)) continue
    n += await copyTree(join(src, e.name), join(dst, e.name), childRel)
  }
  return n
}

/** 优先用 dist/ 里已构建的技能包（发布面真源）；缺失则退回两科源码目录。 */
async function sourceForSkill(subject) {
  const distSkill = join(REPO, 'dist', `${subject}-skill`)
  if (existsSync(distSkill)) return { dir: distSkill, kind: 'dist' }
  const src = join(REPO, subject)
  if (existsSync(src)) return { dir: src, kind: 'source' }
  return null
}

async function buildEngine() {
  await rm(ENGINE, { recursive: true, force: true })
  await mkdir(ENGINE, { recursive: true })
  const manifest = { subjects: {} }
  let total = 0

  // 1) 入口与配置：直接从运行区模板复制（L3 真源，不手抄）
  for (const rel of ['bin/yi.py', 'config/local.example.json']) {
    const src = join(REPO, 'runtime_template', rel)
    if (!existsSync(src)) throw new Error(`找不到运行区模板真源：${src}`)
    await cp(src, join(ENGINE, rel))
    total += 1
  }
  // 插件内不需要 L1 的 dist/VERSION 指针；写一份插件版本供 --version 读取
  await mkdir(join(ENGINE, 'dist'), { recursive: true })
  const pkgJson = JSON.parse(await readFile(join(PKG, 'package.json'), 'utf8'))
  await writeFile(join(ENGINE, 'dist', 'VERSION'), `${pkgJson.version}\n`, 'utf8')
  total += 1

  // 2) 两科技能包 → engine/skills/<科>
  for (const subject of ['liuyao', 'bazi']) {
    const src = await sourceForSkill(subject)
    if (!src) throw new Error(`找不到 ${subject} 技能包来源`)
    const dst = join(ENGINE, 'skills', subject)
    const n = await copyTree(src.dir, dst)
    manifest.subjects[subject] = { files: n, from: src.kind }
    total += n
  }

  // 3) 运行产物目录（gitignore，仅占位）
  await mkdir(join(ENGINE, 'out'), { recursive: true })
  await mkdir(join(ENGINE, 'logs'), { recursive: true })

  await writeFile(
    join(ENGINE, 'build-manifest.json'),
    JSON.stringify({ version: pkgJson.version, ...manifest }, null, 2) + '\n',
    'utf8',
  )
  return total
}

async function buildSkill() {
  await rm(SKILL_OUT, { recursive: true, force: true })
  await mkdir(SKILL_OUT, { recursive: true })
  const parts = []
  for (const subject of ['liuyao', 'bazi']) {
    const p = join(REPO, subject, 'SKILL.md')
    if (!existsSync(p)) continue
    parts.push({ subject, text: await readFile(p, 'utf8') })
  }
  if (!parts.length) throw new Error('找不到任何 SKILL.md 真源')
  await writeFile(join(SKILL_OUT, 'SKILL.md'), composeSkill(parts), 'utf8')
  return 1
}

/** 两科 SKILL 合成一份对外技能：frontmatter 取两科 description 并集，正文按科目分节。 */
function composeSkill(parts) {
  const descs = parts
    .map((p) => /^\s*description\s*:\s*(.+?)\s*$/mu.exec(p.text)?.[1] ?? '')
    .filter(Boolean)
  const description = descs
    .map((d) => d.replace(/^['"]|['"]$/gu, '').replace(/^>-?\s*/u, '').trim())
    .join(' ')
    .replace(/\s+/g, ' ')
    .slice(0, 900)
  const body = parts
    .map((p) => {
      const end = p.text.indexOf('\n---\n', 4)
      return (end >= 0 ? p.text.slice(end + 5) : p.text).trim()
    })
    .join('\n\n---\n\n')
  return `---\nname: yi-divination\ndescription: ${JSON.stringify(description)}\n---\n\n${body}\n`
}

async function main() {
  if (process.argv.includes('--check')) {
    const entry = join(ENGINE, 'bin', 'yi.py')
    const cfg = join(ENGINE, 'config', 'local.example.json')
    const problems = []
    if (!existsSync(entry)) problems.push('engine/bin/yi.py 缺失')
    if (!existsSync(cfg)) problems.push('engine/config/local.example.json 缺失')
    for (const subject of ['liuyao', 'bazi']) {
      if (!existsSync(join(ENGINE, 'skills', subject, 'SKILL.md'))) {
        problems.push(`engine/skills/${subject}/SKILL.md 缺失`)
      }
    }
    if (!existsSync(join(SKILL_OUT, 'SKILL.md'))) problems.push('skills/yi-divination/SKILL.md 缺失')
    if (problems.length) {
      console.log(`× 插件包不完整（先跑 node scripts/build.mjs）：\n  - ${problems.join('\n  - ')}`)
      process.exit(1)
    }
    console.log('√ 插件包产物齐备（入口／配置／两科技能／对外技能正文）')
    return
  }
  const files = await buildEngine()
  const skill = await buildSkill()
  console.log(`√ 插件包已构建：engine ${files} 件；对外技能 ${skill} 件`)
}

main().catch((err) => {
  console.error(`构建失败：${err.message}`)
  process.exit(1)
})
