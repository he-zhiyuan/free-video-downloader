<script setup>
import { ref, computed, nextTick, defineAsyncComponent, onMounted, onBeforeUnmount, watch } from 'vue'
import { summarizeVideo, chatAboutVideo, formatTimestamp } from '../api/summary.js'
import { downloadSegmentsAs, SUBTITLE_FORMATS } from '../utils/subtitleExport.js'
import { useUserStore } from '../stores/user.js'
import { formatTrialAfterUse, formatTrialButtonSuffix } from '../utils/trialQuota.js'
import MarkdownContent from './MarkdownContent.vue'
import SummaryContent from './SummaryContent.vue'

const userStore = useUserStore()

const MindMapViewer = defineAsyncComponent(() => import('./MindMapViewer.vue'))

const props = defineProps({
  data: { type: Object, required: true },
  url: { type: String, required: true },
  autoStart: { type: Boolean, default: false },
  embedded: { type: Boolean, default: false },
})

const activeTab = ref('summary')
const tabs = [
  { id: 'summary', label: 'AI 总结' },
  { id: 'transcript', label: '字幕转录' },
  { id: 'mindmap', label: '思维导图' },
  { id: 'chat', label: 'AI 对话' },
]

const loading = ref(false)
const stage = ref('')
const error = ref('')
const trialFeedback = ref('')
const started = ref(false)

const segments = ref([])
const transcriptSource = ref('')
const summary = ref('')
const outline = ref([])
const mindmap = ref(null)
const sessionId = ref('')

const chatInput = ref('')
const chatMessages = ref([])
const chatLoading = ref(false)
const chatEndRef = ref(null)
const chatInputRef = ref(null)
const subtitleMenuRef = ref(null)
const showSubtitleMenu = ref(false)

/** 用于忽略过期 SSE 回调（用户快速切换 URL 时） */
let summarizeGeneration = 0

function toggleSubtitleMenu() {
  showSubtitleMenu.value = !showSubtitleMenu.value
}

function downloadSubtitle(format) {
  if (!segments.value.length) return
  try {
    downloadSegmentsAs(segments.value, format, props.data.title)
    showSubtitleMenu.value = false
  } catch (err) {
    alert(err.message || '字幕导出失败')
  }
}

function onSubtitleMenuOutside(e) {
  if (!showSubtitleMenu.value) return
  if (subtitleMenuRef.value && !subtitleMenuRef.value.contains(e.target)) {
    showSubtitleMenu.value = false
  }
}

const stageLabel = computed(() => {
  const map = {
    extracting_subtitles: '正在提取字幕/转录…',
    summarizing: 'AI 正在分析内容…',
    ready: '完成',
  }
  return map[stage.value] || '处理中…'
})

const sourceLabel = computed(() => {
  const map = {
    subtitle: '平台字幕',
    auto_subtitle: '自动字幕',
    asr: '语音转写',
  }
  return map[transcriptSource.value] || ''
})

const showPanel = computed(
  () => started.value || props.autoStart,
)

const canUseSummary = computed(() => userStore.canUseSummary)

const trialHint = computed(() => userStore.trialQuotaHint)

const trialStatusLine = computed(() => trialFeedback.value || trialHint.value)

const summarizeButtonLabel = computed(() => {
  if (loading.value) return '分析中…'
  if (started.value) return '重新总结'
  if (canUseSummary.value) {
    if (userStore.isPro) return '开始 AI 总结'
    const suffix = formatTrialButtonSuffix(userStore.summaryQuota)
    return `免费试用 AI 总结${suffix}`
  }
  return '升级 Pro 解锁'
})

function goUpgrade() {
  userStore.goUpgrade()
}

function resetState() {
  error.value = ''
  trialFeedback.value = ''
  segments.value = []
  transcriptSource.value = ''
  summary.value = ''
  outline.value = []
  mindmap.value = null
  sessionId.value = ''
  chatMessages.value = []
  chatInput.value = ''
  stage.value = ''
}

async function focusChatInput() {
  await nextTick()
  chatInputRef.value?.focus()
}

function switchTab(tabId) {
  activeTab.value = tabId
  if (tabId === 'chat' && sessionId.value) {
    focusChatInput()
  }
}

async function scrollChatToBottom() {
  await nextTick()
  chatEndRef.value?.scrollIntoView({ behavior: 'smooth' })
}

