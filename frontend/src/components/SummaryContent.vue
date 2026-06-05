<script setup>
import { computed } from 'vue'
import MarkdownContent from './MarkdownContent.vue'

const props = defineProps({
  summary: { type: String, default: '' },
  outline: { type: Array, default: () => [] },
})

/** 将纯文本总结转为更易读的 Markdown */
function normalizeSummary(text) {
  const trimmed = (text || '').trim()
  if (!trimmed) return ''

  if (/^#{1,6}\s|^\s*[-*]\s|^\s*\d+\.\s/m.test(trimmed)) {
    return trimmed
  }

  if (trimmed.includes('\n\n')) {
    return trimmed
      .split(/\n{2,}/)
      .map((p) => p.trim())
      .filter(Boolean)
      .join('\n\n')
  }

  if (trimmed.includes('\n')) {
    return trimmed
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
      .join('\n\n')
  }

  return trimmed.replace(/([。！？；])\s*/g, '$1\n\n').trim()
}

const summaryMarkdown = computed(() => normalizeSummary(props.summary))
</script>

<template>
  <div class="summary-layout space-y-6">
    <section v-if="summaryMarkdown" class="summary-card">
      <div class="summary-card-header">
        <span class="summary-card-icon" aria-hidden="true">✦</span>
        <h4 class="summary-card-title">核心总结</h4>
      </div>
      <div class="summary-card-body summary-prose">
        <MarkdownContent :content="summaryMarkdown" />
      </div>
    </section>

    <section v-if="outline.length" class="space-y-3">
      <div class="flex items-center gap-2">
        <span class="text-primary text-sm" aria-hidden="true">▤</span>
        <h4 class="text-sm font-semibold text-text-primary">章节大纲</h4>
        <span class="text-xs text-text-muted">{{ outline.length }} 个章节</span>
      </div>

      <div class="outline-list space-y-3">
        <article
          v-for="(section, idx) in outline"
          :key="idx"
          class="outline-item"
        >
          <div class="outline-item-accent" aria-hidden="true" />
          <div class="outline-item-body">
            <div class="flex flex-wrap items-start justify-between gap-2">
              <div class="flex min-w-0 items-start gap-2.5">
                <span class="outline-index">{{ String(idx + 1).padStart(2, '0') }}</span>
                <h5 class="outline-title">{{ section.title }}</h5>
              </div>
              <span
                v-if="section.timestamp"
                class="outline-timestamp shrink-0"
              >
                {{ section.timestamp }}
              </span>
            </div>
            <ul v-if="section.points?.length" class="outline-points">
              <li v-for="(point, pi) in section.points" :key="pi">{{ point }}</li>
            </ul>
          </div>
        </article>
      </div>
    </section>
  </div>
</template>

<style scoped>
.summary-card {
  overflow: hidden;
  border-radius: 1rem;
  border: 1px solid color-mix(in srgb, var(--color-primary) 18%, var(--color-border));
  background: linear-gradient(135deg, var(--color-primary-light) 0%, #ffffff 55%);
}

.summary-card-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  border-bottom: 1px solid color-mix(in srgb, var(--color-primary) 12%, transparent);
  padding: 0.75rem 1.25rem;
}

.summary-card-icon {
  font-size: 0.75rem;
  color: var(--color-primary);
}

.summary-card-title {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-text-primary);
}

.summary-card-body {
  padding: 1.25rem 1.5rem;
}

.summary-prose :deep(.md-content p) {
  margin: 0.65em 0;
  font-size: 0.9375rem;
  line-height: 1.85;
  color: var(--color-text-primary);
  text-align: justify;
}

.summary-prose :deep(.md-content p:first-child) {
  margin-top: 0;
}

.summary-prose :deep(.md-content p:last-child) {
  margin-bottom: 0;
}

.summary-prose :deep(.md-content ul),
.summary-prose :deep(.md-content ol) {
  margin: 0.5em 0;
  padding-left: 1.25em;
  font-size: 0.9375rem;
  line-height: 1.75;
}

.summary-prose :deep(.md-content li) {
  margin: 0.35em 0;
  color: var(--color-text-primary);
}

.summary-prose :deep(.md-content strong) {
  color: var(--color-primary-dark);
  font-weight: 600;
}

.outline-item {
  position: relative;
  display: flex;
  gap: 0;
  overflow: hidden;
  border-radius: 0.875rem;
  border: 1px solid var(--color-border);
  background: var(--color-bg-section);
  transition: border-color 0.15s, box-shadow 0.15s;
}

.outline-item:hover {
  border-color: color-mix(in srgb, var(--color-primary) 35%, var(--color-border));
  box-shadow: 0 2px 8px color-mix(in srgb, var(--color-primary) 8%, transparent);
}

.outline-item-accent {
  width: 4px;
  flex-shrink: 0;
  background: linear-gradient(180deg, var(--color-primary) 0%, color-mix(in srgb, var(--color-primary) 40%, white) 100%);
}

.outline-item-body {
  min-width: 0;
  flex: 1;
  padding: 1rem 1.125rem;
}

.outline-index {
  display: inline-flex;
  height: 1.5rem;
  min-width: 1.75rem;
  align-items: center;
  justify-content: center;
  border-radius: 0.375rem;
  background: var(--color-primary-light);
  font-size: 0.6875rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--color-primary);
}

.outline-title {
  padding-top: 0.125rem;
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--color-text-primary);
}

.outline-timestamp {
  border-radius: 9999px;
  background: white;
  border: 1px solid color-mix(in srgb, var(--color-primary) 25%, var(--color-border));
  padding: 0.2rem 0.6rem;
  font-size: 0.6875rem;
  font-weight: 500;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  color: var(--color-primary);
}

.outline-points {
  margin: 0.75rem 0 0;
  padding: 0;
  list-style: none;
}

.outline-points li {
  position: relative;
  padding-left: 1rem;
  font-size: 0.8125rem;
  line-height: 1.65;
  color: var(--color-text-secondary);
}

.outline-points li + li {
  margin-top: 0.4rem;
}

.outline-points li::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0.55em;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--color-primary);
  opacity: 0.55;
}
</style>
