import React, { useEffect, useState } from 'react'
import axios from '../api/client'
import AssemblyPreview from '../components/AssemblyPreview'

export default function Assemblies(){
  const [asm, setAsm] = useState<any>(null)
  const [preview, setPreview] = useState<any[]>([])

  const build = async () =>{
    const res = await axios.post('/assemblies/auto_build', { course: 'demo', qty: 5 })
    const id = res.data?.assembly_id
    if(id){
      const r2 = await axios.get(`/assemblies/${id}/export?fmt=md`)
      setPreview([{title:'Sample', content: r2.data}])
    }
  }

  return (
    <div className="p-6">
      <h1 className="text-xl font-semibold mb-4">Assemblies</h1>
      <div className="mb-4">
        <button className="bg-blue-600 text-white px-3 py-1 rounded" onClick={build}>Auto build 5</button>
      </div>
      <AssemblyPreview items={preview} />
    </div>
  )
}