async function handleSummarize() {
  if (!canUseSummary.value) {
    error.value = trialHint.value || '请升级 Pro 后使用 AI 总结'
    started.value = true
    return
  }

  const gen = ++summarizeGeneration
  loading.value = true
  started.value = true
  resetState()
  activeTab.value = 'summary'

  try {
    await summarizeVideo(
      {
        url: props.url,
        title: props.data.title,
        duration: props.data.duration || 0,
        platform: props.data.platform,
      },
      (event, data) => {
        if (gen !== summarizeGeneration) return
        if (event === 'status') stage.value = data.stage || ''
        else if (event === 'transcript') {
          segments.value = data.segments || []
          transcriptSource.value = data.source || ''
        } else if (event === 'summary_done') {
          summary.value = data.summary || summary.value
          outline.value = data.outline || []
        } else if (event === 'mindmap') {
          mindmap.value = data.root || null
        } else if (event === 'session') {
          sessionId.value = data.session_id || ''
        } else if (event === 'error') {
          error.value = data.message || '总结失败'
        }
      },
    )
    if (gen === summarizeGeneration && !summary.value && !error.value) {
      error.value = '未生成有效总结，请重试'
    }
  } catch (err) {
    if (gen === summarizeGeneration) {
      if (err.code === 'TRIAL_EXHAUSTED' || err.code === 'PRO_REQUIRED') {
        if (err.quota) {
          userStore.summaryQuota = err.quota
        } else {
          await userStore.fetchSummaryQuota()
        }
        trialFeedback.value = formatTrialAfterUse(userStore.summaryQuota)
        error.value = trialFeedback.value || err.message || '试用次数已用完，请升级 Pro'
      } else {
        error.value = err.message || 'AI 总结失败'
      }
    }
  } finally {
    if (gen === summarizeGeneration) {
      loading.value = false
      stage.value = ''
      await userStore.fetchSummaryQuota()
      if (!error.value && !userStore.isPro && userStore.summaryQuota) {
        trialFeedback.value = formatTrialAfterUse(userStore.summaryQuota)
      }
    }
  }
}

async function sendChat() {
  const text = chatInput.value.trim()
  if (!text || chatLoading.value || !sessionId.value) return

  chatMessages.value.push({ role: 'user', content: text })
  chatInput.value = ''
  chatLoading.value = true
  activeTab.value = 'chat'
  await scrollChatToBottom()
  await focusChatInput()

  const assistant = { role: 'assistant', content: '' }
  chatMessages.value.push(assistant)

  try {
    await chatAboutVideo(sessionId.value, text, (event, data) => {
      if (event === 'chat_delta') {
        assistant.content += data.text || ''
        scrollChatToBottom()
      } else if (event === 'chat_done') {
        assistant.content = data.message || assistant.content
      } else if (event === 'error') {
        assistant.content = data.message || '对话失败'
      }
    })
  } catch (err) {
    assistant.content = err.message || '对话失败'
  } finally {
    chatLoading.value = false
    scrollChatToBottom()
    focusChatInput()
  }
}

watch(
  () => props.url,
  () => {
    if (props.autoStart) handleSummarize()
  },
)

onMounted(() => {
  document.addEventListener('click', onSubtitleMenuOutside)
  if (props.autoStart) handleSummarize()
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onSubtitleMenuOutside)
  summarizeGeneration += 1
})
</script>

