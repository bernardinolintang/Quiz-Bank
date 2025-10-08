import React, { useEffect, useState } from 'react'
import axios from '../api/client'

export default function Dashboard(){
  const [user, setUser] = useState<any>(null)
  const [err, setErr] = useState('')

  useEffect(()=>{
    let mounted = true
    axios.get('/auth/whoami').then(r=>{
      if(mounted) setUser(r.data)
    }).catch(e=>{
      setErr('Failed to load user')
    })
    return ()=>{ mounted = false }
  }, [])

  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold">Dashboard</h1>
      {err && <div className="text-red-600">{err}</div>}
      {user ? (
        <div className="mt-4">
          <div>Welcome, <strong>{user.name || user.email || 'user'}</strong></div>
          <pre className="mt-2 text-sm bg-gray-50 p-2 rounded">{JSON.stringify(user, null, 2)}</pre>
        </div>
      ) : (
        <div className="mt-4">Loading...</div>
      )}
    </div>
  )
}
