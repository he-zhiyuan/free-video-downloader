<script setup>
import { ref, computed, onUnmounted } from 'vue'
import { getDirectUrl, downloadViaServer, thumbnailProxyUrl } from '../api/video.js'

const props = defineProps({
  data: { type: Object, required: true },
  url: { type: String, required: true },
  embedded: { type: Boolean, default: false },
})

const selectedFormat = ref(
  props.data.formats?.[0]?.format_id || 'bestvideo+bestaudio/best',
)
const downloading = ref(false)
const downloadMsg = ref('')
/** null = 服务端准备中（不确定）；0–100 = 可确定进度 */
const downloadPercent = ref(null)
const downloadPhase = ref('') // preparing | receiving | saving
const elapsedSeconds = ref(0)

let elapsedTimer = null

const thumbSrc = computed(() => thumbnailProxyUrl(props.data.thumbnail))

const selectedFormatInfo = computed(() =>
  props.data.formats?.find((f) => f.format_id === selectedFormat.value),
)

const estimatedSizeLabel = computed(() => {
  const f = selectedFormatInfo.value
  const bytes = f?.filesize || f?.filesize_approx
  if (!bytes) return ''
  const mb = bytes / (1024 * 1024)
  return mb >= 1024 ? `约 ${(mb / 1024).toFixed(1)} GB` : `约 ${mb.toFixed(1)} MB`
})

const elapsedLabel = computed(() => {
  const s = elapsedSeconds.value
  const m = Math.floor(s / 60)
  const r = s % 60
  return m > 0 ? `${m}:${String(r).padStart(2, '0')}` : `${s} 秒`
})

const progressBarStyle = computed(() => {
  if (downloadPercent.value == null) return {}
  return { width: `${Math.min(100, Math.max(0, downloadPercent.value))}%` }
})

function preferServerDownload(platform, url) {
  const u = (url || '').toLowerCase()
  if (platform === 'YouTube' || u.includes('youtube.com') || u.includes('youtu.be')) return true
  if (platform === 'Bilibili' || u.includes('bilibili.com')) return true
  if (platform === 'TikTok' || u.includes('tiktok.com') || u.includes('douyin.com')) return true
  return false
}

function startElapsedTimer() {
  elapsedSeconds.value = 0
  elapsedTimer = setInterval(() => {
    elapsedSeconds.value += 1
  }, 1000)
}

function stopElapsedTimer() {
  if (elapsedTimer) {
    clearInterval(elapsedTimer)
    elapsedTimer = null
  }
}

function resetDownloadUi() {
  downloadPercent.value = null
  downloadPhase.value = ''
  elapsedSeconds.value = 0
}

function onServerDownloadProgress({ loaded, total, lengthComputable }) {
  if (!lengthComputable || !total) {
    downloadPhase.value = 'preparing'
    downloadPercent.value = null
    return
  }
  downloadPhase.value = 'receiving'
  downloadPercent.value = Math.round((loaded / total) * 100)
  if (loaded >= total) {
    downloadPhase.value = 'saving'
    downloadPercent.value = 100
  }
}

onUnmounted(() => stopElapsedTimer())

