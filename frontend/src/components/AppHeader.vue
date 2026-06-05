<script setup>
const links = [
  { href: '#features', label: '功能', title: '查看 VidGrab 核心功能介绍' },
  { href: '#howto', label: '使用', title: '了解视频下载三步操作流程' },
  { href: '#faq', label: '常见问题', title: '查看 VidGrab 视频下载与 AI 总结常见问题' },
  { href: '#pricing', label: '定价', title: '查看免费版与 Pro 方案对比' },
]
</script>

<template>
  <header class="sticky top-0 z-50 border-b border-border bg-white/90 backdrop-blur-md">
    <div class="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
      <a href="/" title="VidGrab 万能视频下载总结器首页" class="flex items-center gap-2 font-semibold text-text-primary">
        <span
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-white text-sm font-bold"
        >V</span>
        <span>VidGrab</span>
      </a>
      <nav class="hidden items-center gap-8 sm:flex">
        <a
          v-for="item in links"
          :key="item.href"
          :href="item.href"
          :title="item.title"
          class="text-sm text-text-secondary transition hover:text-primary"
        >{{ item.label }}</a>
      </nav>
      <a
        href="#pricing"
        title="升级 VidGrab Pro 解锁 AI 总结等功能"
        class="rounded-full bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary-dark"
      >
        升级 Pro
      </a>
    </div>
  </header>
</template>
