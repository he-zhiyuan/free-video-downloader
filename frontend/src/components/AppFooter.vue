<script setup>
import { CONTENT_UPDATED_LABEL } from '../seo/geo.js'
</script>

<template>
  <footer class="mt-auto border-t border-border bg-bg-section py-10">
    <div class="mx-auto max-w-6xl px-4 text-center sm:px-6">
      <p class="text-sm font-medium text-text-primary">VidGrab · 万能视频下载总结器</p>
      <p class="mt-2 text-xs text-text-muted">内容更新于 {{ CONTENT_UPDATED_LABEL }}</p>
      <p class="mx-auto mt-4 max-w-2xl text-xs leading-relaxed text-text-muted">
        免责声明：本站仅供技术学习与研究。请仅下载您拥有版权或已获合法授权的内容，并遵守所在地法律法规及各平台服务条款。用户对使用行为自行承担法律责任，本站开发者不承担任何相关责任。
      </p>
      <p class="mt-4 text-xs text-text-muted">© {{ new Date().getFullYear() }} VidGrab</p>
    </div>
  </footer>
</template>
