<script setup>
import { ref, watch } from 'vue'
import { createCheckout } from '../api/payment.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const mode = ref('login')
const email = ref('')
const password = ref('')
const error = ref('')
const submitting = ref(false)

watch(
  () => userStore.showAuthModal,
  (open) => {
    if (open) {
      error.value = ''
      email.value = ''
      password.value = ''
      mode.value = 'login'
    }
  },
)

function close() {
  userStore.closeAuth()
}

async function submit() {
  error.value = ''
  submitting.value = true
  try {
    if (mode.value === 'login') {
      await userStore.login(email.value.trim(), password.value)
    } else {
      await userStore.register(email.value.trim(), password.value)
    }
    if (userStore.authIntent === 'checkout' && !userStore.isPro) {
      const res = await createCheckout()
      if (res.checkout_url) {
        window.location.href = res.checkout_url
      }
    }
  } catch (err) {
    const detail = err.response?.data?.detail
    error.value =
      (typeof detail === 'object' && detail?.message) ||
      (typeof detail === 'string' ? detail : null) ||
      err.message ||
      '操作失败'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="userStore.showAuthModal"
      class="fixed inset-0 z-[100] flex items-center justify-center bg-black/40 p-4"
      @click.self="close"
    >
      <div class="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div class="mb-6 flex items-center justify-between">
          <h2 class="text-lg font-bold text-text-primary">
            {{ mode === 'login' ? '登录' : '注册' }}
          </h2>
          <button
            type="button"
            class="text-text-muted hover:text-text-primary"
            aria-label="关闭"
            @click="close"
          >
            ✕
          </button>
        </div>

        <div class="mb-4 flex gap-2 rounded-full bg-bg-section p-1">
          <button
            type="button"
            class="flex-1 rounded-full py-2 text-sm font-medium transition"
            :class="mode === 'login' ? 'bg-white text-primary shadow-sm' : 'text-text-secondary'"
            @click="mode = 'login'"
          >
            登录
          </button>
          <button
            type="button"
            class="flex-1 rounded-full py-2 text-sm font-medium transition"
            :class="mode === 'register' ? 'bg-white text-primary shadow-sm' : 'text-text-secondary'"
            @click="mode = 'register'"
          >
            注册
          </button>
        </div>

        <form class="space-y-4" @submit.prevent="submit">
          <div>
            <label class="mb-1 block text-sm font-medium text-text-secondary">邮箱</label>
            <input
              v-model="email"
              type="email"
              required
              autocomplete="email"
              class="w-full rounded-xl border border-border px-4 py-2.5 text-sm outline-none focus:border-primary"
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label class="mb-1 block text-sm font-medium text-text-secondary">密码</label>
            <input
              v-model="password"
              type="password"
              required
              :minlength="mode === 'register' ? 8 : 1"
              :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
              class="w-full rounded-xl border border-border px-4 py-2.5 text-sm outline-none focus:border-primary"
              placeholder="至少 8 位"
            />
          </div>
          <p v-if="error" class="text-sm text-error">{{ error }}</p>
          <button
            type="submit"
            :disabled="submitting"
            class="w-full rounded-full bg-primary py-3 text-sm font-semibold text-white transition hover:bg-primary-dark disabled:opacity-60"
          >
            {{ submitting ? '处理中…' : mode === 'login' ? '登录' : '注册并继续' }}
          </button>
        </form>
      </div>
    </div>
  </Teleport>
</template>
