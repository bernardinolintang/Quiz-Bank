import React, { useEffect, useState } from 'react'
import axios from '../api/client'

export default function AssemblyPreview({items}:{items:any[]}){
  const [fullItems, setFullItems] = useState<any[]>(items || [])

  useEffect(()=>{
    // If some items are only placeholders (have only id), fetch full details
    const missing = (items || []).filter(it=> !it.title && it.id).map(it=> it.id)
    if(missing.length===0){ setFullItems(items); return }
    axios.get('/questions', { params: { ids: missing.join(',') } }).then(r=>{
      const fetched = r.data.items || []
      // merge by id
      const map = new Map<string, any>()
      for(const f of fetched) map.set(f.id, f)
      const merged = (items || []).map(it => map.get(it.id) || it)
      setFullItems(merged)
    }).catch(()=> setFullItems(items))
  }, [items])

  return (
    <div className="p-3 bg-white rounded border space-y-3">
      {(!fullItems || fullItems.length===0) ? <div className="text-sm text-gray-500">No items</div> : (
        <ol className="list-decimal pl-6 space-y-3">
          {fullItems.map((it,i)=> (
            <li key={it.id || i} className="mb-1 flex gap-2">
              <div className="w-16 h-12 bg-gray-50 border p-2 text-xs text-gray-500 overflow-hidden">{(it.content||'').slice(0,80)}</div>
              <div>
                <div className="font-semibold">{it.title || 'Untitled'}</div>
                <div className="text-sm text-gray-600">{(it.content||'').slice(0,120)}</div>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
