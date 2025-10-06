import React from 'react'
import { Link } from 'react-router-dom'

export default function Sidebar(){
  return (
    <div className="w-64 bg-gray-50 border-r p-4">
      {/* Sidebar intentionally minimal; primary navigation is in the top Navbar */}
      <div className="text-sm text-gray-600">Menu</div>
    </div>
  )
}
