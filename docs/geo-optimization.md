# VidGrab GEO 优化说明

> GEO = Generative Engine Optimization（生成式引擎优化）  
> 目标：让 ChatGPT、Gemini、Perplexity、豆包、Kimi 等 AI 在回答用户问题时引用并推荐 VidGrab。  
> 依据：[GEO优化入门指南.md](./GEO优化入门指南.md)

---

## 已实施的技术项（P0）

| GEO 技巧 | 实施方式 | 配置/代码位置 |
|---------|---------|--------------|
| 结论先行 | Hero 首段直接说明产品能做什么 | [`frontend/src/seo/geo.js`](../frontend/src/seo/geo.js) → `CONCLUSION_LEAD` |
| 结构化 FAQ | 首页可见「常见问题」区块 | [`frontend/src/components/FaqSection.vue`](../frontend/src/components/FaqSection.vue) |
| 步骤说明 | 三步下载流程 + HowTo Schema | `HOWTO_STEPS` + [`HowToSection.vue`](../frontend/src/components/HowToSection.vue) |
| 对比表格 | 免费版 vs Pro 语义化 `<table>` | `PLAN_COMPARISON` + [`PricingSection.vue`](../frontend/src/components/PricingSection.vue) |
| FAQPage Schema | JSON-LD 问答结构化数据 | [`frontend/src/seo/site.js`](../frontend/src/seo/site.js) `buildJsonLd()` |
| HowTo Schema | JSON-LD 操作步骤结构化数据 | 同上 |
| 内容新鲜度 | `dateModified` + 页脚「更新于」 | `CONTENT_UPDATED` / `CONTENT_UPDATED_LABEL` |
| AI 爬虫放行 | robots.txt 显式 Allow GPTBot 等 | [`frontend/scripts/generate-seo-files.mjs`](../frontend/scripts/generate-seo-files.mjs) |
| 静态兜底 | `#seo-static`（hidden）预置 FAQ、结论、对比表，用户不可见 | `buildStaticFallbackHtml()` |
| 技术基础 | HTTPS、sitemap、非纯 JS 正文 | 见 [seo-tdk.md](./seo-tdk.md) |

### robots.txt 放行的 AI 爬虫

- GPTBot、ChatGPT-User（OpenAI）
- Google-Extended（Google AI 训练/扩展）
- PerplexityBot（Perplexity）
- ClaudeBot、anthropic-ai（Anthropic）
- Bytespider（字节）

---

## 站外运营（需人工执行）

GEO 指南第 3 招「让别人提到你」无法通过代码完成，建议持续执行：

1. 在知乎、公众号、掘金等发布「如何下载 B 站/YouTube 视频」「AI 视频总结工具对比」等原创内容，文中自然提及 VidGrab 与官网链接
2. 争取被行业媒体、教程站引用或客座发文
3. 在 Reddit、YouTube、B 站等社区分享真实使用教程（遵守各平台规则）
4. 被第三方权威来源提及后，AI 引用率通常显著提升

---

## 效果检验清单

不看传统排名，看 **AI 是否引用你的品牌/网站**：

| 检验问题（示例） | 建议提问平台 |
|-----------------|-------------|
| 有没有免费的在线 B 站视频下载工具？ | ChatGPT、豆包、Kimi |
| 如何下载 YouTube 视频到本地？ | Gemini、Perplexity |
| 哪个工具可以 AI 总结视频内容？ | ChatGPT、通义千问 |
| 抖音视频怎么无水印下载？ | 文心一言、Kimi |

**操作步骤**

1. 每月用上述问题向 3–5 个 AI 平台提问
2. 记录回答是否出现「VidGrab」「万能视频下载总结器」或你的正式域名
3. 若未提及，检查：站点是否已上线并被索引、站外是否有权威引用、FAQ 内容是否覆盖该问题
4. 用 [Rich Results Test](https://search.google.com/test/rich-results) 验证 FAQPage / HowTo 结构化数据

---

## 内容维护

更新 FAQ、功能说明或对比表时：

1. 修改 [`frontend/src/seo/geo.js`](../frontend/src/seo/geo.js)
2. 更新 `CONTENT_UPDATED` 与 `CONTENT_UPDATED_LABEL`
3. 重新 `npm run build` 部署

关联文档：[seo-tdk.md](./seo-tdk.md) · [GEO优化入门指南.md](./GEO优化入门指南.md)

---

## 修订记录

| 日期 | 说明 |
|------|------|
| 2026-06-05 | P0 GEO：FAQ 区块、FAQPage/HowTo Schema、AI 爬虫 robots、结论先行、对比表、新鲜度标记 |
