import React, { useState } from 'react'
import axios from '../api/client'

export default function Performance(){
  const [file, setFile] = useState<File | null>(null)
  const [msg, setMsg] = useState('')

  const upload = async ()=>{
    if(!file) return
    const text = await file.text()
    // simplistic: expect JSON array here for demo
    let data
    try{ data = JSON.parse(text) } catch(e){ setMsg('Invalid JSON'); return }
    await axios.post('/metrics/ingest', data)
    setMsg('Uploaded')
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold mb-4">Performance</h1>
      <input type="file" onChange={e=> setFile(e.target.files?.[0]||null)} />
      <div className="mt-2">
        <button onClick={upload} className="bg-blue-600 text-white px-3 py-1 rounded">Upload</button>
      </div>
      {msg && <div className="mt-2 text-sm">{msg}</div>}
    </div>
  )
}
