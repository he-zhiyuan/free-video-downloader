<script setup>
import { computed } from 'vue'
import { renderMarkdown } from '../utils/markdown.js'

const props = defineProps({
  content: { type: String, default: '' },
})

const html = computed(() => renderMarkdown(props.content))
</script>

<template>
  <div class="md-content" v-html="html" />
</template>

<style scoped>
.md-content :deep(p) {
  margin: 0.45em 0;
}

.md-content :deep(p:first-child) {
  margin-top: 0;
}

.md-content :deep(p:last-child) {
  margin-bottom: 0;
}

.md-content :deep(ul),
.md-content :deep(ol) {
  margin: 0.45em 0;
  padding-left: 1.35em;
}

.md-content :deep(li) {
  margin: 0.2em 0;
}

.md-content :deep(h1),
.md-content :deep(h2),
.md-content :deep(h3),
.md-content :deep(h4) {
  margin: 0.75em 0 0.35em;
  font-weight: 600;
  line-height: 1.35;
}

.md-content :deep(h1:first-child),
.md-content :deep(h2:first-child),
.md-content :deep(h3:first-child),
.md-content :deep(h4:first-child) {
  margin-top: 0;
}

.md-content :deep(h1) {
  font-size: 1.15em;
}

.md-content :deep(h2) {
  font-size: 1.08em;
}

.md-content :deep(h3),
.md-content :deep(h4) {
  font-size: 1em;
}

.md-content :deep(blockquote) {
  margin: 0.5em 0;
  padding-left: 0.75em;
  border-left: 3px solid var(--color-primary);
  color: var(--color-text-secondary);
}

.md-content :deep(code) {
  border-radius: 4px;
  background: var(--color-bg-section);
  padding: 0.1em 0.35em;
  font-size: 0.9em;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

.md-content :deep(pre) {
  margin: 0.6em 0;
  padding: 0.75em 1em;
  overflow-x: auto;
  border-radius: 8px;
  background: #1e293b;
  color: #e2e8f0;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.md-content :deep(pre::-webkit-scrollbar) {
  display: none;
  width: 0;
  height: 0;
}

.md-content :deep(pre code) {
  background: transparent;
  padding: 0;
  color: inherit;
  font-size: 0.85em;
}

.md-content :deep(a) {
  color: var(--color-primary);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.md-content :deep(table) {
  width: 100%;
  margin: 0.6em 0;
  border-collapse: collapse;
  font-size: 0.92em;
}

.md-content :deep(th),
.md-content :deep(td) {
  border: 1px solid var(--color-border);
  padding: 0.35em 0.55em;
}

.md-content :deep(th) {
  background: var(--color-bg-section);
}

.md-content :deep(hr) {
  margin: 0.75em 0;
  border: none;
  border-top: 1px solid var(--color-border);
}
</style>
