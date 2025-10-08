import React, { useState } from 'react'
import axios from '../api/client'

export default function Login(){
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const submit = async (e: React.FormEvent) =>{
    e.preventDefault()
    setError('')
    try{
      const res = await axios.post('/auth/login', { email, password })
      const tok = res.data?.token
      if(tok){
        localStorage.setItem('jwt', tok)
        window.location.href = '/'
      } else {
        setError('Invalid login')
      }
    }catch(err:any){
      setError(err?.response?.data?.error || 'Login failed')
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
