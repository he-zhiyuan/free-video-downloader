import axios from 'axios'

/** 解析：一般 < 30s，给 3 分钟余量 */
const api = axios.create({
  baseURL: '/api',
  timeout: 180000,
})

/** 服务端下载+合并：大视频可能 5～15 分钟，单独放宽超时 */
const downloadApi = axios.create({
  baseURL: '/api',
  timeout: 0,
})

export async function parseVideo(url) {
  const { data } = await api.post('/parse', { url })
  return data
}

export async function getDirectUrl(url, formatId) {
  const { data } = await api.post('/direct-url', { url, format_id: formatId })
  return data
}

/**
 * @param {object} [options]
 * @param {(ev: { loaded: number, total: number, lengthComputable: boolean }) => void} [options.onProgress]
 */
export async function downloadViaServer(url, formatId, options = {}) {
  return downloadApi.post(
    '/download',
    { url, format_id: formatId },
    {
      responseType: 'blob',
      onDownloadProgress: (e) => {
        options.onProgress?.({
          loaded: e.loaded,
          total: e.total ?? 0,
          lengthComputable: e.lengthComputable,
        })
      },
    },
  )
}

export function thumbnailProxyUrl(url) {
  if (!url) return ''
  return `/api/proxy/thumbnail?url=${encodeURIComponent(url)}`
}
