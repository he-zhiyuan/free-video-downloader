import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as authApi from '../api/auth.js'
import { createCheckout } from '../api/payment.js'
import { getToken, setToken } from '../utils/auth.js'
import { formatTrialQuotaHint } from '../utils/trialQuota.js'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)
  const loading = ref(false)
  const authReady = ref(false)
  const showAuthModal = ref(false)
  const authIntent = ref(null)
  const summaryQuota = ref(null)

  const hasToken = computed(() => !!getToken())
  const isLoggedIn = computed(() => !!user.value)
  const isPro = computed(() => !!user.value?.is_pro)

  const trialRemaining = computed(() => {
    if (isPro.value) return null
    const q = summaryQuota.value
    if (q) return q.trial_remaining ?? 0
    if (user.value && !user.value.is_pro) {
      return user.value.summary_trial_remaining ?? 0
    }
    return 0
  })

  const canUseSummary = computed(() => {
    if (isPro.value) return true
    const q = summaryQuota.value
    if (q) return !!q.can_summarize
    if (user.value && !user.value.is_pro) {
      return (user.value.summary_trial_remaining ?? 0) > 0
    }
    return false
  })

  const trialQuotaHint = computed(() => {
    if (isPro.value || !authReady.value) return ''
    return formatTrialQuotaHint(summaryQuota.value)
  })

  async function fetchSummaryQuota() {
    const res = await authApi.fetchSummaryQuota()
    summaryQuota.value = res.quota
    return res.quota
  }

  async function init() {
    authReady.value = false
    const token = getToken()

    if (token) {
      try {
        await fetchMe()
      } catch (err) {
        // 仅 token 无效时清除登录态，网络/服务端错误保留 token 便于重试
        if (err.response?.status === 401) {
          setToken('')
          user.value = null
        }
      }
    }

    try {
      await fetchSummaryQuota()
    } catch {
      /* 额度接口失败不影响登录态 */
    }

    authReady.value = true
  }

  async function fetchMe() {
    loading.value = true
    try {
      const res = await authApi.fetchMe()
      user.value = res.user
      return res.user
    } finally {
      loading.value = false
    }
  }

  async function register(email, password) {
    const res = await authApi.register(email, password)
    setToken(res.access_token)
    user.value = res.user
    showAuthModal.value = false
    await fetchSummaryQuota()
    authReady.value = true
    return res
  }

  async function login(email, password) {
    const res = await authApi.login(email, password)
    setToken(res.access_token)
    user.value = res.user
    showAuthModal.value = false
    await fetchSummaryQuota()
    authReady.value = true
    return res
  }

  function logout() {
    setToken('')
    user.value = null
    summaryQuota.value = null
    fetchSummaryQuota().catch(() => {})
  }

  function openAuth(intent = null) {
    authIntent.value = intent
    showAuthModal.value = true
  }

  function closeAuth() {
    showAuthModal.value = false
    authIntent.value = null
  }

  const checkoutLoading = ref(false)

  async function goUpgrade() {
    if (isPro.value) return
    if (checkoutLoading.value) return

    if (!isLoggedIn.value) {
      openAuth('checkout')
      return
    }

    checkoutLoading.value = true
    try {
      const res = await createCheckout()
      if (res.checkout_url) {
        window.location.href = res.checkout_url
        return
      }
    } catch (err) {
      const detail = err.response?.data?.detail
      const message =
        (typeof detail === 'object' && detail?.message) ||
        (typeof detail === 'string' ? detail : null) ||
        err.message
      throw new Error(message || '无法连接 Stripe，请稍后重试')
    } finally {
      checkoutLoading.value = false
    }

    const pricing = document.getElementById('pricing')
    if (pricing) {
      pricing.scrollIntoView({ behavior: 'smooth' })
    }
  }

  return {
    user,
    loading,
    authReady,
    hasToken,
    showAuthModal,
    authIntent,
    summaryQuota,
    isLoggedIn,
    isPro,
    trialRemaining,
    trialQuotaHint,
    canUseSummary,
    init,
    fetchMe,
    fetchSummaryQuota,
    register,
    login,
    logout,
    openAuth,
    closeAuth,
    checkoutLoading,
    goUpgrade,
  }
})
