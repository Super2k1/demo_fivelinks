import { useEffect, useState } from 'react'
import { useAuthStore, useDocumentStore } from '@/stores'
import { documentService } from '@/services'
import { FileText, Upload, CheckCircle, AlertCircle, Clock } from 'lucide-react'
import toast from 'react-hot-toast'
import DocumentStats from '@/components/DocumentStats'

const DashboardPage = () => {
  const { user } = useAuthStore()
  const [stats, setStats] = useState({
    total: 0,
    approved: 0,
    pending: 0,
    non_compliant: 0,
  })
  const [recentDocuments, setRecentDocuments] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const response = await documentService.getMyDocuments()
        const documents = response.data

        // Calculate stats
        const newStats = {
          total: documents.length,
          approved: documents.filter((d) => d.status === 'approved').length,
          pending: documents.filter((d) => d.status === 'pending' || d.status === 'requires_manual_review').length,
          non_compliant: documents.filter((d) => d.status === 'non_compliant').length,
        }
        setStats(newStats)

        // Get recent documents (last 5)
        setRecentDocuments(documents.slice(0, 5))
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error)
        toast.error('Failed to load dashboard data')
      } finally {
        setLoading(false)
      }
    }

    fetchDashboardData()
  }, [user])

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <div className="container-main py-8">
      {/* Welcome Section */}
      <div className="mb-8">
        <h1 className="text-4xl font-bold text-gray-900 mb-2">
          Welcome back, <span className="text-gradient">{user?.email?.split('@')[0]}</span>
        </h1>
        <p className="text-gray-600">Track and manage your document submissions</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <DocumentStats
          icon={<FileText className="text-primary-600" size={24} />}
          label="Total Documents"
          value={stats.total}
          color="bg-blue-50"
        />
        <DocumentStats
          icon={<CheckCircle className="text-green-600" size={24} />}
          label="Approved"
          value={stats.approved}
          color="bg-green-50"
        />
        <DocumentStats
          icon={<Clock className="text-yellow-600" size={24} />}
          label="Pending"
          value={stats.pending}
          color="bg-yellow-50"
        />
        <DocumentStats
          icon={<AlertCircle className="text-red-600" size={24} />}
          label="Non-Compliant"
          value={stats.non_compliant}
          color="bg-red-50"
        />
      </div>

      {/* Quick Actions */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
        <a href="/upload" className="card-hover">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
              <Upload className="text-primary-600" size={24} />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">Upload Document</h3>
              <p className="text-sm text-gray-600">Submit a new document for processing</p>
            </div>
          </div>
        </a>
        <a href="/documents" className="card-hover">
          <div className="flex items-center space-x-4">
            <div className="w-12 h-12 bg-primary-100 rounded-lg flex items-center justify-center">
              <FileText className="text-primary-600" size={24} />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">Track Documents</h3>
              <p className="text-sm text-gray-600">View detailed status of your submissions</p>
            </div>
          </div>
        </a>
      </div>

      {/* Recent Documents */}
      <div className="card">
        <h2 className="text-xl font-bold text-gray-900 mb-6">Recent Documents</h2>
        {recentDocuments.length === 0 ? (
          <p className="text-gray-500 text-center py-8">No documents yet. Start by uploading one!</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Matricule</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">File</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Status</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-700">Date</th>
                </tr>
              </thead>
              <tbody>
                {recentDocuments.map((doc) => (
                  <tr key={doc.id} className="border-b border-gray-100 hover:bg-gray-50">
                    <td className="py-3 px-4 text-gray-900 font-medium">{doc.matricule}</td>
                    <td className="py-3 px-4 text-gray-600">{doc.file.split('/').pop()}</td>
                    <td className="py-3 px-4">
                      <span className={`badge-status ${getStatusBadgeClass(doc.status)}`}>
                        {doc.status.replace('_', ' ').toUpperCase()}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-gray-600">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

const getStatusBadgeClass = (status) => {
  switch (status) {
    case 'approved':
      return 'badge-success'
    case 'pending':
      return 'badge-info'
    case 'non_compliant':
      return 'badge-danger'
    case 'human_review':
      return 'badge-warning'
    default:
      return 'badge-info'
  }
}

export default DashboardPage
