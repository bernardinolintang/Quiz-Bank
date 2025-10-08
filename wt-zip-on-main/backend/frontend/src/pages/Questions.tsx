import React, { useEffect, useState } from 'react'
import axios from '../api/client'
import QuestionCard from '../components/QuestionCard'

export default function Questions(){
  const [items, setItems] = useState<any[]>([])
  const [tags, setTags] = useState('')
  const [course, setCourse] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [msg, setMsg] = useState('')

  const load = ()=>{
    const params:any = {}
    if(tags) params.tags = tags
    if(course) params.course = course
    if(difficulty) params.difficulty = difficulty
    axios.get('/questions', { params }).then(r=> setItems(r.data.items || [])).catch(()=>{})
  }

  useEffect(()=>{ load() }, [])

  const uploadZip = async (e:any)=>{
    e.preventDefault()
    if(!file){ setMsg('Please select a zip file'); return }
    const fd = new FormData()
    fd.append('file', file)
    setMsg('Uploading...')
    try{
      const r = await axios.post('/questions/ingest_zip', fd, { headers: {'Content-Type': 'multipart/form-data'} })
      setMsg(`Added ${r.data.added}, updated ${r.data.updated}, skipped ${r.data.skipped}, errors ${r.data.errors}`)
      load()
    }catch(err:any){
      setMsg(err?.response?.data?.error || 'Upload failed')
    }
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

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map(q=> <QuestionCard key={q.id} q={q} onSimilarChange={load} />)}
      </div>
    </div>
  )
}
