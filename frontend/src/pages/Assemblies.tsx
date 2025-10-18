import React, { useEffect, useState } from 'react'
import axios from '../api/client'
import AssemblyPreview from '../components/AssemblyPreview'

export default function Assemblies(){
  const [asm, setAsm] = useState<any>(null)
  const [preview, setPreview] = useState<any[]>([])
  const [latex, setLatex] = useState('')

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
        <h2 className="font-semibold mb-2">LaTeX Editor</h2>
        <textarea className="w-full h-48 border p-2" value={latex} onChange={e=> setLatex(e.target.value)} placeholder="Enter LaTeX here"></textarea>
        <div className="mt-2">
          <button className="px-3 py-1 bg-green-600 text-white rounded mr-2" onClick={async ()=>{
            // download latex as .tex
            const blob = new Blob([latex || ''], { type: 'text/x-tex' })
            const url = window.URL.createObjectURL(blob)
            const a = document.createElement('a')
            a.href = url
            a.download = 'assembly.tex'
            document.body.appendChild(a)
            a.click()
            a.remove()
            window.URL.revokeObjectURL(url)
          }}>Export .tex</button>
        </div>
      </div>
      <div className="mb-4">
        <button className="bg-blue-600 text-white px-3 py-1 rounded" onClick={build}>Auto build 5</button>
      </div>
      <AssemblyPreview items={preview} />
    </div>
  )
}
