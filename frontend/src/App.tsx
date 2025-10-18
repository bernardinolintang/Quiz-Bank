import React from 'react'
import { Routes, Route } from 'react-router-dom'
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
import Upload from './pages/Upload'
import Contributions from './pages/Contributions'

export default function App(){
  const Layout = ({children}:{children:React.ReactNode}) => (
    <div className="min-h-screen flex">
      <Sidebar />
      <div className="flex-1">
        <Navbar />
        <div className="p-4">{children}</div>
      </div>
    </div>
  )
  return (
    <Routes>
      <Route path="/login" element={<Login/>} />
      <Route path="/" element={<ProtectedRoute><Layout><Dashboard/></Layout></ProtectedRoute>} />
      <Route path="/dashboard" element={<ProtectedRoute><Layout><Dashboard/></Layout></ProtectedRoute>} />
      <Route path="/questions" element={<ProtectedRoute><Layout><Questions/></Layout></ProtectedRoute>} />
      <Route path="/questions/:id" element={<ProtectedRoute><Layout><QuestionDetails/></Layout></ProtectedRoute>} />
      <Route path="/assemblies" element={<ProtectedRoute><Layout><Assemblies/></Layout></ProtectedRoute>} />
      <Route path="/performance" element={<ProtectedRoute><Layout><Performance/></Layout></ProtectedRoute>} />
      <Route path="/profile" element={<ProtectedRoute><Layout><Profile/></Layout></ProtectedRoute>} />
      <Route path="/contributions" element={<ProtectedRoute><Layout><Contributions/></Layout></ProtectedRoute>} />
    </Routes>
  )
}
