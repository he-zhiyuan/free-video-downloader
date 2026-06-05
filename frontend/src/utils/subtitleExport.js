/** 字幕片段导出为 SRT / VTT / TXT */

function secondsToSrtTime(seconds) {
  const totalMs = Math.max(0, Math.round(Number(seconds) * 1000))
  const h = Math.floor(totalMs / 3_600_000)
  const m = Math.floor((totalMs % 3_600_000) / 60_000)
  const s = Math.floor((totalMs % 60_000) / 1000)
  const ms = totalMs % 1000
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')},${String(ms).padStart(3, '0')}`
}

function secondsToVttTime(seconds) {
  const totalMs = Math.max(0, Math.round(Number(seconds) * 1000))
  const h = Math.floor(totalMs / 3_600_000)
  const m = Math.floor((totalMs % 3_600_000) / 60_000)
  const s = Math.floor((totalMs % 60_000) / 1000)
  const ms = totalMs % 1000
  const body = `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(ms).padStart(3, '0')}`
  return h ? `${String(h).padStart(2, '0')}:${body}` : body
}

export function formatTimestamp(seconds) {
  const s = Math.max(0, Math.floor(Number(seconds) || 0))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = s % 60
  if (h) return `${h}:${String(m).padStart(2, '0')}:${String(sec).padStart(2, '0')}`
  return `${m}:${String(sec).padStart(2, '0')}`
}

export function segmentsToSrt(segments) {
  const blocks = []
  let idx = 0
  for (const seg of segments) {
    const text = (seg.text || '').trim()
    if (!text) continue
    idx += 1
    const start = Number(seg.start) || 0
    let end = Number(seg.end) || start + 2
    if (end <= start) end = start + 2
    blocks.push(`${idx}\n${secondsToSrtTime(start)} --> ${secondsToSrtTime(end)}\n${text}`)
  }
  return blocks.length ? `${blocks.join('\n\n')}\n` : ''
}

export function segmentsToVtt(segments) {
  const lines = ['WEBVTT', '']
  for (const seg of segments) {
    const text = (seg.text || '').trim()
    if (!text) continue
    const start = Number(seg.start) || 0
    let end = Number(seg.end) || start + 2
    if (end <= start) end = start + 2
    lines.push(`${secondsToVttTime(start)} --> ${secondsToVttTime(end)}`, text, '')
  }
  return `${lines.join('\n')}${lines.length > 2 ? '\n' : ''}`
}

export function segmentsToPlainText(segments) {
  return segments.map((s) => (s.text || '').trim()).filter(Boolean).join('\n')
}

export function segmentsToTimestampedText(segments) {
  return segments
    .map((s) => {
      const text = (s.text || '').trim()
      if (!text) return ''
      return `[${formatTimestamp(s.start)}] ${text}`
    })
    .filter(Boolean)
    .join('\n')
}

export const SUBTITLE_FORMATS = [
  { id: 'srt', label: 'SRT 字幕', desc: '通用字幕格式，播放器兼容' },
  { id: 'vtt', label: 'VTT 字幕', desc: 'Web 标准字幕格式' },
  { id: 'txt', label: '纯文本', desc: '无时间戳，便于阅读' },
  { id: 'txt_ts', label: '带时间戳文本', desc: '每行 [MM:SS] 前缀' },
]

const EXPORTERS = {
  srt: { ext: '.srt', mime: 'application/x-subrip', fn: segmentsToSrt },
  vtt: { ext: '.vtt', mime: 'text/vtt', fn: segmentsToVtt },
  txt: { ext: '.txt', mime: 'text/plain;charset=utf-8', fn: segmentsToPlainText },
  txt_ts: { ext: '.txt', mime: 'text/plain;charset=utf-8', fn: segmentsToTimestampedText },
}

export function safeSubtitleFilename(title) {
  return (title || '字幕').replace(/[\\/:*?"<>|]/g, '_').slice(0, 80)
}

export function downloadSegmentsAs(segments, format, title) {
  const spec = EXPORTERS[format]
  if (!spec) throw new Error(`不支持的字幕格式: ${format}`)
  const content = spec.fn(segments)
  if (!content) throw new Error('字幕内容为空')
  const blob = new Blob([content], { type: spec.mime })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.download = `${safeSubtitleFilename(title)}${spec.ext}`
  link.href = url
  link.click()
  URL.revokeObjectURL(url)
}
