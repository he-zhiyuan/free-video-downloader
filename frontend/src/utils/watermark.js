/** 导出图片水印（会员可通过 watermarkFree 跳过） */
export const WATERMARK_BRAND = 'VidGrab'
export const WATERMARK_TAGLINE = '万能视频下载器'

/**
 * 在 Canvas 上绘制平铺 + 角标水印
 * @param {HTMLCanvasElement} canvas
 */
export function applyCanvasWatermark(canvas) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return canvas

  const { width, height } = canvas
  const tileFontSize = Math.max(28, Math.round(width * 0.028))
  const badgeTitleSize = Math.max(15, Math.round(width * 0.016))
  const badgeSubSize = Math.max(11, Math.round(width * 0.011))

  // 斜向平铺
  ctx.save()
  ctx.globalAlpha = 0.07
  ctx.fillStyle = '#1777ff'
  ctx.font = `600 ${tileFontSize}px system-ui, -apple-system, sans-serif`
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  const stepX = tileFontSize * 7
  const stepY = tileFontSize * 4
  ctx.translate(width / 2, height / 2)
  ctx.rotate(-Math.PI / 5)
  for (let y = -height * 1.2; y <= height * 1.2; y += stepY) {
    for (let x = -width * 1.2; x <= width * 1.2; x += stepX) {
      ctx.fillText(WATERMARK_BRAND, x, y)
    }
  }
  ctx.restore()

  // 右下角角标
  ctx.save()
  const padX = 14
  const padY = 10
  ctx.font = `600 ${badgeTitleSize}px system-ui, -apple-system, sans-serif`
  const titleW = ctx.measureText(WATERMARK_BRAND).width
  ctx.font = `400 ${badgeSubSize}px system-ui, -apple-system, sans-serif`
  const subW = ctx.measureText(WATERMARK_TAGLINE).width
  const boxW = Math.max(titleW, subW) + padX * 2
  const boxH = badgeTitleSize + badgeSubSize + padY * 2 + 4
  const margin = Math.round(Math.min(width, height) * 0.02)
  // 左下角：思维导图向右展开，左下区域通常更空，不易遮挡节点
  const boxX = margin
  const boxY = height - boxH - margin
  const radius = 8

  ctx.fillStyle = 'rgba(255, 255, 255, 0.92)'
  ctx.strokeStyle = 'rgba(23, 119, 255, 0.35)'
  ctx.lineWidth = Math.max(1, width * 0.001)
  ctx.beginPath()
  ctx.moveTo(boxX + radius, boxY)
  ctx.lineTo(boxX + boxW - radius, boxY)
  ctx.quadraticCurveTo(boxX + boxW, boxY, boxX + boxW, boxY + radius)
  ctx.lineTo(boxX + boxW, boxY + boxH - radius)
  ctx.quadraticCurveTo(boxX + boxW, boxY + boxH, boxX + boxW - radius, boxY + boxH)
  ctx.lineTo(boxX + radius, boxY + boxH)
  ctx.quadraticCurveTo(boxX, boxY + boxH, boxX, boxY + boxH - radius)
  ctx.lineTo(boxX, boxY + radius)
  ctx.quadraticCurveTo(boxX, boxY, boxX + radius, boxY)
  ctx.closePath()
  ctx.fill()
  ctx.stroke()

  ctx.textAlign = 'left'
  ctx.textBaseline = 'top'
  ctx.fillStyle = '#1777ff'
  ctx.font = `600 ${badgeTitleSize}px system-ui, -apple-system, sans-serif`
  ctx.fillText(WATERMARK_BRAND, boxX + padX, boxY + padY)
  ctx.fillStyle = '#666666'
  ctx.font = `400 ${badgeSubSize}px system-ui, -apple-system, sans-serif`
  ctx.fillText(WATERMARK_TAGLINE, boxX + padX, boxY + padY + badgeTitleSize + 4)
  ctx.restore()

  return canvas
}

/**
 * 向 SVG 字符串注入水印层
 * @param {string} svgText
 */
export function applySvgWatermark(svgText) {
  if (!svgText.includes('<svg')) return svgText

  const match = svgText.match(/<svg[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"/i)
    || svgText.match(/<svg[^>]*height="([\d.]+)"[^>]*width="([\d.]+)"/i)
  const width = match ? Number(match[1]) : 800
  const height = match ? Number(match[2] || match[1]) : 600

  const tileSize = Math.max(28, width * 0.028)
  const badgeTitleSize = Math.max(15, width * 0.016)
  const badgeSubSize = Math.max(11, width * 0.011)
  const boxW = Math.max(WATERMARK_BRAND.length, WATERMARK_TAGLINE.length) * badgeSubSize * 0.9 + 28
  const boxH = badgeTitleSize + badgeSubSize + 28
  const margin = Math.min(width, height) * 0.02
  const boxX = margin
  const boxY = height - boxH - margin

  const padX = 14
  const padY = 10
  const titleY = boxY + padY + badgeTitleSize * 0.85
  const subY = titleY + badgeSubSize + 6

  const watermarkLayer = `
<g id="vidgrab-watermark" pointer-events="none">
  <defs>
    <pattern id="vidgrab-tile" width="${tileSize * 7}" height="${tileSize * 4}" patternUnits="userSpaceOnUse" patternTransform="rotate(-25)">
      <text x="0" y="${tileSize * 2}" fill="#1777ff" fill-opacity="0.07" font-family="system-ui,sans-serif" font-size="${tileSize}" font-weight="600">${WATERMARK_BRAND}</text>
    </pattern>
  </defs>
  <rect width="100%" height="100%" fill="url(#vidgrab-tile)"/>
  <rect x="${boxX}" y="${boxY}" width="${boxW}" height="${boxH}" rx="8" fill="white" fill-opacity="0.92" stroke="#1777ff" stroke-opacity="0.35"/>
  <text x="${boxX + padX}" y="${titleY}" fill="#1777ff" font-family="system-ui,sans-serif" font-size="${badgeTitleSize}" font-weight="600">${WATERMARK_BRAND}</text>
  <text x="${boxX + padX}" y="${subY}" fill="#666666" font-family="system-ui,sans-serif" font-size="${badgeSubSize}">${WATERMARK_TAGLINE}</text>
</g>`

  return svgText.replace('</svg>', `${watermarkLayer}</svg>`)
}

function dataUrlToText(dataUrl) {
  const comma = dataUrl.indexOf(',')
  const payload = dataUrl.slice(comma + 1)
  if (dataUrl.includes('base64')) {
    return decodeURIComponent(escape(atob(payload)))
  }
  return decodeURIComponent(payload)
}

export async function svgDataUrlWithWatermark(dataUrl, watermarkFree) {
  if (watermarkFree) return dataUrl
  const text = dataUrlToText(dataUrl)
  const blob = new Blob([applySvgWatermark(text)], { type: 'image/svg+xml;charset=utf-8' })
  return URL.createObjectURL(blob)
}
