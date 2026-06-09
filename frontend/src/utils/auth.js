const TOKEN_KEY = 'vidgrab_token'
const DEVICE_KEY = 'vidgrab_device_id'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function getDeviceId() {
  let id = localStorage.getItem(DEVICE_KEY)
  if (!id) {
    id = crypto.randomUUID()
    localStorage.setItem(DEVICE_KEY, id)
  }
  return id
}

export function setupAuthInterceptor(axiosInstance) {
  axiosInstance.interceptors.request.use((config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    config.headers['X-Device-Id'] = getDeviceId()
    return config
  })
}

export function apiHeaders() {
  const headers = { 'X-Device-Id': getDeviceId() }
  const token = getToken()
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }
  return headers
}

/** @deprecated use apiHeaders */
export function authHeaders() {
  return apiHeaders()
}
