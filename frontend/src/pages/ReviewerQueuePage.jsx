import { useState, useEffect } from 'react'
import { documentService } from '@/services'
import {
  AlertCircle,
  CheckCircle,
  Clock,
  MessageSquare,
  Send,
  Eye,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { formatDate } from '@/utils/helpers'

const ReviewerQueuePage = () => {
  const [queue, setQueue] = useState([])
  const [loading, setLoading] = useState(true)
  const [activeDocId, setActiveDocId] = useState(null)

  useEffect(() => {
    fetchQueue()
  }, [])

  const fetchQueue = async () => {
    try {
      const response = await documentService.getReviewerQueue()
      setQueue(response.data)
    } catch (error) {
      console.error('Failed to fetch queue:', error)
      toast.error('Failed to load review queue')
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="spinner"></div>
      </div>
    )
  }

  return (
    <div className="container-main py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Review Queue</h1>
        <p className="text-gray-600">Review and approve documents pending human validation</p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="card">
          <div className="flex items-center space-x-4">
            <Clock className="text-yellow-600" size={32} />
            <div>
              <p className="text-gray-600 text-sm">Pending Review</p>
              <p className="text-2xl font-bold text-gray-900">{queue.length}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Queue Items */}
      {queue.length === 0 ? (
        <div className="card text-center py-12">
          <CheckCircle className="mx-auto text-green-600 mb-4" size={48} />
          <p className="text-gray-600 text-lg">No documents pending review</p>
          <p className="text-gray-500 text-sm mt-2">All documents have been reviewed!</p>
        </div>
      ) : (
        <div className="space-y-4">
          {queue.map((doc) => (
            <ReviewDocumentCard
              key={doc.id}
              document={doc}
              isExpanded={activeDocId === doc.id}
              onToggle={() => setActiveDocId(activeDocId === doc.id ? null : doc.id)}
              onReviewSubmit={() => {
                fetchQueue()
                setActiveDocId(null)
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}

const ReviewDocumentCard = ({ document, isExpanded, onToggle, onReviewSubmit }) => {
  const [feedback, setFeedback] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [decision, setDecision] = useState('approved')

  const handleSubmit = async () => {
    if (!feedback.trim()) {
      toast.error('Please provide feedback')
      return
    }

    setSubmitting(true)
    try {
      await documentService.submitReviewerDecision(document.id, decision, feedback)
      toast.success(`Document ${decision}!`)
      onReviewSubmit()
    } catch (error) {
      console.error('Failed to submit decision:', error)
      toast.error('Failed to submit decision')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card hover:shadow-lg transition-shadow">
      {/* Header */}
      <div
        className="flex items-start justify-between cursor-pointer py-4"
        onClick={onToggle}
      >
        <div className="flex items-start space-x-4 flex-1">
          <div className="p-3 rounded-lg bg-yellow-100">
            <Clock className="text-yellow-600" size={24} />
          </div>
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 mb-2">{document.matricule}</h3>
            <p className="text-sm text-gray-600 mb-2">{document.file.split('/').pop()}</p>
            <p className="text-xs text-gray-500">
              Submitted on {formatDate(document.created_at)}
            </p>
          </div>
        </div>
        <button className="p-2 hover:bg-gray-100 rounded-lg">
          {isExpanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
        </button>
      </div>

      {/* Expanded Content */}
      {isExpanded && (
        <div className="mt-6 pt-6 border-t border-gray-200 animate-slideIn">
          {/* AI Analysis Summary */}
          {document.ai_report && (
            <div className="mb-6">
              <h4 className="font-semibold text-gray-900 mb-4">AI Analysis Summary</h4>
              <div className="bg-gray-50 rounded-lg p-4 space-y-3">
                {document.ai_report.compliance_score && (
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <p className="text-sm font-medium text-gray-700">Compliance Score</p>
                      <span className="text-lg font-bold text-gray-900">
                        {document.ai_report.compliance_score}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-300 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${
                          document.ai_report.compliance_score >= 80
                            ? 'bg-green-600'
                            : document.ai_report.compliance_score >= 50
                              ? 'bg-yellow-600'
                              : 'bg-red-600'
                        }`}
                        style={{ width: `${document.ai_report.compliance_score}%` }}
                      ></div>
                    </div>
                  </div>
                )}

                {document.ai_report.issues && (
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-2 flex items-center">
                      <AlertCircle size={16} className="mr-2 text-red-600" />
                      Issues Found
                    </p>
                    <ul className="space-y-1 pl-6">
                      {(Array.isArray(document.ai_report.issues)
                        ? document.ai_report.issues
                        : [document.ai_report.issues]
                      ).map((issue, idx) => (
                        <li key={idx} className="text-sm text-gray-600">
                          • {typeof issue === 'string' ? issue : JSON.stringify(issue)}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {document.ai_report.recommendations && (
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-2">Recommendations</p>
                    <ul className="space-y-1 pl-6">
                      {(Array.isArray(document.ai_report.recommendations)
                        ? document.ai_report.recommendations
                        : [document.ai_report.recommendations]
                      ).map((rec, idx) => (
                        <li key={idx} className="text-sm text-gray-600">
                          → {typeof rec === 'string' ? rec : JSON.stringify(rec)}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Decision Form */}
          <div className="mb-6">
            <h4 className="font-semibold text-gray-900 mb-4">Your Decision</h4>
            <div className="space-y-4">
              {/* Decision Buttons */}
              <div className="flex gap-3">
                <button
                  type="button"
                  onClick={() => setDecision('approved')}
                  className={`flex-1 py-3 rounded-lg font-medium transition-colors flex items-center justify-center space-x-2 ${
                    decision === 'approved'
                      ? 'bg-green-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  <CheckCircle size={18} />
                  <span>Approve</span>
                </button>
                <button
                  type="button"
                  onClick={() => setDecision('non_compliant')}
                  className={`flex-1 py-3 rounded-lg font-medium transition-colors flex items-center justify-center space-x-2 ${
                    decision === 'non_compliant'
                      ? 'bg-red-600 text-white'
                      : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                  }`}
                >
                  <AlertCircle size={18} />
                  <span>Reject</span>
                </button>
              </div>

              {/* Feedback */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Review Feedback *
                </label>
                <textarea
                  value={feedback}
                  onChange={(e) => setFeedback(e.target.value)}
                  placeholder="Provide detailed feedback for this decision..."
                  className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500 resize-none"
                  rows="4"
                />
              </div>

              {/* Submit Button */}
              <button
                onClick={handleSubmit}
                disabled={submitting || !feedback.trim()}
                className="w-full bg-primary-600 hover:bg-primary-700 text-white font-medium py-2 px-4 rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
              >
                <Send size={18} />
                <span>{submitting ? 'Submitting...' : 'Submit Decision'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default ReviewerQueuePage
