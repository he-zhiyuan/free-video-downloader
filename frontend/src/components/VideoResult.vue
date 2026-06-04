<script setup>
import { ref, computed } from 'vue'
import { getDirectUrl, downloadViaServer, thumbnailProxyUrl } from '../api/video.js'

const props = defineProps({
  data: { type: Object, required: true },
  url: { type: String, required: true },
})

const selectedFormat = ref(
  props.data.formats?.[0]?.format_id || 'bestvideo+bestaudio/best',
)
const downloading = ref(false)
const downloadMsg = ref('')

const thumbSrc = computed(() => thumbnailProxyUrl(props.data.thumbnail))

/** YouTube 等 DASH 站点直链多为纯视频轨，浏览器会新开页播放且无声音 */
function preferServerDownload(platform, url) {
  const u = (url || '').toLowerCase()
  if (platform === 'YouTube' || u.includes('youtube.com') || u.includes('youtu.be')) return true
  if (platform === 'Bilibili' || u.includes('bilibili.com')) return true
  if (platform === 'TikTok' || u.includes('tiktok.com') || u.includes('douyin.com')) return true
  return false
}

async function handleDownload() {
  downloading.value = true
  downloadMsg.value = ''
  const formatId = selectedFormat.value
  try {
    if (!preferServerDownload(props.data.platform, props.url)) {
      try {
        const res = await getDirectUrl(props.url, formatId)
        if (res.success && res.data?.direct_url) {
          const a = document.createElement('a')
          a.href = res.data.direct_url
          a.rel = 'noopener noreferrer'
          a.download = `${props.data.title || 'video'}.${res.data.ext || 'mp4'}`
          document.body.appendChild(a)
          a.click()
          document.body.removeChild(a)
          downloadMsg.value = '下载已开始'
          return
        }
      } catch {
        /* fallback to server */
      }
    }

    downloadMsg.value =
      '正在服务器下载并合并音视频（视清晰度与网速，可能需要数分钟，请勿关闭页面）…'
    const response = await downloadViaServer(props.url, formatId)
    const cd = response.headers['content-disposition']
    let filename = `${props.data.title || 'video'}.mp4`
    if (cd) {
      const m = cd.match(/filename\*?=(?:UTF-8'')?([^;\n]+)/i)
      if (m) filename = decodeURIComponent(m[1].replace(/"/g, ''))
    }
    const blob = new Blob([response.data])
    const blobUrl = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = blobUrl
    a.download = filename
    a.click()
    window.URL.revokeObjectURL(blobUrl)
    downloadMsg.value = '下载完成'
  } catch (err) {
    const detail = err.response?.data?.detail
    const isTimeout =
      err.code === 'ECONNABORTED' || /timeout/i.test(err.message || '')
    downloadMsg.value = isTimeout
      ? '请求超时。请改选更低清晰度（如 720p）后重试，或检查网络与后端是否在运行。'
      : (typeof detail === 'object' && detail?.error) ||
        err.message ||
        '下载失败，请换清晰度或稍后重试'
  } finally {
    downloading.value = false
  }
}
</script>

<template>
  <section class="mx-auto max-w-4xl px-4 pb-16 sm:px-6">
    <div class="overflow-hidden rounded-2xl border border-border bg-white shadow-lg">
      <div class="grid gap-6 p-6 lg:grid-cols-[280px_1fr]">
        <div class="aspect-video overflow-hidden rounded-xl bg-bg-section lg:aspect-auto lg:min-h-[160px]">
          <img
            v-if="data.thumbnail"
            :src="thumbSrc"
            :alt="data.title"
            class="h-full w-full object-cover"
          />
          <div
            v-else
            class="flex h-full min-h-[120px] items-center justify-center text-text-muted"
          >
            无封面
          </div>
        </div>
        <div>
          <div class="mb-2 flex flex-wrap gap-2">
            <span class="rounded-full bg-primary-light px-3 py-0.5 text-xs font-medium text-primary">
              {{ data.platform }}
            </span>
            <span
              v-if="data.duration_string"
              class="rounded-full bg-bg-section px-3 py-0.5 text-xs text-text-secondary"
            >
              {{ data.duration_string }}
            </span>
          </div>
          <h2 class="text-xl font-bold text-text-primary line-clamp-2">
            {{ data.title }}
          </h2>
          <p
            v-if="data.uploader"
            class="mt-1 text-sm text-text-secondary"
          >
            {{ data.uploader }}
          </p>

          <div class="mt-6">
            <label class="mb-2 block text-sm font-medium text-text-primary">选择清晰度</label>
            <p
              v-if="data.quality_note"
              class="mb-2 rounded-lg bg-primary-light px-3 py-2 text-xs leading-relaxed text-primary"
            >
              {{ data.quality_note }}
            </p>
            <select
              v-model="selectedFormat"
              class="w-full rounded-xl border border-border bg-white px-4 py-3 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
            >
              <option
                v-for="f in data.formats"
                :key="f.format_id"
                :value="f.format_id"
              >
                {{ f.label }}
              </option>
            </select>
          </div>

          <button
            type="button"
            :disabled="downloading"
            class="mt-4 w-full rounded-full bg-primary py-3 text-sm font-semibold text-white shadow-md transition hover:bg-primary-dark disabled:opacity-60 sm:w-auto sm:px-10"
            @click="handleDownload"
          >
            {{ downloading ? '下载中...' : '立即下载' }}
          </button>
          <p
            v-if="downloadMsg"
            class="mt-2 text-xs text-text-secondary"
          >
            {{ downloadMsg }}
          </p>
        </div>
      </div>
    </div>
  </section>
</template>
