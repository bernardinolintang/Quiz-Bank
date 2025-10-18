import React, { useEffect, useState } from 'react'
import client from '../api/client'

export default function Contributions(){
  const [file, setFile] = useState<File | null>(null)
  const [items, setItems] = useState<any[]>([])
  const [msg, setMsg] = useState('')

  const fetchList = async ()=>{
    try{
      const r = await client.get('/contributions?status=pending')
      setItems(r.data.items || [])
    }catch(e:any){ setMsg(e?.response?.data?.error || 'Failed to load') }
  }

  useEffect(()=>{ fetchList() }, [])

  const upload = async (e:any)=>{
    e.preventDefault()
    if(!file) return setMsg('Select a file')
    const fd = new FormData()
    fd.append('file', file)
    fd.append('uploader', localStorage.getItem('user_email') || 'unknown')
    try{
      const r = await client.post('/contributions/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
      setMsg('Uploaded: ' + r.data.id)
      fetchList()
    }catch(e:any){ setMsg(e?.response?.data?.error || 'Upload failed') }
  }

  const review = async (id:string, action:'approve'|'reject')=>{
    try{
      const r = await client.post(`/contributions/${id}/review`, { action, review_note: action === 'approve' ? 'Approved via UI' : 'Rejected via UI' })
      setMsg(JSON.stringify(r.data))
      fetchList()
    }catch(e:any){ setMsg(e?.response?.data?.error || 'Review failed') }
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold mb-4">Contributions</h1>
      <form onSubmit={upload} className="mb-4">
        <input type="file" onChange={e=> setFile(e?.target?.files ? e.target.files[0] : null)} />
        <button className="ml-2 px-2 py-1 bg-green-600 text-white rounded" type="submit">Upload</button>
      </form>

      <div className="space-y-3">
        {items.map(it=> (
          <div key={it.id} className="p-3 border rounded">
            <div><strong>{it.filename || '(no file)'}</strong> — {it.uploader} — {it.created_at}</div>
            <div className="mt-2 flex gap-2">
              <button className="px-2 py-1 bg-blue-600 text-white rounded" onClick={()=> review(it.id, 'approve')}>Approve</button>
              <button className="px-2 py-1 bg-red-600 text-white rounded" onClick={()=> review(it.id, 'reject')}>Reject</button>
            </div>
          </div>
        ))}
      </div>

      <div className="mt-3 text-sm text-gray-600">{msg}</div>
    </div>
  )
}
