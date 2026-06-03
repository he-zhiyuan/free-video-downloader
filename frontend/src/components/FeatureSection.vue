<script setup>
const features = [
  {
    title: '1800+ 平台',
    desc: '基于 yt-dlp，覆盖 YouTube、B站、抖音、TikTok 等主流站点',
    icon: '🌐',
  },
  {
    title: '多清晰度',
    desc: '解析后自由选择分辨率与格式，满足收藏与剪辑需求',
    icon: '🎬',
  },
  {
    title: '手机可用',
    desc: '响应式设计，浏览器打开即用，无需安装 App',
    icon: '📱',
  },
  {
    title: '极速解析',
    desc: '粘贴链接秒级获取标题、封面与可用格式列表',
    icon: '⚡',
  },
]
</script>

<template>
  <section id="features" class="bg-bg-section py-16 sm:py-20">
    <div class="mx-auto max-w-6xl px-4 sm:px-6">
      <h2 class="text-center text-2xl font-bold text-text-primary sm:text-3xl">
        为什么选择 VidGrab
      </h2>
      <p class="mx-auto mt-3 max-w-xl text-center text-text-secondary">
        专业、快速、随时随地——让视频保存变得简单
      </p>
      <div class="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <article
          v-for="item in features"
          :key="item.title"
          class="rounded-xl border border-border bg-white p-6 shadow-sm transition hover:shadow-md hover:border-primary/30"
        >
          <span class="text-3xl">{{ item.icon }}</span>
          <h3 class="mt-4 font-semibold text-text-primary">{{ item.title }}</h3>
          <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ item.desc }}</p>
        </article>
      </div>
    </div>
  </section>
</template>
