/**
 * 根据 VITE_SITE_URL 生成 robots.txt 与 sitemap.xml
 * 用法：
 *   node scripts/generate-seo-files.mjs          → 写入 public/
 *   node scripts/generate-seo-files.mjs --dist   → 写入 dist/（build 后）
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = dirname(fileURLToPath(import.meta.url))
const root = join(__dirname, '..')
const isDist = process.argv.includes('--dist')
const outDir = isDist ? join(root, 'dist') : join(root, 'public')

const CONTENT_UPDATED = '2026-06-05'

const AI_CRAWLER_AGENTS = [
  'GPTBot',
  'ChatGPT-User',
  'Google-Extended',
  'PerplexityBot',
  'ClaudeBot',
  'anthropic-ai',
  'Bytespider',
]

function loadSiteUrl() {
  const envPath = join(root, '.env')
  if (existsSync(envPath)) {
    const match = readFileSync(envPath, 'utf8').match(/^VITE_SITE_URL=(.+)$/m)
    if (match) return match[1].trim().replace(/^["']|["']$/g, '')
  }
  const fromProcess = process.env.VITE_SITE_URL
  if (fromProcess) return fromProcess.trim()
  if (isDist) {
    console.warn(
      '[seo] 警告：未设置 VITE_SITE_URL，sitemap/robots 将使用占位域名 https://your-domain.com',
    )
    return 'https://your-domain.com'
  }
  return 'http://localhost:5173'
}

function normalizeSiteUrl(raw) {
  return raw.trim().replace(/\/+$/, '')
}

const siteUrl = normalizeSiteUrl(loadSiteUrl())

const aiBotRules = AI_CRAWLER_AGENTS.map(
  (agent) => `User-agent: ${agent}\nAllow: /`,
).join('\n\n')

const robots = `${aiBotRules}

User-agent: *
Allow: /

Disallow: /api/

Sitemap: ${siteUrl}/sitemap.xml
`

const sitemap = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>${siteUrl}/</loc>
    <lastmod>${CONTENT_UPDATED}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
`

mkdirSync(outDir, { recursive: true })
writeFileSync(join(outDir, 'robots.txt'), robots, 'utf8')
writeFileSync(join(outDir, 'sitemap.xml'), sitemap, 'utf8')
console.log(`[seo] 已生成 ${outDir}/robots.txt 与 sitemap.xml（站点：${siteUrl}）`)
