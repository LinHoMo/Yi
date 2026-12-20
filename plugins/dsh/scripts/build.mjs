#!/usr/bin/env node
/**
 * 在临时目录构建并验证新包，只同步有差异的引擎与技能。
 * --dry-run 只列差异，--check 只检查现有产物是否齐备。
 */
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const PKG = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const REPO = resolve(PKG, '../..')
const subjects = ['liuyao', 'bazi']
const generated = ['engine/bin/yi.py', 'engine/config/local.example.json', 'engine/dist/VERSION',
  'engine/build-manifest.json', 'skills/yi-divination/SKILL.md']
const skip = new Set(['__pycache__', 'cases', 'cache', 'feedback', 'collation', 'scratch',
  'tests', 'dev_tools', 'eval', 'docs', 'expected', 'case_library.md'])

function stagePackage(root) {
  const dist = join(root, 'dist')
  const pkg = join(root, 'package')
  const run = (cmd, args) => execFileSync(cmd, args, {
    cwd: REPO, windowsHide: true, encoding: 'utf8',
    env: { ...process.env, PYTHONUTF8: '1', PYTHONDONTWRITEBYTECODE: '1' },
  })
  // 始终用本次源码打包，避免旧 dist 与插件壳不同步。
  const py = process.env.DSH_PYTHON || (process.platform === 'win32' ? 'python' : 'python3')
  run(py, ['devkit/build_release.py', '--out', dist, '--allow-outside'])
  for (const rel of ['package.json', 'src', 'scripts', 'locale', 'icon.svg', 'cordis.patch.yml', 'docs', 'README.md']) {
    cpSync(join(PKG, rel), join(pkg, rel), { recursive: true })
  }
  const manifest = { version: JSON.parse(readFileSync(join(pkg, 'package.json'))).version, subjects: {} }
  const files = [...generated]
  for (const rel of ['bin/yi.py', 'config/local.example.json']) {
    cpSync(join(REPO, 'runtime_template', rel), join(pkg, 'engine', rel))
  }
  for (const subject of subjects) {
    const src = join(dist, subject + '-skill')
    const dst = join(pkg, 'engine', 'skills', subject)
    const before = files.length
    cpSync(src, dst, { recursive: true, filter: path =>
      !skip.has(basename(path)) && !/\.py[co]$/u.test(path) })
    for (const entry of readdirSync(dst, { recursive: true, withFileTypes: true })) {
      if (entry.isFile()) files.push(relative(pkg, join(entry.parentPath, entry.name)))
    }
    manifest.subjects[subject] = { files: files.length - before, from: 'dist' }
  }
  mkdirSync(join(pkg, 'engine', 'dist'), { recursive: true })
  writeFileSync(join(pkg, 'engine', 'dist', 'VERSION'), manifest.version + '\n')
  writeFileSync(join(pkg, 'engine', 'build-manifest.json'), JSON.stringify(manifest, null, 2) + '\n')
  const header = '---\nname: yi-divination\ndescription: 六爻纳甲起卦、占问、解卦与应期，八字四柱排盘、格局、调候、大运和流年。使用 Yi 工具解读并导出原盘。\n---\n\n'
  mkdirSync(join(pkg, 'skills', 'yi-divination'), { recursive: true })
  writeFileSync(join(pkg, 'skills', 'yi-divination', 'SKILL.md'), header + readFileSync(join(pkg, 'docs', 'DETAIL.md'), 'utf8'))
  process.stdout.write(run(process.execPath, [join(pkg, 'scripts', 'selftest.mjs')]))
  return { pkg, files }
}

function main() {
  if (process.argv.includes('--check')) {
    const required = generated.concat(subjects.map(s => 'engine/skills/' + s + '/SKILL.md'))
    const missing = required.filter(rel => !existsSync(join(PKG, rel)))
    if (missing.length) throw new Error('插件包缺件 ' + missing.join(', '))
    console.log('√ 插件包产物齐备')
    return
  }
  const preview = process.argv.includes('--dry-run')
  const root = mkdtempSync(join(resolve(tmpdir()), 'yi-dsh-build-'))
  try {
    const { pkg, files } = stagePackage(root)
    let updated = 0
    for (const rel of files.sort()) {
      const dst = join(PKG, rel)
      const src = join(pkg, rel)
      if (existsSync(dst) && (rel === 'engine/config/local.example.json' ||
          readFileSync(dst).equals(readFileSync(src)))) continue
      console.log(rel)
      if (!preview) cpSync(src, dst)
      updated++
    }
    console.log(`√ 已核对 ${files.length} 件，${preview ? '拟更新' : '已更新'} ${updated} 件`)
  } finally {
    if (dirname(root) === resolve(tmpdir()) && basename(root).startsWith('yi-dsh-build-')) {
      rmSync(root, { recursive: true, force: true, maxRetries: 3 })
    }
  }
}

try { main() } catch (err) {
  console.error(err.stdout || '', err.message)
  process.exitCode = 1
}
