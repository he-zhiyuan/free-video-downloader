# 万能视频下载器（VidGrab）

公网可用的在线视频解析与下载工具。前后端自主实现，下载引擎基于 [yt-dlp](https://github.com/yt-dlp/yt-dlp)。

## 功能

### P0 视频下载

- 粘贴链接解析视频信息（标题、封面、时长、清晰度列表与预估大小）
- **抖音**：基于 [parse-video-py](https://github.com/wujunwei928/parse-video-py)，访客无需配置 Cookie
- YouTube / B 站 / 抖音等：服务端下载（避免直链无声音或防盗链）
- 其他平台：直链优先，失败时服务端代理下载
- B 站 1080P / 720P 等：无需访客 Cookie（官方 API，见运行指南）
- 响应式页面，支持手机浏览器
- 参考 [AI 绘图提示词站](https://ai.codefather.cn/painting) 的蓝白付费导向 UI

### P2 AI 视频总结

解析成功后，在下载卡片下方可一键 **开始 AI 总结**，包含四个 Tab：

| Tab | 说明 |
|-----|------|
| AI 总结 | 卡片式核心摘要 + 章节大纲时间线（Markdown 排版） |
| 字幕转录 | 平台字幕 / 自动字幕 / 语音转写；支持导出 SRT / VTT / TXT |
| 思维导图 | markmap 交互导图：缩放、展开折叠、全屏、多格式导出 |
| AI 对话 | 基于视频内容的追问（Markdown 回复） |

导出思维导图支持 PNG / JPEG / SVG / Markdown / JSON；免费用户图片带 **VidGrab** 水印（会员可免水印，见 `watermarkFree` prop）。字幕文件在「字幕转录」Tab 内一键下载，无需单独模块。

详见 [AI视频总结-方案设计.md](./docs/AI视频总结-方案设计.md) · [AI视频总结-开发实现.md](./docs/AI视频总结-开发实现.md)

## 合规声明

本项目仅供技术学习与研究。请仅下载您拥有版权或已获合法授权的内容，并遵守当地法律法规及各平台服务条款。开发者不对用户使用行为承担法律责任。

## 快速开始

### 前置条件

- Python >= 3.10
- Node.js >= 18
- [ffmpeg](https://ffmpeg.org/)（音视频合并）

### 后端

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# B 站 / 抖音默认无需访客配置 Cookie，见 docs/本地运行与部署指南.md
# AI 总结需配置 DEEPSEEK_API_KEY，见 docs/AI视频总结-方案设计.md
python server.py
# 仅下载（不含 AI 总结）：python main.py
```

API 默认：`http://127.0.0.1:8000`

### 前端

```bash
cd frontend
npm install
npm run dev
```

访问：`http://localhost:5173`

生产构建前请在 `frontend/.env` 配置 `VITE_SITE_URL`（正式 HTTPS 域名），再执行 `npm run build`。详见 [SEO TDK 规范](./docs/seo-tdk.md)。

## SEO 与 GEO

项目已完成 P0 搜索引擎优化（SEO）与生成式引擎优化（GEO），不影响下载与 AI 总结功能：

| 能力 | 说明 |
|------|------|
| TDK / OG / Canonical | 构建时注入完整 meta 与 JSON-LD |
| robots.txt / sitemap.xml | 构建时按 `VITE_SITE_URL` 自动生成 |
| 静态正文兜底 | `#seo-static` 供爬虫读取，对用户隐藏 |
| FAQ 区块 + FAQPage Schema | 首页可见常见问题，利于 AI 引用 |
| HowTo Schema | 三步下载流程结构化标记 |
| AI 爬虫放行 | GPTBot、PerplexityBot、ClaudeBot 等 |

配置与上线检查见 [seo-tdk.md](./docs/seo-tdk.md) · [geo-optimization.md](./docs/geo-optimization.md)。

## 文档

- [需求分析](./docs/需求分析.md)
- [方案设计](./docs/方案设计.md)
- [本地运行与部署指南](./docs/本地运行与部署指南.md)
- [SEO TDK 规范](./docs/seo-tdk.md)
- [GEO 优化说明](./docs/geo-optimization.md)
- [鱼厂 SEO 优化工作流](./docs/鱼厂%20SEO%20优化工作流.md)
- [GEO 优化入门指南](./docs/GEO优化入门指南.md)
- [AI 视频总结 — 方案设计](./docs/AI视频总结-方案设计.md)
- [AI 视频总结 — 开发实现](./docs/AI视频总结-开发实现.md)

## 技术栈

- 后端：FastAPI + yt-dlp（YouTube 等）+ bilibili_parser / douyin_parser（B 站、抖音免 Cookie）+ DeepSeek（总结）
- 前端：Vue 3 + Vite + Tailwind CSS 4 + markmap-view（思维导图）
