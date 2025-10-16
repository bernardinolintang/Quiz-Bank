import axios from 'axios'
import { clearToken } from '../utils/auth'

const baseURL = (import.meta as any).env.VITE_API_BASE || 'http://localhost:8000'

const client = axios.create({
  baseURL,
  headers: { 'Content-Type': 'application/json' }
})

// attach JWT
client.interceptors.request.use(cfg => {
  const t = localStorage.getItem('jwt')
  if(t){
    cfg.headers = cfg.headers || {}
    ;(cfg.headers as any).Authorization = `Bearer ${t}`
  }
  return cfg
})

// on 401 remove token and redirect to /login
client.interceptors.response.use(
  res => res,
  err => {
    const status = err?.response?.status
    if(status === 401){
      try{ clearToken() }catch(e){}
      if(typeof window !== 'undefined') window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default client
