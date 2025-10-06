import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import axios from '../api/client'

export default function QuestionDetails(){
  const { id } = useParams()
  const [q, setQ] = useState<any>(null)
  useEffect(()=>{
    if(!id) return
    axios.get(`/questions?id=${id}`).then(r=> setQ((r.data.items||[])[0] || null)).catch(()=>{})
  }, [id])
  if(!q) return <div className="p-6">Not found</div>
  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold">{q.title}</h1>
      <div className="mt-4">{q.content}</div>
    </div>
  )
}
