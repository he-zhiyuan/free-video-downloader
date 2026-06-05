<script setup>
import VideoResult from './VideoResult.vue'
import VideoSummaryPanel from './VideoSummaryPanel.vue'

defineProps({
  data: { type: Object, required: true },
  url: { type: String, required: true },
})
</script>

<template>
  <VideoResult :data="data" :url="url" />
  <VideoSummaryPanel :data="data" :url="url" />
</template>
