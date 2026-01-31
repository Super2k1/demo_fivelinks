import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/stores'
import { documentService } from '@/services'
import { Upload, File, AlertCircle, CheckCircle, Loader } from 'lucide-react'
import toast from 'react-hot-toast'

const DocumentUploadPage = () => {
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const [file, setFile] = useState(null)
  const [policyId, setPolicyId] = useState('1')
  const [loading, setLoading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const handleFileChange = (e) => {
    const selectedFile = e.target.files?.[0]
    if (selectedFile) {
      // Validate file size (max 10MB)
      if (selectedFile.size > 10 * 1024 * 1024) {
        toast.error('File size must be less than 10MB')
        return
      }
      // Validate file type
      const validTypes = ['application/pdf', 'image/jpeg', 'image/png', 'image/tiff']
      if (!validTypes.includes(selectedFile.type)) {
        toast.error('Please upload a PDF, JPEG, PNG, or TIFF file')
        return
      }
      setFile(selectedFile)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) {
      toast.error('Please select a file')
      return
    }

    setLoading(true)
    try {
      // Step 1: Upload document with OCR
      const response = await documentService.uploadDocumentWithOCR(
        file,
        null, // Let backend auto-generate matricule
        policyId
      )

      toast.success('Document uploaded! Processing with AI agent...')

      // Step 2: Trigger AI workflow
      const documentId = response.data.document_id
      try {
        await documentService.initiateWorkflow(documentId)
        toast.success('Document processing started!')
      } catch (workflowError) {
        console.warn('Workflow trigger error:', workflowError)
        toast.info('Document uploaded. Workflow may process in background.')
      }

      // Redirect to tracking page after 2 seconds
      setTimeout(() => {
        navigate('/documents')
      }, 2000)
    } catch (error) {
      console.error('Upload failed:', error)
      toast.error(error.response?.data?.detail || 'Failed to upload document')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container-main py-8">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Upload Document</h1>
        <p className="text-gray-600">
          Submit your document for OCR processing and compliance verification
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Upload Form */}
        <div className="lg:col-span-2">
          <form onSubmit={handleSubmit} className="card space-y-6">
            {/* File Upload Area */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Document File *
              </label>
              <div className="relative">
                <input
                  type="file"
                  onChange={handleFileChange}
                  accept=".pdf,.jpg,.jpeg,.png,.tiff"
                  className="hidden"
                  id="file-upload"
                  disabled={loading}
                />
                <label
                  htmlFor="file-upload"
                  className={`flex flex-col items-center justify-center border-2 border-dashed rounded-lg p-8 cursor-pointer transition-colors ${
                    file
                      ? 'border-green-400 bg-green-50'
                      : 'border-gray-300 bg-gray-50 hover:bg-gray-100'
                  } ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}
                >
                  {file ? (
                    <>
                      <CheckCircle className="text-green-600 mb-2" size={32} />
                      <p className="font-medium text-gray-900">{file.name}</p>
                      <p className="text-sm text-gray-600">
                        {(file.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </>
                  ) : (
                    <>
                      <Upload className="text-gray-400 mb-2" size={32} />
                      <p className="font-medium text-gray-900">Click to upload or drag and drop</p>
                      <p className="text-sm text-gray-500">PDF, JPEG, PNG or TIFF (Max 10MB)</p>
                    </>
                  )}
                </label>
              </div>
              {file && (
                <button
                  type="button"
                  onClick={() => setFile(null)}
                  className="mt-2 text-sm text-red-600 hover:text-red-700"
                >
                  Clear selection
                </button>
              )}
            </div>

            {/* Policy Selection */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-3">
                Insurance Policy *
              </label>
              <select
                value={policyId}
                onChange={(e) => setPolicyId(e.target.value)}
                className="input-field"
              >
                <option value="1">Standard Policy</option>
                <option value="2">Premium Policy</option>
                <option value="3">Enterprise Policy</option>
              </select>
            </div>

            {/* Submit Button */}
            <button
              type="submit"
              disabled={!file || loading}
              className="w-full btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (
                <span className="flex items-center justify-center space-x-2">
                  <Loader className="animate-spin" size={20} />
                  <span>Processing...</span>
                </span>
              ) : (
                'Upload & Process Document'
              )}
            </button>
          </form>
        </div>

        {/* Info Panel */}
        <div className="space-y-6">
          {/* What Happens */}
          <div className="card bg-blue-50 border border-blue-200">
            <h3 className="font-semibold text-gray-900 mb-4">Processing Steps</h3>
            <ol className="space-y-3 text-sm text-gray-700">
              <li className="flex items-start space-x-3">
                <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">
                  1
                </span>
                <span>Document uploaded securely</span>
              </li>
              <li className="flex items-start space-x-3">
                <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">
                  2
                </span>
                <span>OCR text extraction performed</span>
              </li>
              <li className="flex items-start space-x-3">
                <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">
                  3
                </span>
                <span>AI analyzes compliance rules</span>
              </li>
              <li className="flex items-start space-x-3">
                <span className="flex-shrink-0 w-6 h-6 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">
                  4
                </span>
                <span>Human reviewer validates (if needed)</span>
              </li>
            </ol>
          </div>

          {/* Supported Formats */}
          <div className="card">
            <h3 className="font-semibold text-gray-900 mb-4">Supported Formats</h3>
            <ul className="space-y-2 text-sm text-gray-700">
              <li className="flex items-center space-x-2">
                <File size={16} className="text-primary-600" />
                <span>PDF Documents</span>
              </li>
              <li className="flex items-center space-x-2">
                <File size={16} className="text-primary-600" />
                <span>JPEG Images</span>
              </li>
              <li className="flex items-center space-x-2">
                <File size={16} className="text-primary-600" />
                <span>PNG Images</span>
              </li>
              <li className="flex items-center space-x-2">
                <File size={16} className="text-primary-600" />
                <span>TIFF Images</span>
              </li>
            </ul>
          </div>

          {/* Requirements */}
          <div className="card bg-amber-50 border border-amber-200">
            <h3 className="font-semibold text-gray-900 mb-3 flex items-center space-x-2">
              <AlertCircle size={18} className="text-amber-600" />
              <span>Requirements</span>
            </h3>
            <ul className="space-y-2 text-sm text-gray-700">
              <li>• Maximum file size: 10 MB</li>
              <li>• Clear, legible document</li>
              <li>• Proper color and contrast</li>
              <li>• Supported file formats only</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}

export default DocumentUploadPage
