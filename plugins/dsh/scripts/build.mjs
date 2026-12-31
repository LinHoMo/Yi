#!/usr/bin/env node
/**
 * 在临时目录构建并验证新包，只同步有差异的引擎与技能。
 * --dry-run 只列差异，--check 只检查现有产物是否齐备。
 */
import { execFileSync, execSync } from 'node:child_process'
import { createHash, randomUUID } from 'node:crypto'
import assert from 'node:assert/strict'
import { closeSync, lstatSync, openSync, renameSync, cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const PKG = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const REPO = resolve(PKG, '../..')
const subjects = ['liuyao', 'bazi']
const generated = ['engine/bin/yi.py', 'engine/config/local.example.json', 'engine/dist/VERSION',
  'engine/build-manifest.json', 'skills/yi-divination/SKILL.md']
const manifestFile = 'engine/build-manifest.json'

function managedPath(base, rel) {
  const parts = rel.split('/')
  if ((!generated.includes(rel) && !/^engine\/skills\/(bazi|liuyao)\//u.test(rel)) ||
      parts.some(p => !p || p === '.' || p === '..' || /[:\\]/u.test(p))) {
    throw new Error('清单路径越界：' + rel)
  }
  let path = base
  for (const part of parts) {
    path = join(path, part)
    if (lstatSync(path, { throwIfNoEntry: false })?.isSymbolicLink()) throw new Error('产物路径含链接：' + rel)
  }
  return path
}

const skip = new Set(['__pycache__', 'cases', 'cache', 'feedback', 'collation', 'scratch',
  'tests', 'dev_tools', 'eval', 'docs', 'expected', 'case_library.md'])

function skillText(folder) {
  const header = '---\nname: yi-divination\ndescription: 六爻纳甲起卦、占问、解卦与应期，八字四柱排盘、格局、调候、大运和流年。使用 Yi 工具解读并导出原盘。\n---\n\n'
  return header + readFileSync(join(folder, 'docs', 'DETAIL.md'), 'utf8')
}

function stagePackage(root, archive = false) {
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
  for (const rel of ['LICENSE', 'NOTICE.md']) cpSync(join(REPO, rel), join(pkg, rel))
  const manifest = { version: JSON.parse(readFileSync(join(pkg, 'package.json'))).version, subjects: {} }
  const files = generated.filter(x => x !== 'engine/build-manifest.json')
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
      if (entry.isFile()) files.push(relative(pkg, join(entry.parentPath, entry.name)).replaceAll('\\', '/'))
    }
    manifest.subjects[subject] = { files: files.length - before, from: 'dist' }
  }
  mkdirSync(join(pkg, 'engine', 'dist'), { recursive: true })
  writeFileSync(join(pkg, 'engine', 'dist', 'VERSION'), manifest.version + '\n')
  mkdirSync(join(pkg, 'skills', 'yi-divination'), { recursive: true })
  writeFileSync(join(pkg, 'skills', 'yi-divination', 'SKILL.md'), skillText(pkg))
  files.push('skills/yi-divination/SKILL.md')
  manifest.generated_files = Object.fromEntries([...new Set(files)].sort().map(rel =>
    [rel, createHash('sha256').update(readFileSync(join(pkg, rel))).digest('hex')]))
  writeFileSync(join(pkg, 'engine', 'build-manifest.json'), JSON.stringify(manifest, null, 2) + '\n')
  process.stdout.write(execFileSync(process.execPath, [join(pkg, 'scripts', 'selftest.mjs')], {
    cwd: REPO, windowsHide: true, encoding: 'utf8',
    env: { ...process.env, YI_DSH_PACKAGE_ROOT: pkg },
  }))
  const pack = archive ? 'npm pack --json --ignore-scripts' : 'npm pack --dry-run --json --ignore-scripts'
  const packed = JSON.parse(execSync(pack, {
    cwd: pkg, encoding: 'utf8', windowsHide: true,
    env: { ...process.env, npm_config_loglevel: 'silent' },
    stdio: ['ignore', 'pipe', 'pipe'],
  }))
  const names = (packed[0]?.files || []).map(entry => entry.path.replaceAll('\\', '/'))
  for (const required of ['LICENSE', 'NOTICE.md', 'package.json', 'src/index.js', 'cordis.patch.yml',
    'engine/bin/yi.py', 'engine/skills/bazi/scripts/chart.py',
    'engine/skills/liuyao/scripts/chart.py', 'skills/yi-divination/SKILL.md']) {
    if (!names.includes(required)) throw new Error('npm 实际归档漏件：' + required)
  }
  for (const rel of names) {
    if (/(^|\/)(?:cases|cache|feedback|__pycache__|node_modules|scratch)(\/|$)/u.test(rel)
        || rel.endsWith('/case_library.md') || /\.py[co]$/u.test(rel)) {
      throw new Error('npm 实际归档夹带禁用内容：' + rel)
    }
  }
  if (archive) {
    const filename = packed[0].filename
    if (basename(filename) !== filename || !filename.endsWith('.tgz')) throw new Error('npm 归档名异常')
    return { pkg, archive: join(pkg, filename), dist }
  }
  return { pkg }
}

