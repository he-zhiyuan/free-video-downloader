<script setup>
const steps = [
  { n: '1', title: '粘贴链接', desc: '复制任意支持平台的视频页面 URL' },
  { n: '2', title: '解析视频', desc: '点击解析，查看标题、封面与清晰度列表' },
  { n: '3', title: '选择并下载', desc: '挑选合适画质，一键保存到本地' },
]
</script>

<template>
  <section id="howto" class="py-16 sm:py-20">
    <div class="mx-auto max-w-6xl px-4 sm:px-6">
      <h2 class="text-center text-2xl font-bold text-text-primary">三步完成下载</h2>
      <div class="mt-12 grid gap-8 md:grid-cols-3">
        <div
          v-for="step in steps"
          :key="step.n"
          class="relative text-center"
        >
          <span
            class="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-primary text-lg font-bold text-white"
          >{{ step.n }}</span>
          <h3 class="mt-4 font-semibold">{{ step.title }}</h3>
          <p class="mt-2 text-sm text-text-secondary">{{ step.desc }}</p>
        </div>
      </div>
    </div>
  </section>
</template>
