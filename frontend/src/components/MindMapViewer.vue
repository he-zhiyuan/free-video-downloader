<script setup>
import { ref, watch, onMounted, onBeforeUnmount, nextTick, computed } from 'vue'
import { Markmap } from 'markmap-view'
import { toCanvas, toSvg } from 'html-to-image'
import { applyCanvasWatermark, svgDataUrlWithWatermark } from '../utils/watermark.js'

const props = defineProps({
  data: { type: Object, required: true },
  title: { type: String, default: '思维导图' },
  /** 会员免水印；后续接入会员态时传 true 即可 */
  watermarkFree: { type: Boolean, default: false },
})

const hasWatermark = computed(() => !props.watermarkFree)

const wrapperRef = ref(null)
const svgRef = ref(null)
const exportMenuRef = ref(null)
const isFullscreen = ref(false)
const exporting = ref(false)
const showExportMenu = ref(false)

let mm = null

const MARKMAP_OPTIONS = {
  autoFit: true,
  initialExpandLevel: -1,
  maxWidth: 300,
  paddingX: 14,
  spacingHorizontal: 80,
  spacingVertical: 8,
  zoom: true,
  pan: true,
  color: () => '#1777ff',
}

const EXPORT_IMAGE_OPTS = {
  backgroundColor: '#ffffff',
  pixelRatio: 2,
  cacheBust: true,
}

const EXPORT_FORMATS = computed(() => [
  { id: 'png', label: 'PNG 图片', desc: hasWatermark.value ? '高清位图 · 含水印' : '高清位图 · 无水印' },
  { id: 'jpeg', label: 'JPEG 图片', desc: hasWatermark.value ? '体积更小 · 含水印' : '体积更小 · 无水印' },
  { id: 'svg', label: 'SVG 矢量', desc: hasWatermark.value ? '可无限放大 · 含水印' : '可无限放大 · 无水印' },
  { id: 'markdown', label: 'Markdown', desc: '大纲文本，便于笔记' },
  { id: 'json', label: 'JSON 数据', desc: '结构化数据，便于二次处理' },
])

