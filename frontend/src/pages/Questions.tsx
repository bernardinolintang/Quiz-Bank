import React, { useEffect, useState } from 'react'
import axios from '../api/client'
import QuestionCard from '../components/QuestionCard'
import AssemblyPreview from '../components/AssemblyPreview'

const CART_KEY = 'local_cart_v1'

export default function Questions(){
  const [items, setItems] = useState<any[]>([])
  const [tags, setTags] = useState('')
  const [course, setCourse] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [msg, setMsg] = useState('')
  const [cart, setCart] = useState<Record<string,boolean>>({})
  const [creating, setCreating] = useState(false)
  const [asmTitle, setAsmTitle] = useState('My assembly')
  const [asmCourse, setAsmCourse] = useState('')

  const [courseFilter, setCourseFilter] = useState('')
  const [conceptFilter, setConceptFilter] = useState('')
  const [tagsFilter, setTagsFilter] = useState('')
  const [diffMin, setDiffMin] = useState('')
  const [diffMax, setDiffMax] = useState('')

  const load = ()=>{
    const params:any = {}
    if(tags) params.tags = tags
    if(course) params.course = course
    if(difficulty) params.difficulty = difficulty
    axios.get('/questions', { params }).then(r=> setItems(r.data.items || [])).catch(()=>{})
  }

  useEffect(()=>{ load() }, [])

  useEffect(()=>{
    try{
      const raw = localStorage.getItem(CART_KEY)
      if(raw) setCart(JSON.parse(raw))
    }catch(e){ }
  }, [])

  useEffect(()=>{
    try{ localStorage.setItem(CART_KEY, JSON.stringify(cart)) }catch(e){}
  }, [cart])

  const uploadZip = async (e:any)=>{
    e.preventDefault()
    if(!file){ setMsg('Please select a zip file'); return }
    const fd = new FormData()
    fd.append('file', file)
    setMsg('Uploading...')
    try{
      // do NOT set Content-Type header when sending FormData; let the browser set the boundary
      const r = await axios.post('/questions/ingest_zip', fd)
      setMsg(`Added ${r.data.added}, updated ${r.data.updated}, skipped ${r.data.skipped}, errors ${r.data.errors}`)
      load()
    }catch(err:any){
      setMsg(err?.response?.data?.error || 'Upload failed')
    }
  }

  const toggleSelect = (id:string, next:boolean)=>{
    setCart(prev=> ({...prev, [id]: next}))
  }

  const selectedIds = Object.entries(cart).filter(([k,v])=>v).map(([k])=>k)

  // ensure we have full details for selected items even if they are not on the current page
  const [remoteSelectedItems, setRemoteSelectedItems] = useState<any[]>([])
  useEffect(()=>{
    const missing = selectedIds.filter(id=> !items.find(it=> it.id===id))
    if(missing.length===0){ setRemoteSelectedItems([]); return }
    axios.get('/questions', { params: { ids: missing.join(',') } }).then(r=> setRemoteSelectedItems(r.data.items || [])).catch(()=> setRemoteSelectedItems([]))
  }, [selectedIds, items])

  // server-side carts
  const [userCarts, setUserCarts] = useState<any[]>([])
  const [saving, setSaving] = useState(false)
  const loadUserCarts = async ()=>{
    try{
  const token = localStorage.getItem('jwt')
      const headers:any = {}
      if(token) headers.Authorization = `Bearer ${token}`
      const r = await axios.get('/carts', { headers })
      setUserCarts(r.data.carts || [])
    }catch(e){ setUserCarts([]) }
  }

  useEffect(()=>{ loadUserCarts() }, [])

  const saveCartToServer = async ()=>{
    if(selectedIds.length===0){ setMsg('No items to save'); return }
    setSaving(true)
    try{
  const token = localStorage.getItem('jwt')
      const headers:any = {}
      if(token) headers.Authorization = `Bearer ${token}`
      // create cart
      const r = await axios.post('/carts', { title: asmTitle }, { headers })
      const cid = r.data.cart_id
      // add items
      await axios.post(`/carts/${cid}/items`, { question_ids: selectedIds }, { headers })
      setMsg('Saved cart to server')
      loadUserCarts()
    }catch(err:any){ setMsg(err?.response?.data?.error || 'Failed to save cart') }
    finally{ setSaving(false) }
  }

  const loadCartIntoLocal = async (cid:string)=>{
    try{
  const token = localStorage.getItem('jwt')
      const headers:any = {}
      if(token) headers.Authorization = `Bearer ${token}`
      const r = await axios.get(`/carts/${cid}`, { headers })
      const ids = (r.data.items||[]).map((it:any)=> it.question_id)
      const next: Record<string,boolean> = {}
      ids.forEach((id:string)=> next[id] = true)
      setCart(next)
      setMsg('Loaded cart')
    }catch(e){ setMsg('Failed to load cart') }
  }

  const createAssembly = async ()=>{
    if(selectedIds.length===0){ setMsg('No items selected'); return }
    setCreating(true)
    try{
      const token = localStorage.getItem('token')
      const headers:any = {}
      if(token) headers.Authorization = `Bearer ${token}`
      const body = { title: asmTitle, course: asmCourse || null, question_ids: selectedIds }
      const r = await axios.post('/assemblies', body, { headers })
      setMsg('Assembly created: ' + (r.data.id || ''))
      // clear cart
      setCart({})
    }catch(err:any){
      setMsg(err?.response?.data?.error || 'Failed to create assembly')
    }finally{ setCreating(false) }
  }

  function fetchQuestions(){
    const params = new URLSearchParams()
    if(courseFilter) params.set('course', courseFilter)
    if(conceptFilter) params.set('concept', conceptFilter)
    if(tagsFilter) params.set('tags', tagsFilter)
    if(diffMin) params.set('difficulty_min', diffMin)
    if(diffMax) params.set('difficulty_max', diffMax)
    axios.get('/questions?'+params.toString()).then(r=>r.data.items).then(setItems).catch(()=>{})
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold mb-4">Questions</h1>

      <form onSubmit={uploadZip} className="mb-4">
        <div className="flex items-center gap-2">
          <input type="file" accept=".zip" onChange={e=> setFile((e.target.files && e.target.files[0]) || null)} />
          <button className="px-3 py-1 bg-blue-600 text-white rounded" type="submit">Upload ZIP</button>
          <span className="text-sm text-gray-600">{msg}</span>
        </div>
      </form>

      <div className="mb-4 flex gap-2">
        <input value={tags} onChange={e=> setTags(e.target.value)} placeholder="tags (comma separated)" className="border p-1" />
        <input value={course} onChange={e=> setCourse(e.target.value)} placeholder="course (e.g. DSA3101)" className="border p-1" />
        <select value={difficulty} onChange={e=> setDifficulty(e.target.value)} className="border p-1">
          <option value="">any difficulty</option>
          <option value="easy">easy</option>
          <option value="medium">medium</option>
          <option value="hard">hard</option>
        </select>
        <button onClick={load} className="px-2 py-1 bg-gray-200">Filter</button>
        <button onClick={()=>{ setTags(''); setCourse(''); setDifficulty(''); load() }} className="px-2 py-1 bg-gray-100">Clear</button>
      </div>

      <div className="mb-4 flex gap-2">
        <input placeholder="Course (DSA3101)" value={courseFilter} onChange={e=>setCourseFilter(e.target.value)} className="border p-1" />
        <input placeholder="Concept" value={conceptFilter} onChange={e=>setConceptFilter(e.target.value)} className="border p-1" />
        <input placeholder="Tags (csv)" value={tagsFilter} onChange={e=>setTagsFilter(e.target.value)} className="border p-1" />
        <input placeholder="diff min" value={diffMin} onChange={e=>setDiffMin(e.target.value)} className="border p-1" />
        <input placeholder="diff max" value={diffMax} onChange={e=>setDiffMax(e.target.value)} className="border p-1" />
        <button onClick={fetchQuestions} className="px-2 py-1 bg-gray-200">Filter</button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-4">
          {items.map(q=> <QuestionCard key={q.id} q={q} onSimilarChange={load} selected={!!cart[q.id]} onToggleSelect={toggleSelect} />)}
        </div>
        <div className="lg:col-span-1">
          <div className="mb-4 sticky top-20">
            <h2 className="font-semibold mb-2">Cart ({selectedIds.length})</h2>
            <AssemblyPreview items={[...items.filter(it=> selectedIds.includes(it.id)), ...remoteSelectedItems]} />
          </div>
          <div className="mb-4 p-3 bg-white rounded border">
            <div className="mb-2 text-sm text-gray-600">Saved carts</div>
            <div className="mb-2 space-y-2">
              {userCarts.map(c=> (
                <div key={c.id} className="flex items-center justify-between">
                  <div className="text-sm">{c.title}</div>
                  <div>
                    <button onClick={()=> loadCartIntoLocal(c.id)} className="text-sm text-blue-600">Load</button>
                  </div>
                </div>
              ))}
            </div>
            <div className="mb-2"><input value={asmTitle} onChange={e=> setAsmTitle(e.target.value)} className="border p-1 w-full" /></div>
            <div className="mb-2"><input value={asmCourse} onChange={e=> setAsmCourse(e.target.value)} placeholder="course (optional)" className="border p-1 w-full" /></div>
            <div className="flex gap-2">
              <button onClick={createAssembly} disabled={creating} className="px-3 py-1 bg-green-600 text-white rounded">{creating ? 'Creating...' : 'Create assembly'}</button>
              <button onClick={()=> setCart({})} className="px-3 py-1 bg-gray-100">Clear</button>
              <button onClick={saveCartToServer} className="px-3 py-1 bg-indigo-600 text-white rounded" disabled={saving}>{saving ? 'Saving...' : 'Save cart'}</button>
            </div>
          </div>
          <div className="text-sm text-gray-600">{msg}</div>
        </div>
      </div>
    </div>
  )
}
