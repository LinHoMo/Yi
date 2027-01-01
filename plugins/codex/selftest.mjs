/** 在解包后的市场目录中验证真实 stdio 服务，个人报告与配置不参与。 */
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, join, resolve } from 'node:path'
import { createInterface } from 'node:readline'

if (process.argv.length !== 3 || process.argv[2] === '--help') {
  console.log('用法：node plugins/codex/selftest.mjs <解压后的市场根目录>')
  process.exit(process.argv[2] === '--help' ? 0 : 2)
}
const root = resolve(process.argv[2])
const read = path => JSON.parse(readFileSync(path, 'utf8'))
const market = read(join(root, '.agents/plugins/marketplace.json'))
assert.equal(market.name, 'yi-local')
const { source } = market.plugins.find(p => p.name === 'yi')
assert.deepEqual(source, { source: 'local', path: './plugins/yi' })
const cwd = join(root, source.path)
const manifest = read(join(cwd, 'plugin.json'))
assert.equal(manifest.name, 'yi')
assert.equal(manifest.version, read(join(cwd, 'dsh/package.json')).version)
const server = read(join(cwd, 'mcp.json')).mcpServers.yi
assert.deepEqual(server, { type: 'stdio', command: 'node', args: ['./magpie/server.mjs'] })
const skill = readFileSync(join(cwd, 'skills/yi-divination/SKILL.md'), 'utf8')
assert.match(skill, /^name: yi-divination$/mu)
assert.match(skill, /yi_report.*run_id/u)

// 与 DSH 自检同因：Windows tmpdir() 可能是 8.3 短名（CI runner 的 `RUNNER~1`），
// 而引擎侧 `bin/yi.py` 对工作区做了 `Path.resolve()`（展开长名）。先规范化临时根，
// 否则 `answer.includes(report)` 与 `'报告：' + report` 两处逐字比对会误红。
const TMP = (() => {
  try { return realpathSync.native(resolve(tmpdir())) } catch { return resolve(tmpdir()) }
})()
const workspace = mkdtempSync(join(TMP, 'yi-codex-test-'))
const child = spawn(server.command, server.args, {
  cwd, windowsHide: true, timeout: 120000, stdio: ['pipe', 'pipe', 'inherit'],
  env: { ...process.env, YI_DSH_WORKSPACE: workspace, YI_MCP_WORKSPACE: workspace },
})
const closed = once(child, 'close')
const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]()
let seq = 0
async function rpc(method, params = {}) {
  const id = ++seq
  child.stdin.write(JSON.stringify({ jsonrpc: '2.0', id, method, params }) + '\n')
  const { value } = await lines.next()
  assert(value, `MCP 未响应 ${method}`)
  const msg = JSON.parse(value)
  assert.equal(msg.id, id)
  assert(!msg.error && !msg.result?.isError, value)
  return msg.result
}
const call = async (name, args) => (await rpc('tools/call', { name, arguments: args })).content[0].text
try {
  assert.deepEqual((await rpc('initialize', { protocolVersion: '2025-06-18', capabilities: {},
    clientInfo: { name: 'yi-selftest', version: '1' } })).serverInfo, { name: 'yi', version: manifest.version })
  child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
  assert.deepEqual((await rpc('tools/list')).tools.map(t => t.name).sort(),
    ['yi_bazi', 'yi_kb', 'yi_liuyao', 'yi_report'])
  assert.match(await call('yi_kb', { discipline: 'liuyao', rule_id: 'liuyao.wealth_use' }), /第\d+行/u)
  for (const [discipline, input] of [
    ['bazi', { datetime: '1990-05-20 12:00', gender: '男', question: '2026年换工作如何' }],
    ['liuyao', { datetime: '2026-06-10 12:00', yao: '9,6,9,7,9,7', question: '月底前客户能回款吗' }],
  ]) {
    const answer = await call('yi_' + discipline, input)
    const run_id = /^run_id：(\d{4}-\d{2}-\d{2}\/[a-f0-9]{32})$/mu.exec(answer)?.[1]
    assert(run_id, answer)
    const report = join(workspace, 'out', run_id, discipline + '_report.md')
    const stamp = statSync(report).mtimeMs
    assert(answer.includes(report) && statSync(report).size > 0)
    const records = () => readdirSync(join(workspace, 'out'), { recursive: true }).sort()
    const before = records()
    assert.equal(await call('yi_report', { discipline, run_id }), '报告：' + report)
    assert.match(await call('yi_report', { discipline, run_id: '2000-01-01/' + '0'.repeat(32) }), /完整分析/u)
    assert.equal(statSync(report).mtimeMs, stamp)
    assert.deepEqual(records(), before)
  }
  console.log('√ Codex 归档与技能、四个 MCP 工具、双科原号重放和缺号拒绝通过')
} finally {
  child.stdin.end()
  await closed
  if (dirname(workspace) === TMP && basename(workspace).startsWith('yi-codex-test-')) {
    rmSync(workspace, { recursive: true, force: true })
  }
}
