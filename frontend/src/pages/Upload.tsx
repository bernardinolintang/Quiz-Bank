import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import client from '../api/client'

export default function Upload(){
  const [questionId, setQuestionId] = useState('')
  const [content, setContent] = useState('')
  const [filePath, setFilePath] = useState('')
  const [ext, setExt] = useState('')
  const [uploadedBy, setUploadedBy] = useState('')
  const [msg, setMsg] = useState('')
  const nav = useNavigate()

  const submit = async (e:any)=>{
    e.preventDefault()
    try{
      await client.post(`/questions/${questionId}/solutions`, { content, file_path: filePath || null, ext: ext || null, uploaded_by: uploadedBy || null })
      setMsg('Success')
      setTimeout(()=> nav(`/questions/${questionId}`), 800)
    }catch(err:any){ setMsg(err?.response?.data?.error || 'Failed') }
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold mb-4">Upload solution</h1>
      <form onSubmit={submit} className="space-y-3 max-w-xl">
        <input value={questionId} onChange={e=> setQuestionId(e.target.value)} placeholder="Question ID" className="border p-2 w-full" />
        <textarea value={content} onChange={e=> setContent(e.target.value)} placeholder="Solution content" className="border p-2 w-full h-40" />
        <input value={filePath} onChange={e=> setFilePath(e.target.value)} placeholder="Optional file path" className="border p-2 w-full" />
        <input value={ext} onChange={e=> setExt(e.target.value)} placeholder="Optional ext" className="border p-2 w-full" />
        <input value={uploadedBy} onChange={e=> setUploadedBy(e.target.value)} placeholder="Uploaded by" className="border p-2 w-full" />
        <div className="flex gap-2">
          <button className="px-3 py-1 bg-blue-600 text-white rounded" type="submit">Upload</button>
        </div>
      </form>
      <div className="mt-2 text-sm text-gray-600">{msg}</div>
    </div>
  )
}
