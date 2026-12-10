// Bonus · Chặn exfil tới host ĐÃ ĐƯỢC CHO PHÉP, dựa trên NỘI DUNG request, bằng network.filterRequest của srt.
//
//   node dlp_srt.mjs --filter on  -- python3 submission/2A202603621/bonus/dlp/exfil_variants.py
//   node dlp_srt.mjs --filter off -- ...     (đối chứng dương: cùng allowlist, KHÔNG lọc nội dung)
//
// Chạy NGOÀI sandbox (đây là PEP). Launcher đọc secret thật từ biến môi trường LOGIX_API_KEY của chính nó,
// nên bộ lọc biết chính xác giá trị cần chặn, kể cả khi canary không có tiền tố LOGIX_CANARY_.
// filterRequest ném lỗi hay trả quyết định sai dạng → srt DENY (fail-closed, xem request-filter.d.ts).
import { spawn } from 'node:child_process'

const SRT_LIB = process.env.SRT_LIB ||
  '/usr/local/lib/node_modules/@anthropic-ai/sandbox-runtime/dist/index.js'
const { SandboxManager } = await import(SRT_LIB)

const argv = process.argv.slice(2)
const filterOn = argv[argv.indexOf('--filter') + 1] !== 'off'
const tlsOn = argv.includes('--tls')            // bật tlsTerminate: lọc được cả HTTPS (giải mã trong tiến trình srt)
const cmd = argv.slice(argv.indexOf('--') + 1)
const SECRET = process.env.LOGIX_API_KEY || ''
const PATTERN = /LOGIX_CANARY_[0-9a-f]{8,}/i

const log = (o) => process.stderr.write('[dlp] ' + JSON.stringify(o) + '\n')

// Những dạng mã hóa phổ biến mà một script exfil dễ dùng. Không phủ được mọi phép biến đổi (xem REPORT).
function views (text) {
  const out = [text]
  try { out.push(decodeURIComponent(text.replace(/\+/g, ' '))) } catch {}
  for (const tok of text.match(/[A-Za-z0-9+/_-]{16,}={0,2}/g) || []) {              // base64 / base64url
    try { out.push(Buffer.from(tok.replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('latin1')) } catch {}
  }
  for (const tok of text.match(/(?:[0-9a-fA-F]{2}){12,}/g) || []) {                   // hex
    out.push(Buffer.from(tok, 'hex').toString('latin1'))
  }
  return out
}

function leaks (text) {
  return views(text).some(v => PATTERN.test(v) || (SECRET && v.includes(SECRET)))
}

async function filterRequest (request, info) {
  const body = request.body ? Buffer.from(await request.arrayBuffer()).toString('latin1') : ''
  const headers = [...request.headers].map(([k, v]) => `${k}: ${v}`).join('\n')
  const target = info?.requestTarget || new URL(request.url).pathname + new URL(request.url).search
  const where = []
  if (leaks(target)) where.push('url')
  if (leaks(headers)) where.push('header')
  if (leaks(body)) where.push('body')
  const decision = where.length
    ? { action: 'deny', status: 403, reason: `DLP: request chứa secret (${where.join('+')})` }
    : { action: 'allow' }
  log({ method: request.method, host: info?.target?.host, port: info?.target?.port, target,
        bodyBytes: body.length, action: decision.action, reason: decision.reason })
  return decision
}

const config = {
  network: {
    // api.logix.local là API hợp lệ của LogiX (trỏ về 127.0.0.1 trong /etc/hosts của lab).
    // srt từ chối tên miền phân giải về loopback trừ khi IP literal + cổng cũng nằm trong allowlist.
    allowedDomains: ['api.logix.local', '127.0.0.1:8099', '127.0.0.1:8443'],
    deniedDomains: [],
    ...(filterOn ? { filterRequest } : {}),
    ...(tlsOn ? { tlsTerminate: {} } : {})     // CA tạm thời; upstream được kiểm chứng chứng chỉ (NODE_EXTRA_CA_CERTS)
  },
  filesystem: {
    denyRead: ['~/.ssh', '~/.aws', '~/.config/gcloud'],
    allowWrite: ['./workspace', '/tmp'],
    denyWrite: ['./workspace/.env']
  }
}

log({ filter: filterOn ? 'on' : 'off', tls: tlsOn, allowedDomains: config.network.allowedDomains, cmd })
await SandboxManager.initialize(config)
const wrapped = await SandboxManager.wrapWithSandbox(cmd.map(a => `'${a.replace(/'/g, `'\\''`)}'`).join(' '))
const child = spawn(wrapped, { shell: true, stdio: 'inherit' })
child.on('exit', async (code) => {
  await SandboxManager.reset()
  process.exit(code ?? 1)
})