<template>
  <component
    :is="embedded ? 'div' : 'section'"
    :class="embedded ? 'h-full' : 'mx-auto max-w-4xl px-4 pb-8 sm:px-6'"
  >
    <div
      class="flex flex-col overflow-hidden rounded-2xl border border-border bg-white shadow-lg"
      :class="embedded ? 'min-h-[480px] lg:min-h-[calc(100vh-12rem)]' : ''"
    >
      <!-- 嵌入模式：Tab 栏 + 重新总结 -->
      <template v-if="embedded && showPanel">
        <div class="border-b border-border bg-bg-section px-4 py-2">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="tabs-scroll flex min-w-0 flex-1 gap-1 overflow-x-auto">
              <button
                v-for="tab in tabs"
                :key="tab.id"
                type="button"
                class="shrink-0 rounded-lg px-3 py-1.5 text-sm font-medium transition"
                :class="
                  activeTab === tab.id
                    ? 'bg-white text-primary shadow-sm'
                    : 'text-text-secondary hover:text-primary'
                "
                @click="switchTab(tab.id)"
              >
                {{ tab.label }}
              </button>
            </div>
            <button
              v-if="canUseSummary"
              type="button"
              :disabled="loading"
              class="shrink-0 rounded-full border border-primary/30 bg-white px-4 py-1.5 text-xs font-semibold text-primary transition hover:bg-primary-light disabled:opacity-60"
              @click="handleSummarize"
            >
              {{ loading ? '分析中…' : '重新总结' }}
            </button>
            <button
              v-else-if="!userStore.isPro"
              type="button"
              class="shrink-0 rounded-full bg-primary px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-primary-dark"
              @click="goUpgrade"
            >
              升级 Pro
            </button>
          </div>
          <p
            v-if="trialStatusLine && !userStore.isPro"
            class="mt-1.5 text-xs font-medium text-primary"
          >
            {{ trialStatusLine }}
          </p>
        </div>
      </template>

      <!-- 非嵌入模式：保留原头部（仅非 autoStart 场景） -->
      <div
        v-if="!embedded"
        class="border-b border-border bg-bg-section px-6 py-4"
      >
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 class="text-lg font-bold text-text-primary">AI 视频总结</h3>
            <p class="mt-1 text-xs text-text-secondary">
              快速了解视频大纲、核心要点与知识结构
            </p>
            <p v-if="trialStatusLine && !userStore.isPro" class="mt-1 text-xs text-primary">
              {{ trialStatusLine }}
            </p>
          </div>
          <button
            v-if="canUseSummary"
            type="button"
            :disabled="loading"
            class="rounded-full bg-primary px-6 py-2 text-sm font-semibold text-white shadow-md transition hover:bg-primary-dark disabled:opacity-60"
            @click="handleSummarize"
          >
            {{ summarizeButtonLabel }}
          </button>
          <button
            v-else
            type="button"
            class="rounded-full bg-primary px-6 py-2 text-sm font-semibold text-white shadow-md transition hover:bg-primary-dark"
            @click="goUpgrade"
          >
            升级 Pro 解锁 AI 总结
          </button>
        </div>
      </div>

      <!-- 加载态（尚无内容） -->
      <div
        v-if="loading && !(segments.length || summary || mindmap)"
        class="px-6 py-4"
      >
        <div class="flex items-center gap-2 text-sm text-primary">
          <span class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          {{ stageLabel }}
        </div>
      </div>

      <p v-if="error" class="px-6 py-3 text-sm text-error">{{ error }}</p>

      <!-- 非嵌入模式 Tab 栏 -->
      <template v-if="!embedded && started && (summary || segments.length || mindmap || loading)">
        <div class="tabs-scroll flex gap-1 overflow-x-auto border-b border-border px-4 pt-2">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            type="button"
            class="shrink-0 rounded-t-lg px-4 py-2 text-sm font-medium transition"
            :class="
              activeTab === tab.id
                ? 'bg-white text-primary border border-border border-b-white -mb-px'
                : 'text-text-secondary hover:text-primary'
            "
            @click="switchTab(tab.id)"
          >
            {{ tab.label }}
          </button>
        </div>
      </template>

      <!-- 内容区 -->
      <div
        v-if="showPanel"
        class="panel-scroll flex-1 overflow-y-auto p-4 sm:p-6"
        :class="embedded ? 'min-h-0' : ''"
      >
        <!-- 总结 Tab -->
        <div v-show="activeTab === 'summary'" class="space-y-4">
          <div
            v-if="loading && !summary"
            class="space-y-3 rounded-xl border border-border bg-bg-section p-6"
          >
            <div class="flex items-center gap-2 text-sm text-primary">
              <span class="inline-block h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              {{ stageLabel }}
            </div>
            <p class="text-xs text-text-muted">正在生成结构化总结，请稍候…</p>
            <div class="space-y-2 pt-2">
              <div class="h-3 w-full animate-pulse rounded bg-border/60" />
              <div class="h-3 w-11/12 animate-pulse rounded bg-border/60" />
              <div class="h-3 w-4/5 animate-pulse rounded bg-border/60" />
            </div>
          </div>
          <SummaryContent
            v-else-if="summary || outline.length"
            :summary="summary"
            :outline="outline"
          />
        </div>

        <!-- 字幕 Tab -->
        <div v-show="activeTab === 'transcript'">
          <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
            <p v-if="sourceLabel" class="text-xs text-text-muted">
              来源：{{ sourceLabel }} · 共 {{ segments.length }} 条
            </p>
            <div
              v-if="segments.length"
              ref="subtitleMenuRef"
              class="relative ml-auto"
            >
              <button
                type="button"
                class="rounded-full border border-primary bg-primary px-4 py-1.5 text-xs font-semibold text-white transition hover:bg-primary-dark"
                @click.stop="toggleSubtitleMenu"
              >
                下载字幕 ▾
              </button>
              <div
                v-if="showSubtitleMenu"
                class="absolute right-0 top-[calc(100%+6px)] z-20 min-w-[200px] overflow-hidden rounded-xl border border-border bg-white py-1 shadow-lg"
                @click.stop
              >
                <button
                  v-for="item in SUBTITLE_FORMATS"
                  :key="item.id"
                  type="button"
                  class="w-full px-3 py-2 text-left transition hover:bg-bg-section"
                  @click="downloadSubtitle(item.id)"
                >
                  <span class="block text-xs font-medium text-text-primary">{{ item.label }}</span>
                  <span class="mt-0.5 block text-[11px] text-text-muted">{{ item.desc }}</span>
                </button>
              </div>
            </div>
          </div>
          <div
            class="panel-scroll space-y-2 overflow-y-auto rounded-xl border border-border bg-bg-section p-4"
            :class="embedded ? 'max-h-[calc(100vh-20rem)]' : 'max-h-96'"
          >
            <div
              v-for="(seg, idx) in segments"
              :key="idx"
              class="flex gap-3 text-sm"
            >
              <span class="shrink-0 font-mono text-xs text-primary">
                {{ formatTimestamp(seg.start) }}
              </span>
              <span class="text-text-primary">{{ seg.text }}</span>
            </div>
            <p v-if="loading && !segments.length" class="text-sm text-text-muted">
              {{ stageLabel }}
            </p>
          </div>
        </div>

        <!-- 思维导图 Tab -->
        <div v-show="activeTab === 'mindmap'">
          <MindMapViewer
            v-if="mindmap && activeTab === 'mindmap'"
            :key="sessionId || 'mindmap'"
            :data="mindmap"
            :title="data.title"
            :watermark-free="userStore.isPro"
          />
          <p v-else-if="!mindmap" class="text-sm text-text-muted">
            {{ loading ? stageLabel : '暂无思维导图数据' }}
          </p>
        </div>

        <!-- 对话 Tab -->
        <div v-show="activeTab === 'chat'" class="flex flex-col gap-4">
          <div
            v-if="!sessionId"
            class="rounded-xl bg-bg-section px-4 py-3 text-sm text-text-secondary"
          >
            {{ loading ? stageLabel : '请等待 AI 总结完成后再进行对话追问。' }}
          </div>
          <template v-else>
            <div
              class="panel-scroll space-y-3 overflow-y-auto rounded-xl border border-border bg-bg-section p-4"
              :class="embedded ? 'max-h-[calc(100vh-24rem)]' : 'max-h-80'"
            >
              <p
                v-if="!chatMessages.length"
                class="text-sm text-text-muted"
              >
                基于视频内容提问，例如：「第三章讲了什么？」
              </p>
              <div
                v-for="(msg, idx) in chatMessages"
                :key="idx"
                class="flex"
                :class="msg.role === 'user' ? 'justify-end' : 'justify-start'"
              >
                <div
                  class="max-w-[85%] rounded-2xl px-4 py-2 text-sm leading-relaxed"
                  :class="
                    msg.role === 'user'
                      ? 'bg-primary text-white whitespace-pre-wrap'
                      : 'bg-white border border-border text-text-primary'
                  "
                >
                  <MarkdownContent
                    v-if="msg.role === 'assistant' && msg.content"
                    :content="msg.content"
                  />
                  <template v-else-if="msg.role === 'user'">{{ msg.content }}</template>
                  <span
                    v-if="msg.role === 'assistant' && chatLoading && idx === chatMessages.length - 1 && !msg.content"
                    class="text-text-muted"
                  >思考中…</span>
                </div>
              </div>
              <div ref="chatEndRef" />
            </div>
            <form class="flex gap-2" @submit.prevent="sendChat">
              <input
                ref="chatInputRef"
                v-model="chatInput"
                type="text"
                placeholder="输入问题…"
                :disabled="chatLoading"
                class="min-h-10 flex-1 rounded-full border border-border bg-white px-4 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 disabled:opacity-60"
              />
              <button
                type="submit"
                :disabled="chatLoading || !chatInput.trim()"
                class="shrink-0 rounded-full bg-primary px-5 py-2 text-sm font-semibold text-white disabled:opacity-60"
              >
                发送
              </button>
            </form>
          </template>
        </div>
      </div>

      <div
        v-else-if="!embedded && !started"
        class="px-6 py-10 text-center"
      >
        <p class="text-sm text-text-secondary">
          {{ canUseSummary
            ? '获取视频大纲、字幕转录、思维导图与 AI 对话能力。'
            : '试用额度已用完，升级 Pro 可无限使用。' }}
        </p>
        <p v-if="trialStatusLine && !userStore.isPro" class="mt-2 text-xs font-medium text-primary">
          {{ trialStatusLine }}
        </p>
        <button
          type="button"
          class="mt-5 rounded-full px-6 py-2.5 text-sm font-semibold text-white shadow-md transition"
          :class="canUseSummary ? 'bg-primary hover:bg-primary-dark' : 'bg-primary hover:bg-primary-dark'"
          @click="canUseSummary ? handleSummarize() : goUpgrade()"
        >
          {{ canUseSummary ? summarizeButtonLabel : '升级 Pro' }}
        </button>
        <p v-if="!userStore.isLoggedIn && canUseSummary && trialHint" class="mt-3 text-xs text-text-muted">
          {{ trialHint }}
        </p>
      </div>
    </div>
  </component>
</template>
