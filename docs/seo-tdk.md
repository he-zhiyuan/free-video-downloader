# VidGrab SEO TDK 管理规范

> 依据 [鱼厂 SEO 优化工作流](./鱼厂%20SEO%20优化工作流.md) 维护。  
> 配置源码：[`frontend/src/seo/site.js`](../frontend/src/seo/site.js)

---

## TDK 模板表

| 页面模板 | 路径规则 | 标题模板 | 描述模板 | 关键词模板 | 动态变量 | 示例 | 负责人 | 更新时间 |
|----------|----------|----------|----------|------------|----------|------|--------|----------|
| 首页 | `/` | `{产品名} - {品牌} \| {核心卖点}` | 产品定位 + 平台覆盖 + AI 能力 + CTA | 核心业务词 ≤10 个 | 无（静态） | 见下方示例 | 开发 | 2026-06-05 |

### 首页当前 TDK（示例）

**Title**

```
万能视频下载总结器 - VidGrab | 免费在线解析下载与AI视频总结
```

**Description**

```
万能视频下载总结器 VidGrab 支持 YouTube、B站、抖音等 1800+ 平台，一键在线解析下载高清视频，并提供 AI 视频总结、字幕转录与思维导图。无需安装插件，手机电脑免费使用，立即粘贴链接体验。
```

**Keywords**

```
视频下载,在线视频下载,B站视频下载,YouTube视频下载,抖音视频下载,AI视频总结,视频字幕下载,万能视频下载器,VidGrab
```

---

## 技术 SEO 资产

| 资产 | 路径 | 说明 |
|------|------|------|
| SEO 配置 | `frontend/src/seo/site.js` | TDK、JSON-LD、静态兜底 HTML |
| 构建注入 | `frontend/vite.config.js` | `transformIndexHtml` 注入 meta 与 `#app` 兜底 |
| robots.txt | `frontend/public/robots.txt` | 构建时按 `VITE_SITE_URL` 生成 |
| sitemap.xml | `frontend/public/sitemap.xml` | 构建时生成，当前仅首页 |
| OG 分享图 | `frontend/public/og-image.png` | 1200×630，绝对 URL 引用 |
| 环境变量 | `frontend/.env` → `VITE_SITE_URL` | 生产 HTTPS 域名，无末尾斜杠 |

---

## 构建与部署

生产构建前在 `frontend/.env` 配置：

```env
VITE_SITE_URL=https://your-domain.com
```

然后执行：

```bash
cd frontend
npm run build
```

构建流程会自动：生成 `public/` 与 `dist/` 下的 `robots.txt`、`sitemap.xml`，并在 `index.html` 注入完整 TDK、OG、JSON-LD 及静态正文兜底。

---

## 上线检查清单

1. [ ] 生产环境已设置 `VITE_SITE_URL` 并重新 `npm run build`
2. [ ] 浏览器「查看网页源代码」可见完整 Title、Description、Keywords、canonical、OG、JSON-LD
3. [ ] `#seo-static` 静态兜底含 H1 与主要章节文案（查看网页源代码可见，对用户隐藏）
4. [ ] 访问 `https://你的域名/robots.txt` 与 `https://你的域名/sitemap.xml` 返回 200
5. [ ] [百度搜索资源平台](https://ziyuan.baidu.com/) 提交 sitemap、开启普通收录
6. [ ] [必应 Webmaster](https://www.bing.com/webmasters) 提交站点地图
7. [ ] [Rich Results Test](https://search.google.com/test/rich-results) 验证 JSON-LD 结构化数据
8. [ ] 微信等分享预览显示正确标题、描述与 og-image

---

## 修订记录

| 日期 | 说明 |
|------|------|
| 2026-06-05 | P0 技术 SEO：首页 TDK、OG、Schema、robots、sitemap、SPA 静态兜底 |
