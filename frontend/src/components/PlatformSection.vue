<script setup>
const platforms = ['YouTube', 'Bilibili', '抖音', 'TikTok', 'Twitter/X', 'Instagram', 'Facebook', 'Vimeo']
</script>

<template>
  <section class="border-y border-border bg-bg-section py-12">
    <div class="mx-auto max-w-6xl px-4 text-center sm:px-6">
      <h2 class="text-sm font-medium text-text-secondary">
        支持的主流视频平台（及 yt-dlp 兼容的 1800+ 站点）
      </h2>
      <div class="mt-6 flex flex-wrap items-center justify-center gap-3">
        <span
          v-for="name in platforms"
          :key="name"
          class="rounded-full border border-border bg-white px-4 py-2 text-sm font-medium text-text-primary"
        >
          {{ name }}
        </span>
      </div>
    </div>
  </section>
</template>
