import React, { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import axios from '../api/client'

const CART_KEY = 'local_cart_v1'

export default function QuestionDetails(){
  const { id } = useParams()
  const [q, setQ] = useState<any>(null)
  const [children, setChildren] = useState<any[]>([])
  useEffect(()=>{
    if(!id) return
    axios.get(`/questions/${id}`).then(r=> setQ(r.data || null)).catch(()=>{})
    axios.get(`/questions/children`, { params: { id } }).then(r=> setChildren(r.data || [])).catch(()=>{})
  }, [id])

  const addAllChildren = ()=>{
    try{
      const raw = localStorage.getItem(CART_KEY)
      const cart = raw ? JSON.parse(raw) : {}
      children.forEach(c=> cart[c.id] = true)
      localStorage.setItem(CART_KEY, JSON.stringify(cart))
      alert(`Added ${children.length} items to cart`)
    }catch(e){ alert('Failed to add') }
  }

  if(!q) return <div className="p-6">Not found</div>
  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold">{q.title}</h1>
      <div className="mt-4">{q.content}</div>
      {children.length>1 && (
        <div className="mt-6">
          <h3 className="font-semibold">Split parts</h3>
          <div className="mt-2">
            <button onClick={addAllChildren} className="px-2 py-1 bg-blue-600 text-white rounded mb-2">Add all parts to cart</button>
            <ol className="list-decimal pl-6">
              {children.map(c=> (
                <li key={c.id} className="mb-2">
                  <div className="font-semibold">{c.title}</div>
                  <div className="text-sm text-gray-700">{(c.content||'').slice(0,300)}</div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}
    </div>
  )
}
