<script setup>
const links = [
  { href: '#features', label: '功能' },
  { href: '#howto', label: '使用' },
  { href: '#pricing', label: '定价' },
]
</script>

<template>
  <header class="sticky top-0 z-50 border-b border-border bg-white/90 backdrop-blur-md">
    <div class="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
      <a href="/" class="flex items-center gap-2 font-semibold text-text-primary">
        <span
          class="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-white text-sm font-bold"
        >V</span>
        <span>VidGrab</span>
      </a>
      <nav class="hidden items-center gap-8 sm:flex">
        <a
          v-for="item in links"
          :key="item.href"
          :href="item.href"
          class="text-sm text-text-secondary transition hover:text-primary"
        >{{ item.label }}</a>
      </nav>
      <a
        href="#pricing"
        class="rounded-full bg-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-primary-dark"
      >
        升级 Pro
      </a>
    </div>
  </header>
</template>
