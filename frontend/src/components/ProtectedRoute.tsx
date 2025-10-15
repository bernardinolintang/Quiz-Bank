import React from 'react'
import { Navigate } from 'react-router-dom'
import useAuth from '../lib/useAuth'

export default function ProtectedRoute({ children }: { children: JSX.Element }){
  const token = useAuth(s=> s.token)
  if(!token){
    return <Navigate to="/login" replace />
  }
  return children
}
