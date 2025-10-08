import React from 'react'
import { Link } from 'react-router-dom'
import { clearToken } from '../utils/auth'

export default function Navbar(){
  const logout = () =>{
    clearToken()
    window.location.href = '/login'
  }
  return (
    <div className="bg-white border-b p-3 flex items-center justify-between">
      <div className="flex items-center">
        <div className="text-lg font-semibold mr-4">QuizBank</div>
        <nav className="text-sm text-gray-700">
          <Link to="/dashboard" className="hover:underline">Dashboard</Link>{' '}
          <Link to="/questions" className="hover:underline">Questions</Link>{' '}
          <Link to="/assemblies" className="hover:underline">Assemblies</Link>{' '}
          <Link to="/performance" className="hover:underline">Performance</Link>{' '}
          <Link to="/profile" className="hover:underline">Profile</Link>
        </nav>
      </div>
      <div>
        <button onClick={logout} className="text-sm text-red-600">Logout</button>
      </div>
    </div>
  )
}
