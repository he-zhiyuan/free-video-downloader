import axios from 'axios'
import { setupAuthInterceptor } from '../utils/auth.js'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

setupAuthInterceptor(api)

export async function register(email, password) {
  const { data } = await api.post('/auth/register', { email, password })
  return data
}

export async function login(email, password) {
  const { data } = await api.post('/auth/login', { email, password })
  return data
}

export async function fetchMe() {
  const { data } = await api.get('/auth/me')
  return data
}

export async function fetchSummaryQuota() {
  const { data } = await api.get('/auth/summary-quota')
  return data
}