async function handleDownload() {
  downloading.value = true
  downloadMsg.value = ''
  resetDownloadUi()
  startElapsedTimer()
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

    downloadPhase.value = 'preparing'
    downloadMsg.value = '服务端正在下载并合并音视频，完成后会自动开始保存…'
    const response = await downloadViaServer(props.url, formatId, {
      onProgress: onServerDownloadProgress,
    })
    const cd = response.headers['content-disposition']
    let filename = `${props.data.title || 'video'}.mp4`
    if (cd) {
      const m = cd.match(/filename\*?=(?:UTF-8'')?([^;\n]+)/i)
      if (m) filename = decodeURIComponent(m[1].replace(/"/g, ''))
    }
    downloadPhase.value = 'saving'
    downloadPercent.value = 100
    downloadMsg.value = '正在保存到本地…'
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
    stopElapsedTimer()
    downloading.value = false
    if (!downloadMsg.value.includes('失败') && !downloadMsg.value.includes('超时')) {
      setTimeout(() => {
        if (!downloading.value) {
          downloadPercent.value = null
          downloadPhase.value = ''
        }
      }, 3000)
    }
  }
}
</script>

<template>
  <component
    :is="embedded ? 'div' : 'section'"
    :class="embedded ? '' : 'mx-auto max-w-4xl px-4 pb-16 sm:px-6'"
  >
    <div class="overflow-hidden rounded-2xl border border-border bg-white shadow-lg">
      <div
        :class="
          embedded
            ? 'flex flex-col p-4'
            : 'grid gap-6 p-6 lg:grid-cols-[280px_1fr]'
        "
      >
        <div
          :class="
            embedded
              ? 'aspect-video overflow-hidden rounded-xl bg-bg-section'
              : 'aspect-video overflow-hidden rounded-xl bg-bg-section lg:aspect-auto lg:min-h-[160px]'
          "
        >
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

        <div :class="embedded ? 'mt-4' : ''">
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
          <h2
            class="font-bold text-text-primary line-clamp-3"
            :class="embedded ? 'text-base' : 'text-xl line-clamp-2'"
          >
            {{ data.title }}
          </h2>
          <p
            v-if="data.uploader"
            class="mt-1 text-sm text-text-secondary line-clamp-1"
          >
            {{ data.uploader }}
          </p>

          <div :class="embedded ? 'mt-4' : 'mt-6'">
            <label class="mb-2 block text-sm font-medium text-text-primary">选择清晰度</label>
            <p
              v-if="data.quality_note"
              class="mb-2 rounded-lg bg-primary-light px-3 py-2 text-xs leading-relaxed text-primary"
            >
              {{ data.quality_note }}
            </p>
            <select
              v-model="selectedFormat"
              :disabled="downloading"
              class="w-full rounded-xl border border-border bg-white px-4 py-2.5 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 disabled:opacity-60"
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
            class="mt-4 w-full rounded-full bg-primary py-2.5 text-sm font-semibold text-white shadow-md transition hover:bg-primary-dark disabled:opacity-60"
            @click="handleDownload"
          >
            {{ downloading ? '下载中…' : '立即下载' }}
          </button>

          <!-- 下载进度 -->
          <div
            v-if="downloading"
            class="mt-4 rounded-xl border border-primary/20 bg-primary-light/40 p-3"
            role="status"
            aria-live="polite"
          >
            <div class="mb-2 flex items-center justify-between gap-2 text-sm">
              <span class="font-medium text-primary">
                <template v-if="downloadPhase === 'receiving'">
                  正在接收文件…
                  <template v-if="downloadPercent != null"> {{ downloadPercent }}%</template>
                </template>
                <template v-else-if="downloadPhase === 'saving'">正在保存…</template>
                <template v-else>服务端处理中…</template>
              </span>
              <span class="shrink-0 text-xs text-text-secondary">已等待 {{ elapsedLabel }}</span>
            </div>

            <div
              class="h-2 overflow-hidden rounded-full bg-white/80"
              :class="{ 'progress-indeterminate': downloadPercent == null }"
            >
              <div
                class="progress-fill h-full rounded-full bg-primary transition-[width] duration-300 ease-out"
                :style="progressBarStyle"
              />
            </div>

            <p class="mt-2 text-xs leading-relaxed text-text-secondary">
              <template v-if="downloadPhase === 'preparing' || downloadPercent == null">
                正在从平台拉取并合并视频，大文件可能需要数分钟，请勿关闭页面。
                <span v-if="estimatedSizeLabel">（{{ estimatedSizeLabel }}）</span>
              </template>
              <template v-else-if="downloadPhase === 'receiving'">
                文件已从服务器传出，请保持网络畅通。
              </template>
              <template v-else>即将完成。</template>
            </p>
          </div>

          <p
            v-else-if="downloadMsg"
            class="mt-2 text-xs"
            :class="downloadMsg.includes('完成') ? 'text-green-600' : 'text-text-secondary'"
          >
            {{ downloadMsg }}
          </p>
        </div>
      </div>
    </div>
  </component>
</template>

<style scoped>
.progress-indeterminate .progress-fill {
  width: 40% !important;
  animation: progress-slide 1.4s ease-in-out infinite;
}

@keyframes progress-slide {
  0% {
    transform: translateX(-100%);
  }
  100% {
    transform: translateX(350%);
  }
}
</style>
