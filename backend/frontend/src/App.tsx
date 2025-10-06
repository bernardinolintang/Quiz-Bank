import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import ProtectedRoute from './components/ProtectedRoute'
import Questions from './pages/Questions'
import QuestionDetails from './pages/QuestionDetails'
import Assemblies from './pages/Assemblies'
import Performance from './pages/Performance'
import Profile from './pages/Profile'
import Navbar from './components/Navbar'
import Sidebar from './components/Sidebar'

export default function App(){
  return (
    <Routes>
      <Route path="/login" element={<Login/>} />
      <Route path="/" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Dashboard/></div></div></ProtectedRoute>} />
      <Route path="/dashboard" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Dashboard/></div></div></ProtectedRoute>} />
      <Route path="/questions" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Questions/></div></div></ProtectedRoute>} />
      <Route path="/questions/:id" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><QuestionDetails/></div></div></ProtectedRoute>} />
      <Route path="/assemblies" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Assemblies/></div></div></ProtectedRoute>} />
      <Route path="/performance" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Performance/></div></div></ProtectedRoute>} />
      <Route path="/profile" element={<ProtectedRoute><div className="min-h-screen flex"><Sidebar/><div className="flex-1"><Navbar/><Profile/></div></div></ProtectedRoute>} />
    </Routes>
  )
}
