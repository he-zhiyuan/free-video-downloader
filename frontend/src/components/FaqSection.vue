<script setup>
import { FAQ_ITEMS } from '../seo/geo.js'
</script>

<template>
  <section id="faq" class="bg-bg-section py-16 sm:py-20">
    <div class="mx-auto max-w-3xl px-4 sm:px-6">
      <h2 class="text-center text-2xl font-bold text-text-primary sm:text-3xl">
        常见问题
      </h2>
      <p class="mx-auto mt-3 max-w-xl text-center text-text-secondary">
        关于 VidGrab 视频下载与 AI 总结的快速解答
      </p>
      <dl class="mt-12 space-y-4">
        <div
          v-for="item in FAQ_ITEMS"
          :key="item.question"
          class="rounded-xl border border-border bg-white p-6 shadow-sm"
        >
          <dt class="font-semibold text-text-primary">{{ item.question }}</dt>
          <dd class="mt-2 text-sm leading-relaxed text-text-secondary">
            {{ item.answer }}
          </dd>
        </div>
      </dl>
    </div>
  </section>
</template>
