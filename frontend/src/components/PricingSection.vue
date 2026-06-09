<script setup>
import { ref } from 'vue'
import { PLAN_COMPARISON } from '../seo/geo.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const checkoutLoading = ref(false)
const checkoutError = ref('')

const plans = [
  {
    name: '免费版',
    price: '¥0',
    period: '永久',
    highlight: false,
    features: ['无限次视频解析', '多清晰度下载', '手机 / 电脑访问', '基础平台支持'],
    cta: '当前方案',
    disabled: true,
    isPro: false,
  },
  {
    name: 'Pro',
    price: '$9.99',
    period: '一次性买断',
    highlight: true,
    features: ['AI 视频总结与思维导图', '思维导图导出免水印', '批量下载（即将上线）', '字幕导出与翻译（即将上线）', '优先解析队列（即将上线）'],
    cta: '升级 Pro',
    disabled: false,
    isPro: true,
  },
]

async function handleProClick() {
  checkoutError.value = ''
  if (userStore.isPro) return
  checkoutLoading.value = true
  try {
    await userStore.goUpgrade()
  } catch (err) {
    checkoutError.value = err.message || '无法创建支付，请稍后重试'
  } finally {
    checkoutLoading.value = false
  }
}

function proButtonLabel(plan) {
  if (!plan.isPro) return plan.cta
  if (userStore.isPro) return '已是 Pro 会员'
  if (checkoutLoading.value) return '跳转支付中…'
  return plan.cta
}

function isPlanDisabled(plan) {
  if (!plan.isPro) return true
  return userStore.isPro || checkoutLoading.value
}
</script>

<template>
  <section id="pricing" class="py-16 sm:py-20">
    <div class="mx-auto max-w-6xl px-4 sm:px-6">
      <h2 class="text-center text-2xl font-bold text-text-primary">选择适合你的方案</h2>
      <p class="mx-auto mt-3 max-w-lg text-center text-text-secondary">
        核心下载永久免费；一次性购买 Pro 解锁 AI 总结与导图免水印
      </p>
      <p v-if="checkoutError" class="mx-auto mt-4 max-w-lg text-center text-sm text-error">
        {{ checkoutError }}
      </p>
      <div class="mt-12 grid gap-8 md:grid-cols-2 md:max-w-3xl md:mx-auto">
        <article
          v-for="plan in plans"
          :key="plan.name"
          :class="[
            'rounded-2xl border p-8',
            plan.highlight
              ? 'border-primary bg-gradient-to-b from-primary-light/50 to-white shadow-lg ring-2 ring-primary/20'
              : 'border-border bg-white shadow-sm',
          ]"
        >
          <h3 class="text-lg font-semibold">{{ plan.name }}</h3>
          <p class="mt-2">
            <span class="text-3xl font-bold text-primary">{{ plan.price }}</span>
            <span v-if="plan.period" class="text-sm text-text-muted"> / {{ plan.period }}</span>
          </p>
          <ul class="mt-6 space-y-3">
            <li
              v-for="f in plan.features"
              :key="f"
              class="flex items-start gap-2 text-sm text-text-secondary"
            >
              <span class="text-success">✓</span>
              {{ f }}
            </li>
          </ul>
          <button
            type="button"
            :disabled="isPlanDisabled(plan)"
            :class="[
              'mt-8 w-full rounded-full py-3 text-sm font-semibold transition',
              plan.highlight
                ? 'bg-primary text-white hover:bg-primary-dark disabled:opacity-60'
                : 'border border-border bg-bg-section text-text-secondary',
            ]"
            @click="plan.isPro && handleProClick()"
          >
            {{ proButtonLabel(plan) }}
          </button>
        </article>
      </div>

      <div class="mx-auto mt-12 max-w-2xl overflow-x-auto">
        <table class="w-full min-w-[320px] border-collapse text-left text-sm">
          <caption class="mb-3 text-center text-sm font-medium text-text-secondary">
            VidGrab 免费版与 Pro 版功能对比
          </caption>
          <thead>
            <tr class="border-b border-border">
              <th scope="col" class="py-3 pr-4 font-semibold text-text-primary">功能</th>
              <th scope="col" class="px-4 py-3 font-semibold text-text-primary">免费版</th>
              <th scope="col" class="py-3 pl-4 font-semibold text-text-primary">Pro</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in PLAN_COMPARISON"
              :key="row.feature"
              class="border-b border-border last:border-0"
            >
              <th scope="row" class="py-3 pr-4 font-medium text-text-primary">{{ row.feature }}</th>
              <td class="px-4 py-3 text-text-secondary">{{ row.free }}</td>
              <td class="py-3 pl-4 text-text-secondary">{{ row.pro }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>
</template>
