import axios from 'axios'

const baseURL = (import.meta as any).env.VITE_API_URL || 'http://localhost:8000'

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

export default client
