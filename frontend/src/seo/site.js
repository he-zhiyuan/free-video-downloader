/** VidGrab 站点 SEO 配置（单一数据源，供 Vite 构建与脚本复用） */

import {
  CONTENT_UPDATED,
  CONTENT_UPDATED_LABEL,
  CONCLUSION_LEAD,
  FAQ_ITEMS,
  HOWTO_STEPS,
  PLAN_COMPARISON,
} from './geo.js'

export const SITE_NAME = 'VidGrab'
export const PRODUCT_NAME = '万能视频下载总结器'

export const SEO = {
  title: '万能视频下载总结器 - VidGrab | 免费在线解析下载与AI视频总结',
  description:
    '万能视频下载总结器 VidGrab 支持 YouTube、B站、抖音等 1800+ 平台，一键在线解析下载高清视频，并提供 AI 视频总结、字幕转录与思维导图。无需安装插件，手机电脑免费使用，立即粘贴链接体验。',
  keywords:
    '视频下载,在线视频下载,B站视频下载,YouTube视频下载,抖音视频下载,AI视频总结,视频字幕下载,万能视频下载器,VidGrab',
  robots: 'index, follow',
  ogType: 'website',
  ogLocale: 'zh_CN',
  ogSiteName: 'VidGrab',
}

const FEATURES = [
  {
    title: '1800+ 平台',
    desc: '基于 yt-dlp，覆盖 YouTube、B站、抖音、TikTok 等主流站点',
  },
  {
    title: '多清晰度',
    desc: '解析后自由选择分辨率与格式，满足收藏与剪辑需求',
  },
  {
    title: '手机可用',
    desc: '响应式设计，浏览器打开即用，无需安装 App',
  },
  {
    title: 'AI 视频总结',
    desc: '一键生成核心摘要、章节大纲、思维导图与字幕转录导出',
  },
]

const PLATFORMS = [
  'YouTube',
  'Bilibili',
  '抖音',
  'TikTok',
  'Twitter/X',
  'Instagram',
  'Facebook',
  'Vimeo',
]

/** 解析站点 URL，去除末尾斜杠 */
export function normalizeSiteUrl(raw) {
  const url = (raw || 'http://localhost:5173').trim().replace(/\/+$/, '')
  return url
}

export function getOgImageUrl(siteUrl) {
  return `${normalizeSiteUrl(siteUrl)}/og-image.png`
}

function buildFaqPageSchema() {
  return {
    '@type': 'FAQPage',
    mainEntity: FAQ_ITEMS.map((item) => ({
      '@type': 'Question',
      name: item.question,
      acceptedAnswer: {
        '@type': 'Answer',
        text: item.answer,
      },
    })),
  }
}

function buildHowToSchema(base) {
  return {
    '@type': 'HowTo',
    name: '如何使用 VidGrab 下载在线视频',
    description: '通过粘贴链接、解析视频、选择清晰度三步完成视频下载。',
    step: HOWTO_STEPS.map((step, index) => ({
      '@type': 'HowToStep',
      position: index + 1,
      name: step.name,
      text: step.text,
      url: `${base}/#howto`,
    })),
  }
}

export function buildJsonLd(siteUrl) {
  const base = normalizeSiteUrl(siteUrl)
  return {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'WebApplication',
        name: PRODUCT_NAME,
        alternateName: SITE_NAME,
        url: `${base}/`,
        description: SEO.description,
        applicationCategory: 'MultimediaApplication',
        operatingSystem: 'Web Browser',
        datePublished: CONTENT_UPDATED,
        dateModified: CONTENT_UPDATED,
        offers: {
          '@type': 'Offer',
          price: '0',
          priceCurrency: 'CNY',
        },
        featureList: [
          '在线视频解析下载',
          'YouTube B站 抖音多平台支持',
          'AI 视频总结与思维导图',
          '字幕转录导出',
          '手机电脑响应式访问',
        ],
      },
      {
        '@type': 'Organization',
        name: SITE_NAME,
        url: `${base}/`,
        logo: `${base}/favicon.svg`,
      },
      buildFaqPageSchema(),
      buildHowToSchema(base),
    ],
  }
}

