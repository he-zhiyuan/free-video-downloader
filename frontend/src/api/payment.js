import axios from 'axios'
import { setupAuthInterceptor } from '../utils/auth.js'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

setupAuthInterceptor(api)

export async function createCheckout() {
  const { data } = await api.post('/payment/checkout')
  return data
}

export async function fetchPaymentStatus() {
  const { data } = await api.get('/payment/status')
  return data
}
