<script setup>
import { ref } from 'vue'
import AppHeader from './components/AppHeader.vue'
import HeroSection from './components/HeroSection.vue'
import VideoResultContainer from './components/VideoResultContainer.vue'
import FeatureSection from './components/FeatureSection.vue'
import HowToSection from './components/HowToSection.vue'
import PlatformSection from './components/PlatformSection.vue'
import FaqSection from './components/FaqSection.vue'
import PricingSection from './components/PricingSection.vue'
import AppFooter from './components/AppFooter.vue'
import { parseVideo } from './api/video.js'

const loading = ref(false)
const videoData = ref(null)
const currentUrl = ref('')
const parseError = ref('')

async function handleParse(url) {
  loading.value = true
  videoData.value = null
  parseError.value = ''
  currentUrl.value = url
  try {
    const res = await parseVideo(url)
    if (res.success) {
      videoData.value = res.data
    } else {
      parseError.value = res.error || '解析失败'
    }
  } catch (err) {
    const detail = err.response?.data?.detail
    parseError.value =
      (typeof detail === 'object' && detail?.error) ||
      (typeof detail === 'string' ? detail : null) ||
      err.message ||
      '解析失败，请检查链接'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AppHeader />
  <main class="flex-1">
    <HeroSection
      :loading="loading"
      :compact="!!videoData"
      @parse="handleParse"
    />
    <p
      v-if="parseError"
      class="mx-auto max-w-2xl px-4 -mt-4 mb-6 text-center text-sm text-error"
    >
      {{ parseError }}
    </p>
    <VideoResultContainer
      v-if="videoData"
      :data="videoData"
      :url="currentUrl"
    />
    <template v-if="!videoData">
      <FeatureSection />
      <HowToSection />
      <PlatformSection />
      <FaqSection />
      <PricingSection />
    </template>
  </main>
  <AppFooter />
</template>