function buildComparisonTableHtml() {
  const rows = PLAN_COMPARISON.map(
    (row) =>
      `<tr><th scope="row">${row.feature}</th><td>${row.free}</td><td>${row.pro}</td></tr>`,
  ).join('\n            ')
  return `<table>
          <caption>VidGrab 免费版与 Pro 版功能对比</caption>
          <thead>
            <tr><th scope="col">功能</th><th scope="col">免费版</th><th scope="col">Pro</th></tr>
          </thead>
          <tbody>
            ${rows}
          </tbody>
        </table>`
}

/** 构建注入 head 的 meta / link / script 标签 HTML */
export function buildHeadInjection(siteUrl) {
  const base = normalizeSiteUrl(siteUrl)
  const ogImage = getOgImageUrl(base)
  const jsonLd = JSON.stringify(buildJsonLd(base))

  return `<!-- SEO: injected by vite build -->
<meta name="description" content="${SEO.description}">
<meta name="keywords" content="${SEO.keywords}">
<meta name="robots" content="${SEO.robots}">
<meta http-equiv="X-UA-Compatible" content="IE=edge">
<meta name="format-detection" content="telephone=no">
<link rel="canonical" href="${base}/">
<meta property="og:title" content="${SEO.title}">
<meta property="og:description" content="${SEO.description}">
<meta property="og:image" content="${ogImage}">
<meta property="og:type" content="${SEO.ogType}">
<meta property="og:url" content="${base}/">
<meta property="og:locale" content="${SEO.ogLocale}">
<meta property="og:site_name" content="${SEO.ogSiteName}">
<script type="application/ld+json">${jsonLd}</script>`
}

/** 静态兜底 HTML：供爬虫读取，置于 #seo-static（hidden），不影响 #app 挂载 */
export function buildStaticFallbackHtml() {
  const featureItems = FEATURES.map(
    (f) =>
      `<article><h3>${f.title}</h3><p>${f.desc}</p></article>`,
  ).join('\n        ')

  const stepItems = HOWTO_STEPS.map(
    (s) => `<li><h3>${s.name}</h3><p>${s.text}</p></li>`,
  ).join('\n          ')

  const platformItems = PLATFORMS.map((p) => `<li>${p}</li>`).join('\n          ')

  const faqItems = FAQ_ITEMS.map(
    (item) =>
      `<div><h3>${item.question}</h3><p>${item.answer}</p></div>`,
  ).join('\n          ')

  const comparisonTable = buildComparisonTableHtml()

  return `<main>
      <header>
        <p>支持 1800+ 平台 · 永久免费基础功能</p>
        <h1>万能视频下载，一键保存</h1>
        <p><strong>${CONCLUSION_LEAD}</strong></p>
        <p>粘贴链接即可解析高清视频。手机、电脑都能用，多清晰度任选——省时省力，学习素材随手存。</p>
      </header>

      <section id="features">
        <h2>为什么选择 VidGrab</h2>
        <p>专业、快速、随时随地——让视频保存变得简单</p>
        ${featureItems}
      </section>

      <section id="howto">
        <h2>三步完成下载</h2>
        <ol>
          ${stepItems}
        </ol>
      </section>

      <section id="platforms">
        <h2>支持的主流视频平台</h2>
        <p>支持主流平台（及 yt-dlp 兼容的 1800+ 站点）</p>
        <ul>
          ${platformItems}
        </ul>
      </section>

      <section id="faq">
        <h2>常见问题</h2>
        ${faqItems}
      </section>

      <section id="pricing">
        <h2>选择适合你的方案</h2>
        <p>现在免费使用核心下载功能；升级 Pro 解锁 AI 与批量能力（开发中）</p>
        ${comparisonTable}
      </section>

      <footer>
        <p>${SITE_NAME} · ${PRODUCT_NAME}</p>
        <p>内容更新于 ${CONTENT_UPDATED_LABEL}</p>
        <p>免责声明：本站仅供技术学习与研究。请仅下载您拥有版权或已获合法授权的内容，并遵守所在地法律法规及各平台服务条款。用户对使用行为自行承担法律责任，本站开发者不承担任何相关责任。</p>
      </footer>
    </main>`
}
