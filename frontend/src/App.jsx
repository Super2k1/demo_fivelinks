import { useEffect, useState } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { useAuthStore } from '@/stores'
import { authService } from '@/services'

// Pages
import LoginPage from '@/pages/LoginPage'
import DashboardPage from '@/pages/DashboardPage'
import DocumentTrackingPage from '@/pages/DocumentTrackingPage'
import DocumentUploadPage from '@/pages/DocumentUploadPage'
import ReviewerQueuePage from '@/pages/ReviewerQueuePage'

// Components
import PrivateRoute from '@/components/PrivateRoute'
import Navbar from '@/components/Navbar'

function App() {
  const { isAuthenticated, setUser, setLoading } = useAuthStore()
  const [appReady, setAppReady] = useState(false)

  useEffect(() => {
    // Check if user is already logged in
    const token = localStorage.getItem('access_token')
    if (token) {
      const user = authService.getCurrentUser()
      if (user) {
        setUser(user)
      }
    }
    setLoading(false)
    setAppReady(true)
  }, [setUser, setLoading])

  if (!appReady) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-gradient-to-br from-primary-50 to-primary-100">
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        {isAuthenticated && <Navbar />}
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/dashboard"
            element={
              <PrivateRoute>
                <DashboardPage />
              </PrivateRoute>
            }
          />
          <Route
            path="/documents"
            element={
              <PrivateRoute>
                <DocumentTrackingPage />
              </PrivateRoute>
            }
          />
          <Route
            path="/upload"
            element={
              <PrivateRoute>
                <DocumentUploadPage />
              </PrivateRoute>
            }
          />
          <Route
            path="/reviewer-queue"
            element={
              <PrivateRoute>
                <ReviewerQueuePage />
              </PrivateRoute>
            }
          />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
        </Routes>
        <Toaster position="top-right" />
      </div>
    </Router>
  )
}

export default App
