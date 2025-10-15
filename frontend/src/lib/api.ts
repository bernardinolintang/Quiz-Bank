import client from '../api/client'

export async function getQuestions(params?: any){
  const r = await client.get('/questions', { params })
  return r.data
}

export async function getQuestion(id: string){
  const r = await client.get(`/questions/${id}`)
  return r.data
}

export async function getSimilar(id: string){
  const r = await client.get(`/questions/${id}/similar`)
  return r.data
}

export async function getMetrics(id: string){
  const r = await client.get(`/questions/${id}/metrics`)
  return r.data
}

export async function login(email: string, password: string){
  const r = await client.post('/auth/login', { email, password })
  return r.data
}

export async function createAssembly(payload:any){
  const r = await client.post('/assemblies', payload)
  return r.data
}

export async function autoBuildAssembly(payload:any){
  const r = await client.post('/assemblies/auto_build', payload)
  return r.data
}

export async function exportAssembly(id:string, fmt='md'){
  const r = await client.get(`/assemblies/${id}/export`, { params: { fmt }, responseType: 'blob' })
  // trigger download
  const url = window.URL.createObjectURL(r.data)
  const a = document.createElement('a')
  a.href = url
  a.download = `assembly-${id}.${fmt}`
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
  return true
}

export async function attachTags(qid:string, tags: string[]){
  const r = await client.post(`/questions/${qid}/tags`, { tags })
  return r.data
}

export async function setOptions(qid:string, options: {label:string, content:string, is_correct:boolean}[]){
  const r = await client.post(`/questions/${qid}/options`, { options })
  return r.data
}

export default client
