/**
 * Yi 的 Codex / Magpie 标准输入输出入口。复用 DSH 工具，沿用原有 MCP 记录目录。
 * node server.mjs 每行接收一条 JSON-RPC 消息。
 */
import { homedir } from 'node:os'
import { existsSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { createInterface } from 'node:readline'
import { createYiTools, runEngine, sectionText } from '../dsh/src/index.js'

const { version } = JSON.parse(readFileSync(new URL('../dsh/package.json', import.meta.url), 'utf8'))

function resolvePython() {
  for (const key of ['YI_PYTHON', 'DSH_PYTHON']) {
    const explicit = process.env[key]
    if (explicit && existsSync(explicit)) return explicit
  }
  for (const guess of ['C:\\Python314\\python.exe', 'C:\\Python313\\python.exe', 'C:\\Python312\\python.exe']) {
    if (existsSync(guess)) return guess
  }
  return process.platform === 'win32' ? 'python' : 'python3'
}

function engineWorkspace() {
  return resolve(process.env.YI_DSH_WORKSPACE || process.env.YI_MCP_WORKSPACE || join(homedir(), '.yi', 'magpie'))
}

const tools = createYiTools({
  run: (argv) => runEngine(argv, {
    python: { cmd: resolvePython(), args: [] },
    workspace: engineWorkspace(),
  }),
})

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n')
}

async function handleMessage(msg) {
  const { id, method, params } = msg
  const isNotification = id === undefined || id === null
  if (isNotification) return // notifications/initialized 等无需响应

  if (method === 'initialize') {
    const requested = params?.protocolVersion
    send({
      jsonrpc: '2.0',
      id,
      result: {
        protocolVersion: requested || '2025-06-18',
        capabilities: { tools: {} },
        serverInfo: { name: 'yi', version },
        instructions: sectionText(),
      },
    })
    return
  }
  if (method === 'ping') { send({ jsonrpc: '2.0', id, result: {} }); return }
  if (method === 'tools/list') {
    send({
      jsonrpc: '2.0',
      id,
      result: { tools: tools.map(({ name, description, parameters: inputSchema }) => ({ name, description, inputSchema })) },
    })
    return
  }
  if (method === 'tools/call') {
    const tool = tools.find((t) => t.name === params?.name)
    if (!tool) {
      send({ jsonrpc: '2.0', id, error: { code: -32602, message: `未知工具：${params?.name}` } })
      return
    }
    try {
      const text = await tool.execute(params.arguments ?? {})
      send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: String(text) }] } })
    } catch (err) {
      send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: `工具执行异常：${err?.message || err}` }], isError: true } })
    }
    return
  }
  if (method === 'resources/list') { send({ jsonrpc: '2.0', id, result: { resources: [] } }); return }
  if (method === 'prompts/list') { send({ jsonrpc: '2.0', id, result: { prompts: [] } }); return }
  send({ jsonrpc: '2.0', id, error: { code: -32601, message: `Method not found: ${method}` } })
}

// 导入时不接管调用方的标准输入。输入结束后让仍在执行的工具正常返回。
if (import.meta.main ?? (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href)) {
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity })
  rl.on('line', (line) => {
    const text = line.trim()
    if (!text) return
    let msg
    try { msg = JSON.parse(text) } catch { send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }); return }
    const handle = (m) => handleMessage(m).catch((err) => {
      if (m?.id !== undefined && m?.id !== null) send({ jsonrpc: '2.0', id: m.id, error: { code: -32603, message: String(err?.message || err) } })
    })
    if (Array.isArray(msg)) Promise.all(msg.map(handle)); else handle(msg)
  })
}