function verifyInstalledArtifacts(base = PKG) {
  const manifestPath = managedPath(base, manifestFile)
  if (!existsSync(manifestPath)) throw new Error('缺 engine/build-manifest.json')
  const manifest = JSON.parse(readFileSync(manifestPath, 'utf8'))
  if (!manifest.generated_files || Object.keys(manifest.generated_files).length < generated.length) {
    throw new Error('构建清单缺 generated_files 或记录不足')
  }
  for (const rel of generated) {
    if (rel !== manifestFile && !Object.hasOwn(manifest.generated_files, rel)) throw new Error('清单漏件：' + rel)
  }
  for (const [rel, sha] of Object.entries(manifest.generated_files)) {
    const dst = managedPath(base, rel)
    if (!existsSync(dst)) throw new Error('缺生成产物：' + rel)
    if (createHash('sha256').update(readFileSync(dst)).digest('hex') !== sha) {
      throw new Error('生成产物与构建清单不符：' + rel)
    }
  }
  return manifest
}

function replaceFile(path, data) {
  if (data === null) {
    rmSync(path, { force: true })
    return
  }
  mkdirSync(dirname(path), { recursive: true })
  const temp = path + '.' + randomUUID() + '.tmp'
  try {
    writeFileSync(temp, data, { flag: 'wx' })
    renameSync(temp, path)
  } finally {
    rmSync(temp, { force: true })
  }
}

// 仅对新旧清单的并集做差分。先读完整旧清单，有本地改动时在第一次写入前退出。
function syncArtifacts(pkg, base, preview, verify = verifyInstalledArtifacts) {
  const next = verifyInstalledArtifacts(pkg).generated_files
  const priorFile = managedPath(base, manifestFile)
  const prior = existsSync(priorFile) ? JSON.parse(readFileSync(priorFile)).generated_files : {}
  if (!prior || typeof prior !== 'object') throw new Error('旧清单不可读')
  const changes = []
  const paths = new Set([...Object.keys(prior), ...Object.keys(next), manifestFile])
  for (const rel of paths) {
    const path = managedPath(base, rel)
    const before = existsSync(path) ? readFileSync(path) : null
    const after = rel === manifestFile || Object.hasOwn(next, rel) ? readFileSync(join(pkg, rel)) : null
    if (before === after || (before && after && before.equals(after))) continue
    if (rel !== manifestFile && before && createHash('sha256').update(before).digest('hex') !== prior[rel]) {
      throw new Error('本地文件与旧清单不符，已保留：' + rel)
    }
    changes.push({ path, before, after })
    if (preview) console.log((after ? '更新 ' : '移除旧生成件 ') + rel)
  }
  if (!preview) {
    const applied = []
    try {
      for (const change of changes) {
        replaceFile(change.path, change.after)
        applied.push(change)
      }
      verify(base)
    } catch (err) {
      for (const change of applied.reverse()) replaceFile(change.path, change.before)
      throw err
    }
  }
  const removed = changes.filter(c => c.after === null).length
  return { checked: Object.keys(next).length + 1, updated: changes.length - removed, removed }
}

