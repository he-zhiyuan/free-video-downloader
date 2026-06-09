# AI 视频总结 — 开发实现文档

> 版本：v1.2 | 日期：2026-06-05  
> 原则：**开闭原则** — 不修改 `downloader.py`、`bilibili_parser.py`、`VideoResult.vue` 等已有逻辑，仅新增模块 + 最小集成。

---

## 1. 技术选型

| 能力 | 方案 | 说明 |
|------|------|------|
| SSE 流式 | FastAPI `StreamingResponse` + `text/event-stream` | 总结与对话均走 SSE |
| LLM | DeepSeek OpenAI 兼容 API | `POST /chat/completions`，`stream: true` |
| 模型 | `deepseek-chat`（默认） | 输出 JSON：summary + outline + mindmap |
| 字幕 | B 站 player API + yt-dlp 兜底 | 独立 `subtitle_extractor.py` |
| ASR 兜底 | OpenAI Whisper `whisper-1` | 无字幕时可选，需 `OPENAI_API_KEY` |
| 思维导图 | markmap-view（SVG） | 懒加载，直接树数据转节点，无需 markmap-lib |
| 导图导出 | html-to-image + 自研水印 | PNG/JPEG/SVG/Markdown/JSON |
| 对话渲染 | marked + DOMPurify | `MarkdownContent.vue` |

---

## 2. 文件清单

### 后端（`backend/`）

| 文件 | 职责 |
|------|------|
| `summarize_config.py` | 环境变量 |
| `subtitle_utils.py` | VTT/SRT/B 站 JSON 解析；`segments_to_srt/vtt` 导出 |
| `subtitle_extractor.py` | 字幕提取（B 站不走 yt-dlp 主路径） |
| `bilibili_subtitle.py` | B 站官方字幕 + 音频 ASR |
| `bilibili_cookies.py` | Netscape Cookie 加载（SESSDATA） |
| `summarizer.py` | DeepSeek 总结/导图/对话 |
| `summarize_sessions.py` | 内存会话（对话用） |
| `api_summarize.py` | FastAPI Router + SSE |
| `server.py` | **新入口**：挂载总结路由，不修改 `main.py` |

### 前端（`frontend/src/`）

| 文件 | 职责 |
|------|------|
| `api/summary.js` | SSE 客户端 |
| `components/VideoSummaryPanel.vue` | 四 Tab：总结/字幕/导图/对话 |
| `components/SummaryContent.vue` | AI 总结卡片排版 + 章节大纲时间线 |
| `components/VideoResultContainer.vue` | 包装 `VideoResult` + `VideoSummaryPanel` |
| `components/MindMapViewer.vue` | markmap 交互导图 + 工具栏 + 导出 |
| `components/MarkdownContent.vue` | AI 对话 / 总结 Markdown 渲染 |
| `utils/markdown.js` | marked 封装 |
| `utils/subtitleExport.js` | 字幕片段导出 SRT/VTT/TXT（字幕 Tab 客户端下载） |
| `utils/watermark.js` | 导出图片水印（会员 `watermarkFree` 可跳过） |

### 集成改动（最小）

| 文件 | 改动 |
|------|------|
| `App.vue` | `VideoResult` → `VideoResultContainer` |
| `backend/.env.example` | DeepSeek / Whisper / Cookie / 时长限制 |
| `frontend/package.json` | markmap-view、html-to-image、marked、dompurify |

**启动**：`python server.py`（含下载 + AI 总结）；`python main.py` 仅下载。

---

## 3. 环境变量

```env
DEEPSEEK_API_KEY=sk-xxx          # 总结必填
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

YTDLP_COOKIE_FILE=./www.bilibili.com_cookies.txt  # B 站 AI 字幕建议

OPENAI_API_KEY=                  # 无字幕 ASR 可选
OPENAI_BASE_URL=https://api.openai.com/v1
WHISPER_MODEL=whisper-1

SUMMARIZE_MAX_DURATION=7200      # 默认 2 小时
```

---

## 4. API 设计

### `POST /api/summarize`（SSE）

**Request**
```json
{
  "url": "https://www.bilibili.com/video/BV...",
  "title": "视频标题",
  "duration": 212,
  "platform": "Bilibili"
}
```

