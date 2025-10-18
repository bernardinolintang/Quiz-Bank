import React, { useState } from 'react'
import axios from '../api/client'
import { login as apiLogin } from '../lib/api'

export default function Login(){
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const submit = async (e: React.FormEvent) =>{
    e.preventDefault()
    setError('')
    try{
      // prefer shared helper, but keep axios fallback
      const res = await apiLogin(email, password).catch(()=> null) || await axios.post('/auth/login', { email, password })
      const data = res?.data || res || {}
      const tok = data?.token || data?.access_token || data?.accessToken || data?.access?.token
      if(tok){
        // store token under 'jwt' key used by client
        localStorage.setItem('jwt', tok)
        // also store user email for uploader defaults
        localStorage.setItem('user_email', email)
        // keep zustand store in sync if present
        try{ const mod = await import('../lib/useAuth'); mod.default.getState?.().setToken(tok) }catch(e){}
        window.location.href = '/'
      } else {
        // show server response if present
        const msg = data?.error || data?.message || JSON.stringify(data) || 'Invalid login'
        setError(msg)
      }
    }catch(err:any){
      const server = err?.response?.data
      const msg = server?.error || server?.message || JSON.stringify(server) || err?.message || 'Login failed'
      setError(msg)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <form onSubmit={submit} className="p-6 bg-white rounded shadow-md w-full max-w-md">
        <h2 className="text-xl font-semibold mb-4">Sign in</h2>
        {error && <div className="text-sm text-red-600 mb-2">{error}</div>}
        <label className="block mb-2">
          <span className="text-sm">Email</span>
          <input className="mt-1 block w-full border rounded px-2 py-1" value={email} onChange={e=>setEmail(e.target.value)} />
        </label>
        <label className="block mb-4">
          <span className="text-sm">Password</span>
          <input type="password" className="mt-1 block w-full border rounded px-2 py-1" value={password} onChange={e=>setPassword(e.target.value)} />
        </label>
        <button type="submit" className="w-full bg-blue-600 text-white py-2 rounded">Sign in</button>
      </form>
    </div>
  )
}