function testUpgrade(pkg, root) {
  const base = join(root, 'upgrade')
  const privateFiles = ['engine/config/local.json', 'engine/out/old.md', 'engine/logs/old.log', 'engine/bin/custom.py']
  for (const file of privateFiles) replaceFile(join(base, file), 'private')
  const oldFile = 'engine/skills/bazi/scripts/old.py'
  replaceFile(join(base, oldFile), 'old')
  const prior = JSON.stringify({ generated_files: { [oldFile]: createHash('sha256').update('old').digest('hex') } })
  replaceFile(join(base, manifestFile), prior)
  assert.throws(() => syncArtifacts(pkg, base, false, () => { throw new Error('模拟校验失败') }), /模拟校验失败/u)
  assert.equal(readFileSync(join(base, manifestFile), 'utf8'), prior)
  assert.equal(readFileSync(join(base, oldFile), 'utf8'), 'old')
  assert(!existsSync(join(base, 'engine/bin/yi.py')))
  assert.equal(syncArtifacts(pkg, base, false).removed, 1)
  assert(!existsSync(join(base, oldFile)))
  for (const file of privateFiles) assert.equal(readFileSync(join(base, file), 'utf8'), 'private')
  assert.equal(syncArtifacts(pkg, base, true).updated, 0)
  assert.throws(() => managedPath(base, 'engine/skills/bazi/../../config/local.json'), /越界/u)
  console.log('√ 插件升级、失败回滚、运行文件保留、重复同步和路径负例')
}

function main() {
  if (process.argv[2] === '--print-skill') {
    process.stdout.write(skillText(PKG))
    return
  }
  if (process.argv.includes('--stage-selftest')) {
    const root = mkdtempSync(join(resolve(tmpdir()), 'yi-dsh-stage-'))
    try {
      const { pkg } = stagePackage(root)
      testUpgrade(pkg, root)
    } finally {
      if (dirname(root) === resolve(tmpdir()) && basename(root).startsWith('yi-dsh-stage-')) {
        rmSync(root, { recursive: true, force: true, maxRetries: 3 })
      }
    }
    return
  }
  if (process.argv.includes('--check')) {
    const required = generated.concat(subjects.map(s => 'engine/skills/' + s + '/SKILL.md'))
    const missing = required.filter(rel => !existsSync(join(PKG, rel)))
    if (missing.length) throw new Error('插件包缺件 ' + missing.join(', '))
    verifyInstalledArtifacts()
    console.log('√ 插件包产物齐备')
    return
  }
  const preview = process.argv.includes('--dry-run')
  const pack = process.argv.indexOf('--pack')
  if (pack >= 0 && (process.argv.length !== 4 || pack !== 2 || !process.argv[3])) {
    throw new Error('用法：node scripts/build.mjs --pack <新目录>')
  }
  const root = mkdtempSync(join(resolve(tmpdir()), 'yi-dsh-build-'))
  try {
    if (pack >= 0) {
      const target = resolve(process.argv[3])
      const { archive, dist, pkg } = stagePackage(root, true)
      testUpgrade(pkg, root)
      mkdirSync(target)
      cpSync(archive, join(target, basename(archive)))
      for (const rel of ['bazi-skill.zip', 'liuyao-skill.zip', 'manifest.json']) {
        cpSync(join(dist, rel), join(target, rel))
      }
      return
    }
    const { pkg } = stagePackage(root)
    const lock = join(PKG, '.yi-build.tmp')
    const handle = preview ? null : openSync(lock, 'wx')
    try {
      const { checked, updated, removed } = syncArtifacts(pkg, PKG, preview)
      console.log('√ 核对 ' + checked + ' 件，' + (preview ? '拟' : '已') + '更新 ' + updated + ' 件、移除旧生成件 ' + removed + ' 件')
    } finally {
      if (handle !== null) {
        closeSync(handle)
        rmSync(lock)
      }
    }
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
