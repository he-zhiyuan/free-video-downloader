<script setup>
import VideoResult from './VideoResult.vue'
import VideoSummaryPanel from './VideoSummaryPanel.vue'

defineProps({
  data: { type: Object, required: true },
  url: { type: String, required: true },
})
</script>

<template>
  <section class="mx-auto max-w-7xl px-4 pb-8 sm:px-6">
    <div class="grid grid-cols-1 items-start gap-4 lg:grid-cols-3 lg:gap-6">
      <div class="lg:sticky lg:top-4 lg:col-span-1">
        <VideoResult :data="data" :url="url" embedded />
      </div>
      <div class="min-h-0 lg:col-span-2">
        <VideoSummaryPanel :data="data" :url="url" auto-start embedded />
      </div>
    </div>
  </section>
</template>
