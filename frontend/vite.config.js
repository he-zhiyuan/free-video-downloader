import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import {
  SEO,
  buildHeadInjection,
  buildStaticFallbackHtml,
  normalizeSiteUrl,
} from './src/seo/site.js'

function seoHtmlPlugin() {
  return {
    name: 'seo-html-inject',
    transformIndexHtml: {
      order: 'pre',
      handler(html, ctx) {
        const mode = ctx.server ? 'development' : 'production'
        const env = loadEnv(mode, process.cwd(), '')
        const siteUrl = normalizeSiteUrl(env.VITE_SITE_URL || 'http://localhost:5173')
        if (!env.VITE_SITE_URL && mode === 'production') {
          console.warn(
            '[seo] 警告：生产构建未设置 VITE_SITE_URL，canonical/OG 将使用 localhost，请在 .env 中配置正式域名',
          )
        }

        const headInjection = buildHeadInjection(siteUrl)
        const fallback = buildStaticFallbackHtml()

        return html
          .replace(/<title>[\s\S]*?<\/title>/, `<title>${SEO.title}</title>`)
          .replace(/<meta name="description"[^>]*>\s*/g, '')
          .replace('</head>', `    ${headInjection}\n  </head>`)
          .replace(
            /<div id="app"><\/div>/,
            `<div id="seo-static" hidden aria-hidden="true">\n      ${fallback}\n    </div>\n    <div id="app"></div>`,
          )
      },
    },
  }
}

export default defineConfig({
  plugins: [seoHtmlPlugin(), vue(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // 服务端下载大视频可能很久，避免 dev 代理 120s 断开
        timeout: 0,
        proxyTimeout: 0,
      },
    },
  },
})
