import React from 'react'

export default function AssemblyPreview({items}:{items:any[]}){
  return (
    <div className="p-3 bg-white rounded border">
      {items.length===0 ? <div className="text-sm text-gray-500">No items</div> : (
        <ol className="list-decimal pl-6">
          {items.map((it,i)=> (
            <li key={i} className="mb-3">
              <div className="font-semibold">{it.title}</div>
              <div className="text-sm text-gray-600">{(it.content||'').slice(0,200)}</div>
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
