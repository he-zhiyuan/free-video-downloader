<script setup>
import { ref } from 'vue'
import { CONCLUSION_LEAD } from '../seo/geo.js'

const props = defineProps({
  loading: Boolean,
  compact: Boolean,
})
const emit = defineEmits(['parse'])

const url = ref('')
const placeholder = '粘贴视频链接，支持 YouTube / Bilibili / 抖音 / TikTok 等'

const examples = [
  { label: 'YouTube', url: 'https://www.youtube.com/watch?v=dQw4w9WgXcQ' },
  { label: 'Bilibili', url: 'https://www.bilibili.com/video/BV1GJ411x7h7' },
]

function normalizeUrl(raw) {
  let u = raw.trim()
  if (u.includes('bilibili.com') && !u.includes('www.bilibili.com')) {
    u = u.replace('bilibili.com', 'www.bilibili.com')
  }
  return u
}

function onSubmit() {
  const trimmed = normalizeUrl(url.value)
  if (trimmed) emit('parse', trimmed)
}

function useExample(link) {
  url.value = link
  emit('parse', normalizeUrl(link))
}
</script>

<template>
  <section
    :class="[
      'relative overflow-hidden transition-all duration-500',
      compact ? 'border-b border-border bg-bg-section py-4 sm:py-5' : 'bg-gradient-to-b from-primary-light/60 to-white py-16 sm:py-24',
    ]"
  >
    <div
      v-if="!compact"
      class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--color-primary-light)_0%,_transparent_55%)]"
    />
    <div class="relative mx-auto max-w-3xl px-4 sm:px-6" :class="compact ? '' : 'text-center'">
      <template v-if="!compact">
        <p
          class="mb-4 inline-flex items-center rounded-full border border-primary/20 bg-white px-4 py-1 text-xs font-medium text-primary shadow-sm"
        >
          支持 1800+ 平台 · 永久免费基础功能
        </p>
        <h1
          class="text-3xl font-bold tracking-tight text-text-primary sm:text-5xl"
        >
          万能视频下载，
          <span class="text-primary">一键保存</span>
        </h1>
        <p class="mt-4 text-sm leading-relaxed text-text-secondary sm:text-base">
          {{ CONCLUSION_LEAD }}
        </p>
        <p class="mt-3 text-base text-text-secondary sm:text-lg">
          粘贴链接即可解析高清视频。手机、电脑都能用，多清晰度任选——省时省力，学习素材随手存。
        </p>
      </template>

      <form
        :class="[
          'flex flex-col gap-3 sm:flex-row sm:items-center',
          compact ? '' : 'mt-8',
        ]"
        @submit.prevent="onSubmit"
      >
        <input
          v-model="url"
          type="url"
          :placeholder="placeholder"
          required
          class="min-h-12 flex-1 rounded-full border border-border bg-white px-5 text-sm shadow-sm outline-none transition focus:border-primary focus:ring-2 focus:ring-primary/20"
        />
        <button
          type="submit"
          :disabled="loading"
          class="min-h-12 shrink-0 rounded-full bg-primary px-8 text-sm font-semibold text-white shadow-md transition hover:bg-primary-dark disabled:opacity-60"
        >
          {{ loading ? '解析中...' : '解析视频' }}
        </button>
      </form>

      <div
        v-if="!compact"
        class="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs text-text-muted"
      >
        <span>试试：</span>
        <button
          v-for="ex in examples"
          :key="ex.label"
          type="button"
          class="rounded-full border border-border bg-white px-3 py-1 transition hover:border-primary hover:text-primary"
          @click="useExample(ex.url)"
        >
          {{ ex.label }}
        </button>
      </div>
    </div>
  </section>
</template>
