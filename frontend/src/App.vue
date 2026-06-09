<script setup>
import { ref, onMounted } from 'vue'
import AppHeader from './components/AppHeader.vue'
import HeroSection from './components/HeroSection.vue'
import VideoResultContainer from './components/VideoResultContainer.vue'
import FeatureSection from './components/FeatureSection.vue'
import HowToSection from './components/HowToSection.vue'
import PlatformSection from './components/PlatformSection.vue'
import FaqSection from './components/FaqSection.vue'
import PricingSection from './components/PricingSection.vue'
import AppFooter from './components/AppFooter.vue'
import AuthModal from './components/AuthModal.vue'
import PaymentToast from './components/PaymentToast.vue'
import { parseVideo } from './api/video.js'
import { useUserStore } from './stores/user.js'
import { fetchPaymentStatus } from './api/payment.js'

const userStore = useUserStore()
const loading = ref(false)
const videoData = ref(null)
const currentUrl = ref('')
const parseError = ref('')
const paymentToast = ref('')
const paymentToastType = ref('success')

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

function handlePaymentCallback() {
  const params = new URLSearchParams(window.location.search)
  const payment = params.get('payment')
  if (!payment) return

  if (payment === 'success') {
    fetchPaymentStatus()
      .then(() => userStore.fetchMe())
      .then(() => userStore.fetchSummaryQuota())
      .then(() => {
        paymentToastType.value = 'success'
        paymentToast.value = userStore.isPro
          ? 'Pro 会员已开通，AI 总结与导图免水印已解锁'
          : '支付处理中，请稍候刷新页面'
      })
      .catch(() => {
        paymentToastType.value = 'info'
        paymentToast.value = '支付结果同步中，请稍后刷新页面'
      })
  } else if (payment === 'cancel') {
    paymentToastType.value = 'info'
    paymentToast.value = '已取消支付'
  }

  params.delete('payment')
  const qs = params.toString()
  const newUrl = `${window.location.pathname}${qs ? `?${qs}` : ''}${window.location.hash}`
  window.history.replaceState({}, '', newUrl)
}

onMounted(async () => {
  await userStore.init()
  handlePaymentCallback()
})
</script>

<template>
  <AppHeader />
  <AuthModal />
  <PaymentToast
    :message="paymentToast"
    :type="paymentToastType"
    @close="paymentToast = ''"
  />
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
