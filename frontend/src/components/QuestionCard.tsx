import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import axios from '../api/client'

export default function QuestionCard({q, onSimilarChange, selected, onToggleSelect}:{q:any, onSimilarChange?:()=>void, selected?:boolean, onToggleSelect?: (id:string, next:boolean)=>void}){
  const [hasSimilar, setHasSimilar] = useState<boolean>(false)
  const [checking, setChecking] = useState(false)

  const checkSimilar = async ()=>{
    setChecking(true)
    try{
      const r = await axios.get(`/questions/${q.id}/similar`)
      setHasSimilar((r.data || []).length > 0)
      if(onSimilarChange) onSimilarChange()
    }catch(e){
      // ignore
    }finally{ setChecking(false) }
  }

  const toggle = ()=>{
    if(onToggleSelect) onToggleSelect(q.id, !selected)
  }

  return (
    <div className="border p-3 rounded bg-white">
      <div className="flex justify-between items-start">
        <div className="flex items-center gap-3">
          <input type="checkbox" checked={!!selected} onChange={toggle} />
          <h3 className="font-semibold">{q.title}</h3>
        </div>
        {hasSimilar && <span className="text-sm text-red-600">Similar found</span>}
      </div>
      <div className="text-sm text-gray-500">{q.course} • {q.difficulty}</div>
      <p className="mt-2 text-sm text-gray-700">{(q.content||'').slice(0,200)}...</p>
      <div className="mt-3 flex items-center justify-between">
        <div>
          <button onClick={checkSimilar} className="text-sm text-gray-600" disabled={checking}>{checking ? 'Checking...' : 'Check similar'}</button>
        </div>
        <div>
          <Link to={`/questions/${q.id}`} className="text-blue-600 text-sm">View</Link>
        </div>
      </div>
    </div>
  )
}
