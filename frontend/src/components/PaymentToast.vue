<script setup>
import { watch, onBeforeUnmount } from 'vue'

const props = defineProps({
  message: { type: String, default: '' },
  type: { type: String, default: 'success' },
  duration: { type: Number, default: 4500 },
})

const emit = defineEmits(['close'])

let timer = null

function dismiss() {
  if (timer) {
    clearTimeout(timer)
    timer = null
  }
  emit('close')
}

watch(
  () => props.message,
  (msg) => {
    if (timer) clearTimeout(timer)
    if (!msg) return
    timer = setTimeout(dismiss, props.duration)
  },
  { immediate: true },
)

onBeforeUnmount(dismiss)
</script>

<template>
  <Teleport to="body">
    <Transition
      enter-active-class="transition duration-300 ease-out"
      enter-from-class="opacity-0 -translate-y-3 scale-95"
      enter-to-class="opacity-100 translate-y-0 scale-100"
      leave-active-class="transition duration-200 ease-in"
      leave-from-class="opacity-100 translate-y-0 scale-100"
      leave-to-class="opacity-0 -translate-y-2 scale-95"
    >
      <div
        v-if="message"
        class="fixed left-1/2 top-24 z-[95] w-[min(92vw,420px)] -translate-x-1/2"
      >
        <div
          class="flex items-start gap-3 rounded-2xl border px-5 py-4 shadow-xl backdrop-blur-md"
          :class="
            type === 'success'
              ? 'border-success/30 bg-white/95 ring-1 ring-success/10'
              : 'border-border bg-white/95'
          "
        >
          <span
            class="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-lg"
            :class="type === 'success' ? 'bg-success/15 text-success' : 'bg-bg-section text-text-muted'"
          >
            {{ type === 'success' ? '✓' : 'i' }}
          </span>
          <div class="min-w-0 flex-1 pt-0.5">
            <p class="text-sm font-semibold text-text-primary">
              {{ type === 'success' ? '支付成功' : '提示' }}
            </p>
            <p class="mt-1 text-sm leading-relaxed text-text-secondary">{{ message }}</p>
          </div>
          <button
            type="button"
            class="shrink-0 rounded-lg p-1 text-text-muted transition hover:bg-bg-section hover:text-text-primary"
            aria-label="关闭"
            @click="dismiss"
          >
            ✕
          </button>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>
