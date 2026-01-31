import apiClient from './api'

export const authService = {
  login: (email, password) => {
    return apiClient.post('/auth/login/', { email, password })
  },

  logout: () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  },

  getCurrentUser: () => {
    const token = localStorage.getItem('access_token')
    if (!token) return null
    // Decode token to get user info (basic decoding)
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      return payload
    } catch (e) {
      return null
    }
  },
}

export const documentService = {
  // Get all documents for current user
  getMyDocuments: () => {
    return apiClient.get('/documents/my-documents/')
  },

  // Get documents by matricule (legacy)
  getDocumentsByMatricule: (matricule) => {
    return apiClient.get(`/documents/${matricule}/`)
  },

  // Upload document with OCR
  uploadDocumentWithOCR: (file, matricule, policyId) => {
    const formData = new FormData()
    formData.append('file', file)
    // Only append matricule if provided - backend will auto-generate if missing
    if (matricule) {
      formData.append('matricule', matricule)
    }
    formData.append('policy_id', policyId)
    return apiClient.post('/documents/upload-with-ocr/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  // Get OCR status
  getOCRStatus: (documentId) => {
    return apiClient.get(`/documents/${documentId}/ocr-status/`)
  },

  // Get text preview
  getTextPreview: (documentId) => {
    return apiClient.get(`/documents/${documentId}/text-preview/`)
  },

  // Get reviewer queue
  getReviewerQueue: () => {
    return apiClient.get('/reviewer-queue/')
  },

  // Submit reviewer decision
  submitReviewerDecision: (documentId, decision, feedback) => {
    return apiClient.post(`/reviewer-decision/${documentId}/`, {
      decision,
      feedback,
    })
  },

  // Initiate AI agent workflow
  initiateWorkflow: (documentId) => {
    return apiClient.post('/workflow/initiate/', { document_id: documentId })
  },

  // Get workflow status (with agent results)
  getWorkflowStatus: (documentId) => {
    return apiClient.get(`/workflow/status/${documentId}/`)
  },
}
