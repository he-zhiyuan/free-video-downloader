/**
 * AI 视频总结 SSE 客户端
 */
import { apiHeaders } from '../utils/auth.js'

function parseSseBlock(block) {
  let event = 'message'
  let data = ''
  for (const line of block.split('\n')) {
    if (line.startsWith('event:')) event = line.slice(6).trim()
    else if (line.startsWith('data:')) data += line.slice(5).trim()
  }
  if (!data) return null
  try {
    return { event, data: JSON.parse(data) }
  } catch {
    return { event, data: { raw: data } }
  }
}

async function consumeSse(response, onEvent) {
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() || ''
    for (const part of parts) {
      const parsed = parseSseBlock(part.trim())
      if (parsed) onEvent(parsed.event, parsed.data)
    }
  }
  if (buffer.trim()) {
    const parsed = parseSseBlock(buffer.trim())
    if (parsed) onEvent(parsed.event, parsed.data)
  }
}

export async function summarizeVideo(payload, onEvent) {
  const response = await fetch('/api/summarize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...apiHeaders() },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    let message = `请求失败 (${response.status})`
    let code = ''
    let quota = null
    try {
      const body = await response.json()
      const detail = body.detail
      if (typeof detail === 'object' && detail) {
        message = detail.message || detail.error || message
        code = detail.error || ''
        quota = detail.quota || null
      } else {
        message = detail || message
      }
    } catch {
      /* ignore */
    }
    const error = new Error(typeof message === 'string' ? message : 'AI 总结请求失败')
    error.code = code
    if (quota) error.quota = quota
    throw error
  }
  await consumeSse(response, onEvent)
}

export async function chatAboutVideo(sessionId, message, onEvent) {
  const response = await fetch('/api/summarize/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...apiHeaders() },
    body: JSON.stringify({ session_id: sessionId, message }),
  })
  if (!response.ok) {
    let messageText = `请求失败 (${response.status})`
    try {
      const err = await response.json()
      messageText = err.detail?.error || err.detail || messageText
    } catch {
      /* ignore */
    }
    throw new Error(typeof messageText === 'string' ? messageText : 'AI 对话请求失败')
  }
  await consumeSse(response, onEvent)
}

export function formatTimestamp(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  if (h) return `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
  return `${m}:${String(sec).padStart(2, '0')}`
}