**SSE Events**

| event | data |
|-------|------|
| `status` | `{"stage":"extracting_subtitles\|summarizing\|ready"}` |
| `transcript` | `{"segments":[...],"source":"subtitle\|auto_subtitle\|asr"}` |
| `summary_done` | `{"summary":"...","outline":[{"title":"...","timestamp":"MM:SS","points":[]}]}` |
| `mindmap` | `{"root":{"title":"...","children":[]}}` |
| `session` | `{"session_id":"uuid"}` |
| `error` | `{"message":"..."}` |
| `done` | `{}` |

> 注：总结完成后一次性推送 `summary_done`，不再流式输出 JSON 片段到前端。

### `POST /api/summarize/chat`（SSE）

```json
{ "session_id": "uuid", "message": "第三章讲了什么？" }
```

Events：`chat_delta` → `chat_done` → `done` | `error`

---

## 5. 前端交互要点

| 功能 | 实现 |
|------|------|
| 总结加载 | 骨架屏，不展示 LLM 中间 JSON |
| 总结排版 | `SummaryContent`：卡片式摘要 + Markdown；大纲序号/时间戳/要点时间线 |
| 字幕导出 | 字幕转录 Tab「下载字幕」：SRT / VTT / 纯文本 / 带时间戳（客户端 `subtitleExport.js`） |
| 思维导图 | Tab 可见时才挂载 `MindMapViewer`；markmap 向右展开 |
| 全部展开/折叠 | 重建树清除 `fold` 状态；折叠保留根+二级 |
| 导图导出 | PNG/JPEG/SVG/Markdown/JSON；图片左下角 VidGrab 水印 |
| 会员免水印 | `<MindMapViewer :watermark-free="isPremium" />` |
| AI 对话 | 切换 Tab 自动 `focus` 输入框 |
| 滚动条 | 面板内隐藏滚动条（保留滚轮） |

---

## 6. B 站字幕修复要点

1. 总结/字幕不走 yt-dlp 主路径，避免 412
2. 仅使用 **`/x/player/wbi/v2`** 获取字幕列表；旧 `/x/player/v2` 会返回 `ai_subtitle/prod/` 错链（其他视频字幕）
3. 未登录时 wbi API 常返回 0 条 → 需 Cookie（`SESSDATA`）；`bilibili_cookies.py` 通过 `nav` 接口检测过期
4. 分 P：按 URL 中 `?p=N` 选取对应 `cid` 与分 P 时长（`resolve_bilibili_page`）
5. 下载字幕后校验时间轴与视频时长吻合度（8%～120%），多条候选取最吻合的中文字幕
6. 仍无效时 fallback：yt-dlp + Cookie → Whisper ASR
7. Cookie 文件勿提交 Git（`.gitignore` 已忽略 `cookies*.txt`）

---

## 7. 验收测试用例

1. **B 站有字幕**（配置 Cookie）：解析 → AI 总结 → 四 Tab 均有内容
2. **YouTube 有自动字幕**：同上
3. **无字幕视频**：配置 `OPENAI_API_KEY` 后 ASR 成功
4. **未配置 DEEPSEEK_API_KEY**：友好错误，下载不受影响
5. **思维导图**：首次打开连线完整；导出 PNG 含水印
6. **回归**：`python main.py` 原有解析+下载与修改前一致

---

## 8. 架构图

```mermaid
flowchart TB
    subgraph frontend [前端新增]
        Container[VideoResultContainer]
        Panel[VideoSummaryPanel]
        MindMap[MindMapViewer]
        SummaryAPI[api/summary.js]
    end
    subgraph backend [后端新增]
        Server[server.py]
        Router[api_summarize.py]
        Extractor[subtitle_extractor.py]
        BiliSub[bilibili_subtitle.py]
        LLM[summarizer.py]
    end
    subgraph existing [已有-不修改]
        Main[main.py]
        Downloader[downloader.py]
        VideoResult[VideoResult.vue]
    end
    Container --> VideoResult
    Container --> Panel
    Panel --> MindMap
    Panel --> SummaryAPI
    SummaryAPI --> Router
    Server --> Main
    Server --> Router
    Router --> Extractor
    Extractor --> BiliSub
    Router --> LLM
```
