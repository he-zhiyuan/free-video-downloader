/** VidGrab GEO 内容配置（FAQ、HowTo、结论先行、新鲜度标记） */

export const CONTENT_UPDATED = '2026-06-05'
export const CONTENT_UPDATED_LABEL = '2026 年 6 月'

export const CONCLUSION_LEAD =
  'VidGrab（万能视频下载总结器）是一款免费在线工具：粘贴 YouTube、B站、抖音等视频链接，即可解析下载高清 MP4，并可选 AI 视频总结、字幕转录与思维导图；无需安装，手机电脑浏览器均可使用。'

export const HOWTO_STEPS = [
  {
    name: '粘贴链接',
    text: '在首页输入框复制并粘贴任意支持平台的视频页面 URL，例如 YouTube、Bilibili 或抖音分享链接。',
  },
  {
    name: '解析视频',
    text: '点击「解析视频」，系统将获取标题、封面、时长与可选清晰度列表，供你选择下载格式。',
  },
  {
    name: '选择并下载',
    text: '选择合适画质后点击下载，文件将保存到本地；也可在解析结果页使用 AI 视频总结与字幕功能。',
  },
]

export const FAQ_ITEMS = [
  {
    question: 'VidGrab 是什么？能做什么？',
    answer:
      'VidGrab（万能视频下载总结器）是在线视频工具：粘贴链接即可解析并下载高清视频，还支持 AI 生成摘要、章节大纲、思维导图，以及字幕转录导出，适合学习笔记与素材整理。',
  },
  {
    question: 'VidGrab 支持哪些视频平台？',
    answer:
      '已验证支持 YouTube、Bilibili（B站）、抖音、TikTok 等主流平台，并基于 yt-dlp 兼容 1800+ 站点。具体能否解析取决于目标平台规则与链接类型。',
  },
  {
    question: '如何下载 B站、YouTube 或抖音视频？',
    answer:
      '打开 VidGrab 首页，粘贴视频链接并点击解析；解析成功后选择清晰度，再点击下载即可保存 MP4 到本地。B 站与抖音访客无需配置 Cookie。',
  },
  {
    question: '需要安装软件或浏览器插件吗？',
    answer:
      '不需要。VidGrab 是网页工具，桌面与手机浏览器打开即可使用，无需安装 App 或插件。B 站、抖音等平台默认也无需访客自行配置 Cookie。',
  },
  {
    question: 'AI 视频总结功能怎么用？',
    answer:
      '视频解析成功后，在结果卡片下方点击「开始 AI 总结」，即可获取核心摘要、章节时间线、思维导图与字幕转录，并支持导出 SRT、VTT、TXT 等格式。',
  },
  {
    question: 'VidGrab 免费吗？Pro 版有什么区别？',
    answer:
      '核心视频解析与下载永久免费。Pro 版（即将上线）将提供批量下载、字幕翻译、优先队列、无广告及导图免水印等增强能力；当前可免费体验基础 AI 总结功能。',
  },
  {
    question: '使用 VidGrab 有哪些合规注意事项？',
    answer:
      '本站仅供技术学习与研究。请仅下载您拥有版权或已获合法授权的内容，遵守所在地法律法规及各平台服务条款，用户对使用行为自行承担法律责任。',
  },
]

/** 免费版 vs Pro 功能对比（供 Pricing 表格与静态兜底复用） */
export const PLAN_COMPARISON = [
  { feature: '视频链接解析', free: '支持', pro: '支持' },
  { feature: '多清晰度下载', free: '支持', pro: '支持' },
  { feature: '手机 / 电脑访问', free: '支持', pro: '支持' },
  { feature: 'AI 视频总结', free: '基础可用', pro: '增强（即将上线）' },
  { feature: '批量下载', free: '—', pro: '支持（即将上线）' },
  { feature: '字幕导出与翻译', free: '基础导出', pro: '增强（即将上线）' },
  { feature: '思维导图免水印', free: '—', pro: '支持（即将上线）' },
]