function escapeHtml(text) {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function treeToPureNode(node) {
  const title = (node.title || node.topic || '未命名').replace(/\n/g, ' ').trim().slice(0, 200)
  return {
    content: `<span>${escapeHtml(title)}</span>`,
    children: (node.children || []).map(treeToPureNode),
  }
}

function treeToMarkdown(node, depth = 0) {
  const level = Math.min(depth + 1, 6)
  const title = (node.title || node.topic || '未命名').replace(/\n/g, ' ').trim()
  let md = `${'#'.repeat(level)} ${title}\n`
  for (const child of node.children || []) {
    md += treeToMarkdown(child, depth + 1)
  }
  return md
}

function buildFreshRoot() {
  return treeToPureNode(props.data)
}

function safeFileName() {
  return (props.title || '思维导图').replace(/[\\/:*?"<>|]/g, '_').slice(0, 80)
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.download = filename
  link.href = url
  link.click()
  URL.revokeObjectURL(url)
}

function downloadDataUrl(dataUrl, filename) {
  const link = document.createElement('a')
  link.download = filename
  link.href = dataUrl
  link.click()
  if (dataUrl.startsWith('blob:')) {
    setTimeout(() => URL.revokeObjectURL(dataUrl), 1000)
  }
}

async function captureCanvas(container) {
  const canvas = await toCanvas(container, EXPORT_IMAGE_OPTS)
  if (hasWatermark.value) {
    applyCanvasWatermark(canvas)
  }
  return canvas
}

async function exportRasterImage(container, mime, quality) {
  const canvas = await captureCanvas(container)
  if (mime === 'image/jpeg') {
    return canvas.toDataURL('image/jpeg', quality ?? 0.92)
  }
  return canvas.toDataURL('image/png')
}

async function renderMap() {
  if (!svgRef.value || !props.data) return

  const root = buildFreshRoot()

  if (!mm) {
    mm = Markmap.create(svgRef.value, MARKMAP_OPTIONS)
  }

  await mm.setData(root, MARKMAP_OPTIONS)
  await nextTick()
  await mm.fit()
}

function fitView() {
  mm?.fit()
}

async function zoomIn() {
  await mm?.rescale(1.25)
}

async function zoomOut() {
  await mm?.rescale(0.8)
}

/** 必须重建树：手动折叠后 payload.fold 会写入节点，仅改 initialExpandLevel 无法清除 */
async function expandAll() {
  if (!mm || !props.data) return
  await mm.setData(buildFreshRoot(), { ...MARKMAP_OPTIONS, initialExpandLevel: -1 })
  await mm.fit()
}

async function collapseAll() {
  if (!mm || !props.data) return
  // depth>=2 折叠：保留根节点 + 二级分支，三级以下收起
  await mm.setData(buildFreshRoot(), { ...MARKMAP_OPTIONS, initialExpandLevel: 2 })
  await mm.fit()
}

function toggleExportMenu() {
  if (exporting.value) return
  showExportMenu.value = !showExportMenu.value
}

async function downloadAs(format) {
  if (!svgRef.value || exporting.value) return
  exporting.value = true
  showExportMenu.value = false

  try {
    const name = safeFileName()
    const container = svgRef.value.parentElement

    if (format === 'png') {
      downloadDataUrl(await exportRasterImage(container, 'image/png'), `${name}.png`)
    } else if (format === 'jpeg') {
      downloadDataUrl(await exportRasterImage(container, 'image/jpeg', 0.92), `${name}.jpg`)
    } else if (format === 'svg') {
      const raw = await toSvg(container, EXPORT_IMAGE_OPTS)
      const href = await svgDataUrlWithWatermark(raw, props.watermarkFree)
      downloadDataUrl(href, `${name}.svg`)
    } else if (format === 'markdown') {
      downloadBlob(
        new Blob([treeToMarkdown(props.data)], { type: 'text/markdown;charset=utf-8' }),
        `${name}.md`,
      )
    } else if (format === 'json') {
      downloadBlob(
        new Blob([JSON.stringify(props.data, null, 2)], { type: 'application/json;charset=utf-8' }),
        `${name}.json`,
      )
    }
  } catch (err) {
    console.error('导出思维导图失败', err)
    alert('导出失败，请稍后重试')
  } finally {
    exporting.value = false
  }
}

function onDocumentClick(e) {
  if (!showExportMenu.value) return
  if (exportMenuRef.value && !exportMenuRef.value.contains(e.target)) {
    showExportMenu.value = false
  }
}

async function toggleFullscreen() {
  const el = wrapperRef.value
  if (!el) return
  try {
    if (!document.fullscreenElement) {
      await el.requestFullscreen()
      isFullscreen.value = true
    } else {
      await document.exitFullscreen()
      isFullscreen.value = false
    }
    await nextTick()
    fitView()
  } catch {
    /* 浏览器可能不支持 */
  }
}

function onFullscreenChange() {
  isFullscreen.value = !!document.fullscreenElement
  nextTick(() => fitView())
}

function destroyMap() {
  mm?.destroy?.()
  mm = null
}

watch(
  () => props.data,
  () => {
    if (props.data) nextTick(() => renderMap())
  },
  { deep: true },
)

onMounted(() => {
  document.addEventListener('fullscreenchange', onFullscreenChange)
  document.addEventListener('click', onDocumentClick)
  if (props.data) renderMap()
})

onBeforeUnmount(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  document.removeEventListener('click', onDocumentClick)
  destroyMap()
})
</script>

<template>
  <div
    ref="wrapperRef"
    class="mindmap-shell overflow-hidden rounded-xl border border-primary/20 bg-white"
    :class="isFullscreen ? 'fixed inset-0 z-50 flex flex-col rounded-none border-0' : ''"
  >
    <div
      class="flex flex-wrap items-center gap-2 border-b border-border bg-bg-section px-3 py-2"
    >
      <span class="mr-1 text-xs text-text-secondary">点击节点圆点展开/折叠 · 滚轮缩放 · 拖拽平移</span>
      <div class="ml-auto flex flex-wrap items-center gap-1.5">
        <button type="button" class="mindmap-btn" title="放大" @click="zoomIn">放大</button>
        <button type="button" class="mindmap-btn" title="缩小" @click="zoomOut">缩小</button>
        <button type="button" class="mindmap-btn" title="适应画布" @click="fitView">适应</button>
        <button type="button" class="mindmap-btn" @click="expandAll">全部展开</button>
        <button type="button" class="mindmap-btn" @click="collapseAll">全部折叠</button>
        <button type="button" class="mindmap-btn" @click="toggleFullscreen">
          {{ isFullscreen ? '退出全屏' : '全屏' }}
        </button>

        <div ref="exportMenuRef" class="relative">
          <button
            type="button"
            class="mindmap-btn mindmap-btn-primary flex items-center gap-1"
            :disabled="exporting"
            @click.stop="toggleExportMenu"
          >
            {{ exporting ? '导出中…' : '下载' }}
            <span class="text-[10px] opacity-80">▾</span>
          </button>
          <div
            v-if="showExportMenu"
            class="export-menu absolute right-0 top-[calc(100%+6px)] z-20 min-w-[200px] overflow-hidden rounded-xl border border-border bg-white py-1 shadow-lg"
            @click.stop
          >
            <button
              v-for="item in EXPORT_FORMATS"
              :key="item.id"
              type="button"
              class="export-menu-item w-full px-3 py-2 text-left"
              @click="downloadAs(item.id)"
            >
              <span class="block text-xs font-medium text-text-primary">{{ item.label }}</span>
              <span class="mt-0.5 block text-[11px] text-text-muted">{{ item.desc }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <div
      class="mindmap-canvas w-full overflow-hidden bg-white"
      :class="isFullscreen ? 'flex-1 min-h-0' : 'h-[min(520px,60vh)]'"
    >
      <svg ref="svgRef" class="h-full w-full" />
    </div>
  </div>
</template>

<style scoped>
.mindmap-btn {
  border-radius: 9999px;
  border: 1px solid var(--color-border);
  background: white;
  padding: 0.35rem 0.75rem;
  font-size: 0.75rem;
  color: var(--color-text-primary);
  transition: border-color 0.15s, color 0.15s;
  cursor: pointer;
}

.mindmap-btn:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
}

.mindmap-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.mindmap-btn-primary {
  border-color: var(--color-primary);
  background: var(--color-primary);
  color: white;
}

.mindmap-btn-primary:hover {
  background: var(--color-primary-dark);
  color: white;
}

.export-menu-item {
  cursor: pointer;
  transition: background-color 0.15s;
}

.export-menu-item:hover {
  background: var(--color-bg-section);
}

/* 有子节点的圆点可点击，显示手型光标 */
.mindmap-canvas :deep(.markmap-node circle) {
  cursor: pointer;
}

.mindmap-canvas :deep(.markmap-link) {
  stroke: #1777ff;
  stroke-width: 1.5px;
  fill: none;
  pointer-events: none;
}

/* 防止思维导图节点内出现滚动条 */
.mindmap-canvas :deep(.markmap-foreign),
.mindmap-canvas :deep(.markmap-foreign div) {
  overflow: visible !important;
}
</style>
