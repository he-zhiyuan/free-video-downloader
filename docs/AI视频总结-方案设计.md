# AI 视频总结 — 方案设计

> 版本：v1.0 | 日期：2026-06-05  
> 关联：[需求分析.md](./需求分析.md) · [方案设计.md](./方案设计.md)

---

## 1. 架构

```mermaid
flowchart TB
    subgraph fe [前端新增]
        Container[VideoResultContainer]
        Panel[VideoSummaryPanel]
        API[api/summary.js]
    end
    subgraph be [后端新增]
        Server[server.py]
        Router[api_summarize.py]
        Extractor[subtitle_extractor.py]
        LLM[summarizer.py]
        Sessions[summarize_sessions.py]
    end
    Container --> Panel
    Panel --> API
    API -->|SSE| Router
    Server --> Router
    Router --> Extractor
    Router --> LLM
    Router --> Sessions
```

**开闭原则**：`downloader.py`、`VideoResult.vue` 等原有模块不修改；通过 `server.py` 挂载新路由，`VideoResultContainer.vue` 组合 UI。

---

## 2. API

### POST `/api/summarize`（SSE）

**Request**
```json
{
  "url": "https://www.bilibili.com/video/BV...",
  "title": "视频标题",
  "duration": 212,
  "platform": "Bilibili"
}
```

**Events**：`status` → `transcript` → `summary_done` → `mindmap` → `session` → `done` | `error`

### POST `/api/summarize/chat`（SSE）

**Request**
```json
{ "session_id": "uuid", "message": "第三章讲了什么？" }
```

**Events**：`chat_delta` → `chat_done` → `done` | `error`

---

## 3. 字幕策略

| 平台 | 优先 | 兜底 |
|------|------|------|
| B 站 | player/v2 字幕 API | yt-dlp → Whisper ASR |
| YouTube 等 | yt-dlp writesubtitles | Whisper ASR |
| 抖音 | yt-dlp / ASR | Whisper ASR |

---

## 4. LLM

- 供应商：DeepSeek（OpenAI 兼容）
- 端点：`POST {DEEPSEEK_BASE_URL}/chat/completions`
- 模型：`deepseek-chat`（可换 `deepseek-v4-flash`）
- 输出：JSON（summary + outline + mindmap）

---

## 5. 环境变量

见 `backend/.env.example`：`DEEPSEEK_API_KEY`（必填）、`OPENAI_API_KEY`（ASR 可选）、`SUMMARIZE_MAX_DURATION`。

---

## 6. 前端 Tab 设计

| Tab | 内容 |
|-----|------|
| AI 总结 | 卡片式核心摘要（Markdown）+ 章节大纲时间线（时间戳） |
| 字幕转录 | 带时间戳分段列表；可导出 SRT / VTT / TXT |
| 思维导图 | markmap 交互：缩放/折叠/全屏/多格式导出 |
| AI 对话 | 基于会话的追问，Markdown 回复 |

思维导图导出：PNG / JPEG / SVG / Markdown / JSON。免费用户图片带 VidGrab 水印（左下角角标 + 斜向平铺），会员通过 `watermarkFree` prop 免水印。

---

## 7. 启动

```bash
cd backend
python server.py   # 含下载 + AI 总结
# python main.py  # 仅下载（原有行为不变）
```
