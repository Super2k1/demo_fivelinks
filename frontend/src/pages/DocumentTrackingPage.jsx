import { useEffect, useState } from 'react'
import { useAuthStore } from '@/stores'
import { documentService } from '@/services'
import {
  FileText,
  CheckCircle,
  AlertCircle,
  Clock,
  Eye,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { formatDate } from '@/utils/helpers'

const DocumentTrackingPage = () => {
  const { user } = useAuthStore()
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [expandedDoc, setExpandedDoc] = useState(null)
  const [filterStatus, setFilterStatus] = useState('all')

  const fetchDocuments = async () => {
    try {
      const response = await documentService.getMyDocuments()
      setDocuments(response.data)
    } catch (error) {
      console.error('Failed to fetch documents:', error)
      toast.error('Failed to load documents')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocuments()
  }, [user])

  // Auto-refresh documents every 5 seconds to show real-time updates
  useEffect(() => {
    const interval = setInterval(fetchDocuments, 5000)
    return () => clearInterval(interval)
  }, [])

  const filteredDocuments = filterStatus === 'all'
    ? documents
    : filterStatus === 'pending'
    ? documents.filter((doc) => doc.status === 'pending' || doc.status === 'requires_manual_review')
    : documents.filter((doc) => doc.status === filterStatus)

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
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Document Tracking</h1>
          <p className="text-gray-600">Monitor the status and processing of your submitted documents with Human Review</p>
        </div>
        <button
          onClick={fetchDocuments}
          className="btn-primary flex items-center space-x-2"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          <span>Refresh</span>
        </button>
      </div>

      {/* Filter Buttons */}
      <div className="flex flex-wrap gap-2 mb-8">
        {[
          { label: 'All', value: 'all' },
          { label: 'Pending', value: 'pending' },
          { label: 'Approved', value: 'approved' },
          { label: 'Non-Compliant', value: 'non_compliant' },
        ].map((filter) => (
          <button
            key={filter.value}
            onClick={() => setFilterStatus(filter.value)}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${
              filterStatus === filter.value
                ? 'bg-primary-600 text-white'
                : 'bg-white text-gray-700 hover:bg-gray-100 border border-gray-200'
            }`}
          >
            {filter.label}
          </button>
        ))}
      </div>

      {/* Documents List */}
      {filteredDocuments.length === 0 ? (
        <div className="card text-center py-12">
          <FileText className="mx-auto text-gray-400 mb-4" size={48} />
          <p className="text-gray-600 text-lg">No documents found</p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredDocuments.map((doc) => (
            <DocumentCard
              key={`${doc.id}-${doc.status}`}
              document={doc}
              isExpanded={expandedDoc === doc.id}
              onToggle={() => setExpandedDoc(expandedDoc === doc.id ? null : doc.id)}
              onDocumentUpdate={() => fetchDocuments()}
            />
          ))}
        </div>
      )}
    </div>
  )
}

const DocumentCard = ({ document, isExpanded, onToggle, onDocumentUpdate }) => {
  const [ocrStatus, setOcrStatus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [approving, setApproving] = useState(false)

  const statusConfig = {
    pending: { icon: Clock, color: 'text-yellow-600', bg: 'bg-yellow-100', label: 'Pending' },
    requires_manual_review: { icon: Clock, color: 'text-orange-600', bg: 'bg-orange-100', label: 'Awaiting Review' },
    approved: { icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-100', label: 'Approved' },
    non_compliant: {
      icon: AlertCircle,
      color: 'text-red-600',
      bg: 'bg-red-100',
      label: 'Non-Compliant',
    },
    human_review: { icon: Eye, color: 'text-blue-600', bg: 'bg-blue-100', label: 'Human Review' },
  }

  const config = statusConfig[document.status] || statusConfig.pending

  const handleViewDetails = async () => {
    if (isExpanded) {
      onToggle()
      return
    }

    setLoading(true)
    try {
      // Fetch workflow data to get agent results
      const workflowResponse = await documentService.getWorkflowStatus(document.id)
      
      // Merge workflow data into document's ai_report
      if (workflowResponse.data && workflowResponse.data.summary) {
        document.ai_report = document.ai_report || {}
        document.ai_report.summary = workflowResponse.data.summary
        document.ai_report.workflow_completed_at = workflowResponse.data.completed_at
        document.ai_report.overall_confidence = workflowResponse.data.overall_confidence
      }
      
      setOcrStatus(workflowResponse.data)
      onToggle()
    } catch (error) {
      console.error('Failed to fetch workflow status:', error)
      // Don't show error toast if workflow doesn't exist yet - just expand anyway
      onToggle()
    } finally {
      setLoading(false)
    }
  }

  const handleApprove = async (approved) => {
    // Check if document has fraud/risk flags - prevent approval of suspicious documents
    if (approved && (document.ai_report?.fraud_detection?.is_suspicious || 
        document.ai_report?.fraud_detection?.risk_level === 'medium' || 
        document.ai_report?.fraud_detection?.risk_level === 'high')) {
      
      toast.error('⛔ Cannot approve document with fraud/risk flags. Document requires manual investigation.')
      return
    }
    
    setApproving(true)
    try {
      const decision = approved ? 'approve' : 'reject'
      console.log('Submitting decision:', { documentId: document.id, decision })
      
      const response = await documentService.submitReviewerDecision(document.id, decision, '')
      
      console.log('Decision response:', response.data)
      
      if (response.data) {
        document.status = response.data.status
        document.human_approved = response.data.human_approved
        document.reviewed_at = response.data.reviewed_at
        document.reviewed_by = { email: response.data.reviewed_by }
      } else {
        document.status = approved ? 'approved' : 'non_compliant'
      }
      
      if (onDocumentUpdate) {
        onDocumentUpdate(document.id)
      }
      
      toast.success(`Document ${approved ? 'approved' : 'rejected'} successfully`)
      setApproving(false)
    } catch (error) {
      console.error('Failed to submit decision:', error)
      console.error('Error response:', error.response?.data)
      const errorMsg = error.response?.data?.error || error.response?.data?.detail || 'Failed to submit decision'
      toast.error(errorMsg)
      setApproving(false)
    }
  }

  const StatusIcon = config.icon

  return (
    <div className="card hover:shadow-lg transition-shadow">
      <div
        className="flex items-start justify-between cursor-pointer py-4"
        onClick={handleViewDetails}
      >
        <div className="flex items-start space-x-4 flex-1">
          <div className={`p-3 rounded-lg ${config.bg}`}>
            <StatusIcon className={config.color} size={24} />
          </div>
          <div className="flex-1">
            <div className="flex items-center space-x-3 mb-2">
              <h3 className="text-lg font-semibold text-gray-900">{document.matricule}</h3>
              <span className={`badge-status ${config.label === 'Approved' ? 'badge-success' : config.label === 'Pending' ? 'badge-info' : 'badge-danger'}`}>
                {config.label}
              </span>
            </div>
            {(document.ai_report?.client_name || document.ai_report?.policyholder_name) && 
              document.ai_report.client_name !== 'DETAILS' && 
              document.ai_report.client_name !== 'INFORMATION' && 
              document.ai_report.client_name !== 'INFORMATION Name' && (
              <p className="text-sm text-purple-700 font-medium mb-1">📋 {document.ai_report.client_name || document.ai_report.policyholder_name}</p>
            )}
            <p className="text-sm text-gray-600 mb-2">{document.file.split('/').pop()}</p>
            <p className="text-xs text-gray-500">
              Submitted on {document.created_at ? formatDate(document.created_at) : 'Pending Upload'}
            </p>
          </div>
        </div>
        <button className="p-2 hover:bg-gray-100 rounded-lg transition-colors">
          {isExpanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
        </button>
      </div>

      {/* Expanded Details */}
      {isExpanded && (
        <div className="mt-4 pt-4 border-t border-gray-200 animate-slideIn">
          {loading ? (
            <div className="flex items-center justify-center py-6">
              <div className="spinner"></div>
            </div>
          ) : (
            <>              {/* Fraud Detection Warning */}
              {(document.ai_report?.fraud_detection?.is_suspicious || document.ai_report?.fraud_detection?.risk_level === 'medium' || document.ai_report?.fraud_detection?.risk_level === 'high') && (
                <div className={`mb-4 p-4 rounded-lg border-2 ${
                  document.ai_report.fraud_detection.risk_level === 'high' 
                    ? 'bg-red-50 border-red-300' 
                    : document.ai_report.fraud_detection.risk_level === 'medium'
                    ? 'bg-yellow-50 border-yellow-300'
                    : 'bg-blue-50 border-blue-300'
                }`}>
                  <div className="flex items-start space-x-3">
                    <AlertCircle 
                      size={24} 
                      className={document.ai_report.fraud_detection.risk_level === 'high' ? 'text-red-600' : 'text-yellow-600'}
                    />
                    <div className="flex-1">
                      <h4 className={`font-semibold mb-2 ${
                        document.ai_report.fraud_detection.risk_level === 'high' 
                          ? 'text-red-900' 
                          : 'text-yellow-900'
                      }`}>
                        🚨 Fraud Detection Alert - {document.ai_report.fraud_detection.risk_level.toUpperCase()} Risk
                      </h4>
                      
                      {document.ai_report.fraud_detection.danger_flags?.length > 0 && (
                        <div className="mb-3">
                          <p className="text-sm font-medium text-gray-700 mb-2">Dangerous Content Detected:</p>
                          <ul className="space-y-1">
                            {document.ai_report.fraud_detection.danger_flags.map((flag, idx) => (
                              <li key={idx} className="text-sm text-gray-600">
                                • <span className="font-mono text-red-700">{flag}</span>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      
                      {document.ai_report.fraud_detection.fraud_indicators?.length > 0 && (
                        <div className="mb-3">
                          <p className="text-sm font-medium text-gray-700 mb-2">Fraud Indicators:</p>
                          <ul className="space-y-1">
                            {document.ai_report.fraud_detection.fraud_indicators.map((indicator, idx) => (
                              <li key={idx} className="text-sm text-gray-600">
                                • {typeof indicator === 'string' ? indicator : indicator.type}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      
                      <div className="mt-3 pt-3 border-t border-gray-200">
                        <p className="text-xs text-gray-600">
                          <strong>Manipulation Score:</strong> {document.ai_report.fraud_detection.manipulation_score}/100
                        </p>
                        {document.ai_report.fraud_detection.recommendations?.length > 0 && (
                          <div className="mt-2">
                            <p className="text-xs font-medium text-gray-700 mb-1">Recommendations:</p>
                            <ul className="space-y-1">
                              {document.ai_report.fraud_detection.recommendations.map((rec, idx) => (
                                <li key={idx} className="text-xs text-gray-600">→ {rec}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )}
              {/* Processing Timeline */}
              <ProcessingTimeline
                status={document.status}
                aiReport={document.ai_report}
                updatedAt={document.updated_at}
              />

              {/* AI Report */}
              {document.ai_report && (
                <div className="mt-6">
                  <h4 className="font-semibold text-gray-900 mb-4">AI Analysis Report</h4>
                  <AIReportViewer report={document.ai_report} />
                </div>
              )}

              {/* Compliance Rules */}
              <div className="mt-6">
                <h4 className="font-semibold text-gray-900 mb-4">Compliance Rules</h4>
                <ComplianceRules policy={document.policy} />
              </div>

              {/* Human Approval Section */}
              <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-200">
                <h4 className="font-semibold text-gray-900 mb-4 flex items-center space-x-2">
                  <CheckCircle size={20} className="text-blue-600" />
                  <span>Human Approval</span>
                </h4>
                <p className="text-sm text-gray-600 mb-4">
                  Review the AI analysis and make your approval decision for this document.
                </p>
                
                <div className="space-y-3">
                  <label className="flex items-center space-x-3 cursor-pointer p-3 rounded-lg hover:bg-green-100 transition-colors">
                    <input
                      type="radio"
                      name="approval"
                      value="approve"
                      checked={document.status === 'approved'}
                      onClick={() => !approving && document.status !== 'approved' && handleApprove(true)}
                      disabled={approving || document.status === 'approved' || document.ai_report?.fraud_detection?.is_suspicious || document.ai_report?.fraud_detection?.risk_level === 'medium' || document.ai_report?.fraud_detection?.risk_level === 'high'}
                      className="w-4 h-4 text-green-600 cursor-pointer disabled:opacity-50"
                    />
                    <div>
                      <p className="font-medium text-gray-900">Approve Document</p>
                      <p className="text-xs text-gray-600">
                        {(document.ai_report?.fraud_detection?.is_suspicious || 
                          document.ai_report?.fraud_detection?.risk_level === 'medium' || 
                          document.ai_report?.fraud_detection?.risk_level === 'high') 
                          ? '❌ Disabled: Document has fraud/risk flags'
                          : 'Document meets all compliance requirements'}
                      </p>
                    </div>
                  </label>

                  <label className="flex items-center space-x-3 cursor-pointer p-3 rounded-lg hover:bg-red-100 transition-colors">
                    <input
                      type="radio"
                      name="approval"
                      value="reject"
                      checked={document.status === 'non_compliant'}
                      onClick={() => !approving && document.status !== 'non_compliant' && handleApprove(false)}
                      disabled={approving || document.status === 'non_compliant'}
                      className="w-4 h-4 text-red-600 cursor-pointer"
                    />
                    <div>
                      <p className="font-medium text-gray-900">Reject Document</p>
                      <p className="text-xs text-gray-600">Document does not meet compliance requirements</p>
                    </div>
                  </label>
                </div>

                {approving && (
                  <div className="mt-4 flex items-center space-x-2 text-blue-600">
                    <div className="spinner" style={{width: '16px', height: '16px'}}></div>
                    <p className="text-sm">Submitting decision...</p>
                  </div>
                )}

                {/* WARNING: Document approved but has fraud flags */}
                {document.status === 'approved' && 
                 (document.ai_report?.fraud_detection?.is_suspicious || 
                  document.ai_report?.fraud_detection?.risk_level === 'medium' || 
                  document.ai_report?.fraud_detection?.risk_level === 'high') && (
                  <div className="mt-4 p-4 rounded-lg bg-red-50 border-2 border-red-400">
                    <div className="flex items-start space-x-3">
                      <AlertCircle size={24} className="text-red-600 flex-shrink-0 mt-1" />
                      <div className="flex-1">
                        <h4 className="font-semibold text-red-900 mb-2">
                          ⚠️ CRITICAL: Fraud Detected on Approved Document
                        </h4>
                        <p className="text-sm text-red-800 mb-3">
                          This document was previously approved, but now shows fraud/risk indicators. 
                          Immediate action required!
                        </p>
                        <div className="bg-red-100 p-3 rounded mb-3 text-sm text-red-900">
                          <p className="font-medium mb-2">Risk Level: <span className="text-red-700">{document.ai_report?.fraud_detection?.risk_level?.toUpperCase()}</span></p>
                          <p>Fraud Score: {document.ai_report?.fraud_detection?.manipulation_score || 0}/100</p>
                        </div>
                        <p className="text-xs text-red-700 font-medium">
                          ⚠️ Recommendation: Review and potentially revoke approval. Contact compliance team.
                        </p>
                      </div>
                    </div>
                  </div>
                )}

                {(document.status === 'approved' || document.status === 'non_compliant') && 
                 !(document.ai_report?.fraud_detection?.is_suspicious || 
                   document.ai_report?.fraud_detection?.risk_level === 'medium' || 
                   document.ai_report?.fraud_detection?.risk_level === 'high') && (
                  <div className={`mt-4 p-3 rounded-lg text-sm font-medium ${
                    document.status === 'approved' 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-red-100 text-red-800'
                  }`}>
                    ✓ Decision recorded: {document.status === 'approved' ? 'Approved' : 'Rejected'}
                    {document.reviewed_at && (
                      <p className="text-xs mt-2 opacity-90">
                        Reviewed on {new Date(document.reviewed_at).toLocaleString()}
                      </p>
                    )}
                    {document.reviewed_by && (
                      <p className="text-xs mt-1 opacity-90">
                        By: {document.reviewed_by.email || document.reviewed_by}
                      </p>
                    )}
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}

const ProcessingTimeline = ({ status, aiReport, updatedAt }) => {
  // Check if workflow has completed by looking at aiReport
  let hasWorkflowData = false
  let workflowSummary = null

  if (aiReport && typeof aiReport === 'object') {
    if (typeof aiReport.summary === 'string') {
      try {
        workflowSummary = JSON.parse(aiReport.summary)
        hasWorkflowData = !!workflowSummary
      } catch (e) {
        hasWorkflowData = false
      }
    } else if (typeof aiReport.summary === 'object') {
      workflowSummary = aiReport.summary
      hasWorkflowData = !!workflowSummary
    }
  }

  const timeline = [
    { label: 'Document Submitted', status: 'completed', timestamp: '' },
    {
      label: 'OCR Processing',
      status: ['pending', 'approved', 'non_compliant', 'human_review'].includes(status) || hasWorkflowData
        ? 'completed'
        : 'pending',
      timestamp: '',
    },
    {
      label: 'AI Analysis',
      status: hasWorkflowData ? 'completed' : 'pending',
      timestamp: '',
    },
    {
      label: 'Final Review',
      status: hasWorkflowData && workflowSummary?.decision ? 'completed' : 'pending',
      timestamp: '',
    },
  ]

  return (
    <div className="space-y-4">
      {timeline.map((step, index) => (
        <div key={index} className="flex items-start space-x-4">
          <div
            className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center font-semibold text-sm ${
              step.status === 'completed'
                ? 'bg-green-100 text-green-600'
                : 'bg-gray-200 text-gray-600'
            }`}
          >
            {step.status === 'completed' ? '✓' : index + 1}
          </div>
          <div className="flex-1 pt-1">
            <p className="font-medium text-gray-900">{step.label}</p>
            {step.status === 'completed' && (
              <p className="text-xs text-gray-500 mt-1">Completed</p>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

const AIReportViewer = ({ report }) => {
  // Check if this is a workflow summary (new format)
  let workflowSummary = null
  let displayData = report

  if (report && typeof report === 'object') {
    // Try to parse summary if it's a string
    if (typeof report.summary === 'string') {
      try {
        workflowSummary = JSON.parse(report.summary)
      } catch (e) {
        workflowSummary = null
      }
    } else if (typeof report.summary === 'object') {
      workflowSummary = report.summary
    }
  }

  // Extract data from workflow summary if available
  if (workflowSummary) {
    // Extract insurance company from extracted data
    const extractedData = workflowSummary.extraction?.toon?.data || {}
    const insuranceCompany = extractedData.insurance_company
    const policyDetails = extractedData.policy_details || {}
    const insuredInfo = extractedData.insured_information || {}
    const vehicleInfo = extractedData.vehicle_information
    const coverageTypes = extractedData.coverage_types || {}
    
    return (
      <div className="space-y-6">
        {/* Document Header - Insurance Company */}
        {insuranceCompany && (
          <div className="bg-gradient-to-r from-blue-600 to-blue-700 rounded-lg p-6 text-white shadow-lg">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-semibold opacity-90 mb-1">Insurance Provider</p>
                <h3 className="text-3xl font-bold">{insuranceCompany}</h3>
              </div>
              <div className="text-4xl opacity-20">🛡️</div>
            </div>
          </div>
        )}
        
        {/* Insured Information Card */}
        {(insuredInfo.insured_name || report?.client_name || insuranceCompany || document.matricule) && (
          <div className="bg-purple-50 rounded-lg p-4 border border-purple-200">
            <div className="flex items-center justify-between mb-3">
              <h5 className="font-semibold text-gray-900">Policyholder Information</h5>
              {document.matricule && document.matricule !== 'default' && (
                <span className="bg-purple-200 text-purple-900 text-xs font-mono font-semibold px-2 py-1 rounded">
                  🏷️ {document.matricule}
                </span>
              )}
            </div>
            <div className="space-y-2">
              {insuredInfo.insured_name && 
                insuredInfo.insured_name !== 'INFORMATION Name' && 
                insuredInfo.insured_name !== 'INFORMATION' && 
                insuredInfo.insured_name !== 'DETAILS' && (
                <p className="text-sm">
                  <span className="text-gray-600">Name:</span>
                  <span className="font-semibold text-gray-900 ml-2">{insuredInfo.insured_name}</span>
                </p>
              )}
              {(!insuredInfo.insured_name || 
                insuredInfo.insured_name === 'INFORMATION Name' || 
                insuredInfo.insured_name === 'INFORMATION' || 
                insuredInfo.insured_name === 'DETAILS') && 
                report?.client_name && 
                report.client_name !== 'DETAILS' && 
                report.client_name !== 'INFORMATION' && 
                report.client_name !== 'INFORMATION Name' && (
                <p className="text-sm">
                  <span className="text-gray-600">Policyholder:</span>
                  <span className="font-semibold text-gray-900 ml-2">{report.client_name}</span>
                </p>
              )}
              {(!insuredInfo.insured_name || 
                insuredInfo.insured_name === 'INFORMATION Name' || 
                insuredInfo.insured_name === 'INFORMATION' || 
                insuredInfo.insured_name === 'DETAILS') && 
                (!report?.client_name || 
                report.client_name === 'DETAILS' || 
                report.client_name === 'INFORMATION' || 
                report.client_name === 'INFORMATION Name') && (
                <p className="text-sm">
                  <span className="text-gray-600">Policyholder:</span>
                  <span className="font-semibold text-gray-900 ml-2 italic text-orange-600">Name not extracted</span>
                </p>
              )}
              {insuredInfo.insured_address && (
                <p className="text-sm">
                  <span className="text-gray-600">Address:</span>
                  <span className="text-gray-900 ml-2">{insuredInfo.insured_address}</span>
                </p>
              )}
            </div>
          </div>
        )}
        
        {/* Policy Details Card */}
        {Object.keys(policyDetails).length > 0 && (
          <div className="bg-amber-50 rounded-lg p-4 border border-amber-200">
            <h5 className="font-semibold text-gray-900 mb-3">Policy Details</h5>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {policyDetails.policy_number && (
                <div>
                  <p className="text-xs text-gray-600">Policy Number</p>
                  <p className="text-sm font-mono font-semibold text-gray-900">{policyDetails.policy_number}</p>
                </div>
              )}
              {policyDetails.policy_date && (
                <div>
                  <p className="text-xs text-gray-600">Policy Date</p>
                  <p className="text-sm font-semibold text-gray-900">{policyDetails.policy_date}</p>
                </div>
              )}
              {policyDetails.expiry_date && (
                <div>
                  <p className="text-xs text-gray-600">Expiry Date</p>
                  <p className="text-sm font-semibold text-gray-900">{policyDetails.expiry_date}</p>
                </div>
              )}
              {policyDetails.premium && (
                <div>
                  <p className="text-xs text-gray-600">Premium</p>
                  <p className="text-sm font-semibold text-green-700">${policyDetails.premium}</p>
                </div>
              )}
              {policyDetails.coverage_amount && (
                <div>
                  <p className="text-xs text-gray-600">Coverage Amount</p>
                  <p className="text-sm font-semibold text-blue-700">${policyDetails.coverage_amount}</p>
                </div>
              )}
            </div>
          </div>
        )}
        
        {/* Vehicle Information (if applicable) */}
        {vehicleInfo && (
          <div className="bg-indigo-50 rounded-lg p-4 border border-indigo-200">
            <h5 className="font-semibold text-gray-900 mb-3">Vehicle Information</h5>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {vehicleInfo.vehicle_year && vehicleInfo.vehicle_make && (
                <div>
                  <p className="text-xs text-gray-600">Vehicle</p>
                  <p className="text-sm font-semibold text-gray-900">
                    {vehicleInfo.vehicle_year} {vehicleInfo.vehicle_make}
                    {vehicleInfo.vehicle_model ? ` ${vehicleInfo.vehicle_model}` : ''}
                  </p>
                </div>
              )}
              {vehicleInfo.license_plate && (
                <div>
                  <p className="text-xs text-gray-600">License Plate</p>
                  <p className="text-sm font-mono font-semibold text-gray-900">{vehicleInfo.license_plate}</p>
                </div>
              )}
              {vehicleInfo.vin && (
                <div>
                  <p className="text-xs text-gray-600">VIN</p>
                  <p className="text-sm font-mono font-semibold text-gray-900">{vehicleInfo.vin.substring(0, 10)}...</p>
                </div>
              )}
            </div>
          </div>
        )}
        
        {/* Coverage Types */}
        {Object.keys(coverageTypes).length > 0 && (
          <div className="bg-green-50 rounded-lg p-4 border border-green-200">
            <h5 className="font-semibold text-gray-900 mb-3">Coverage Types</h5>
            <div className="flex flex-wrap gap-2">
              {Object.entries(coverageTypes).map(([type, included]) => (
                included && (
                  <span key={type} className="inline-block bg-green-200 text-green-800 px-3 py-1 rounded-full text-sm font-medium">
                    ✓ {type.replace(/_/g, ' ').toUpperCase()}
                  </span>
                )
              ))}
            </div>
          </div>
        )}
        
        {/* AI Analysis Results */}
        <div className="bg-blue-50 rounded-lg p-4">
          <h5 className="font-semibold text-gray-900 mb-3">AI Analysis Results</h5>
          
          {workflowSummary.extraction && workflowSummary.extraction.toon && (
            <div className="mb-4 pb-4 border-b border-blue-200">
              <p className="text-sm font-medium text-gray-700 mb-2">Extracted Data Summary</p>
              <div className="text-sm text-gray-600">
                <p>Total Fields Extracted: {workflowSummary.extraction.toon.field_count || 0}</p>
              </div>
            </div>
          )}

          {workflowSummary.validation && workflowSummary.validation.toon && (
            <div className="mb-4 pb-4 border-b border-blue-200">
              <p className="text-sm font-medium text-gray-700 mb-2">Validation Results</p>
              <div className="text-sm text-gray-600">
                <p>Status: <span className={workflowSummary.validation.toon.compl ? 'text-green-600 font-semibold' : 'text-red-600 font-semibold'}>
                  {workflowSummary.validation.toon.compl ? '✓ Compliant' : '✗ Non-Compliant'}
                </span></p>
                <p>Compliance Score: {(workflowSummary.validation.toon.c_score * 100).toFixed(1)}%</p>
              </div>
            </div>
          )}

          {workflowSummary.classification && workflowSummary.classification.toon && (
            <div>
              <p className="text-sm font-medium text-gray-700 mb-2">Classification</p>
              <div className="text-sm text-gray-600">
                <p>Document Type: <strong>{workflowSummary.classification.toon.dtype || 'Unknown'}</strong></p>
                <p>Confidence: {((workflowSummary.classification.toon.conf || 0) * 100).toFixed(1)}%</p>
                {workflowSummary.classification.toon.matched && (
                  <p className="text-xs mt-1">Matched: {workflowSummary.classification.toon.matched.join(', ')}</p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* AI Recommendation - NOT Final Decision (User Must Approve) */}
        {workflowSummary.decision && workflowSummary.decision.toon && (
          <div className={`rounded-lg p-4 ${
            (report?.fraud_detection?.is_suspicious || 
             report?.fraud_detection?.risk_level === 'medium' || 
             report?.fraud_detection?.risk_level === 'high')
              ? 'bg-red-50 border-2 border-red-400'
              : workflowSummary.decision.toon.dec === 'approved' ? 'bg-blue-50 border-2 border-blue-300' : 'bg-yellow-50 border-2 border-yellow-300'
          }`}>
            <h5 className="font-semibold text-gray-900 mb-3">
              💡 AI Recommendation
              <span className="text-xs font-normal text-gray-600 ml-2">(User approval required - NOT final decision)</span>
            </h5>
            
            {/* Show fraud warning if detected */}
            {(report?.fraud_detection?.is_suspicious || 
              report?.fraud_detection?.risk_level === 'medium' || 
              report?.fraud_detection?.risk_level === 'high') ? (
              <div className="space-y-2">
                <div className="flex items-start space-x-2">
                  <AlertCircle size={20} className="text-red-600 flex-shrink-0 mt-0.5" />
                  <div>
                    <p className="text-sm font-semibold text-red-900">
                      ⚠️ FRAUD DETECTED - MANUAL REVIEW REQUIRED
                    </p>
                    <p className="text-sm text-red-800 mt-1">
                      AI Recommendation: {workflowSummary.decision.toon.dec?.toUpperCase()}
                    </p>
                    <p className="text-sm text-red-800 mt-1">
                      Document Status: <span className="font-bold">PENDING - Awaiting User Decision</span>
                    </p>
                    <p className="text-sm text-red-700 mt-2">
                      Fraud Risk Level: <span className="font-semibold">{report?.fraud_detection?.risk_level?.toUpperCase()}</span>
                    </p>
                    <p className="text-xs text-red-600 mt-3">
                      ℹ️ Please review fraud details above. Click APPROVE to accept despite fraud, or REJECT to decline.
                    </p>
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-2">
                <p className="text-sm">
                  <strong>AI Recommendation:</strong> <span className={workflowSummary.decision.toon.dec === 'approved' ? 'text-green-600 font-semibold' : 'text-red-600 font-semibold'}>
                    {workflowSummary.decision.toon.dec?.toUpperCase() || 'PENDING'}
                  </span>
                </p>
                <p className="text-sm">
                  <strong>Confidence:</strong> {((workflowSummary.decision.toon.conf || 0) * 100).toFixed(1)}%
                </p>
                <p className="text-xs text-gray-600 mt-2 bg-blue-100 p-2 rounded">
                  ℹ️ This is an AI recommendation only. Document status remains PENDING until you manually click Approve or Reject below.
                </p>
                {workflowSummary.decision.toon.explain && (
                  <p className="text-sm text-gray-700 mt-2">{workflowSummary.decision.toon.explain}</p>
                )}
                {workflowSummary.decision.toon.rec && (
                  <p className="text-sm text-gray-600 italic mt-2">→ {workflowSummary.decision.toon.rec}</p>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    )
  }

  // Fallback for old format
  return (
    <div className="space-y-4">
      {report?.client_name && (
        <div className="bg-purple-50 rounded-lg p-4 border border-purple-200">
          <p className="text-sm font-medium text-gray-700 mb-2">Document Owner</p>
          <p className="text-lg font-bold text-purple-900">{report.client_name}</p>
        </div>
      )}
      
      <div className="bg-gray-50 rounded-lg p-4 space-y-3">
        {typeof report === 'object' ? (
          <>
            {report.compliance_score && (
              <div>
                <p className="text-sm font-medium text-gray-700">Compliance Score</p>
                <div className="w-full bg-gray-200 rounded-full h-2 mt-1">
                  <div
                    className="bg-green-600 h-2 rounded-full"
                    style={{ width: `${report.compliance_score}%` }}
                  ></div>
                </div>
                <p className="text-sm text-gray-600 mt-1">{report.compliance_score}%</p>
              </div>
            )}
            {report.issues && (
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">Issues Found</p>
                <ul className="space-y-1">
                  {(Array.isArray(report.issues) ? report.issues : [report.issues]).map(
                    (issue, idx) => (
                      <li key={idx} className="text-sm text-gray-600 flex items-start">
                        <span className="text-red-600 mr-2">•</span>
                        {typeof issue === 'string' ? issue : JSON.stringify(issue)}
                      </li>
                    )
                  )}
                </ul>
              </div>
            )}
            {report.recommendations && (
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">Recommendations</p>
                <ul className="space-y-1">
                  {(Array.isArray(report.recommendations)
                    ? report.recommendations
                    : [report.recommendations]
                  ).map((rec, idx) => (
                    <li key={idx} className="text-sm text-gray-600 flex items-start">
                      <span className="text-blue-600 mr-2">→</span>
                      {typeof rec === 'string' ? rec : JSON.stringify(rec)}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        ) : (
          <p className="text-sm text-gray-600">{JSON.stringify(report)}</p>
        )}
      </div>
    </div>
  )
}

const ComplianceRules = ({ policy }) => {
  if (!policy) {
    return <p className="text-sm text-gray-600">No policy information available</p>
  }

  return (
    <div className="bg-blue-50 rounded-lg p-4 space-y-2">
      <p className="text-sm text-gray-700">
        <strong>Policy:</strong> {policy.name || 'Standard Policy'}
      </p>
      {policy.rules && (
        <div>
          <p className="text-sm font-medium text-gray-700 mb-2">Requirements:</p>
          <ul className="space-y-1">
            {Object.entries(policy.rules).map(([key, value], idx) => (
              <li key={idx} className="text-sm text-gray-600 flex items-start">
                <span className="text-primary-600 mr-2">✓</span>
                <span>
                  <strong className="capitalize">{key.replace(/_/g, ' ')}:</strong> {String(value)}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export default DocumentTrackingPage
