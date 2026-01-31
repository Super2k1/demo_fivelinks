# DocAssure Frontend - Modern Document Processing UI

A modern, responsive React-based frontend for document processing, OCR, and compliance verification with JWT authentication.

## 🎯 Features

- **JWT Authentication**: Secure login with email/password credentials
- **Document Upload**: Upload documents with drag-and-drop support
- **Real-time Tracking**: Monitor document processing status in real-time
- **Processing Timeline**: Visual timeline showing OCR, AI analysis, and review stages
- **AI Analysis Reports**: View detailed compliance scores and recommendations
- **Compliance Rules Viewer**: Display insurance policy rules and requirements
- **Reviewer Dashboard**: Dedicated review interface for approvers
- **Responsive Design**: Beautiful, modern UI that works on all devices
- **Role-Based Access**: Different features for clients, reviewers, and admins

## 📋 Requirements

- Node.js 16+ 
- npm or yarn
- Backend API running on `http://localhost:8000`

## 🚀 Quick Start

### Installation

```bash
cd frontend
npm install
```

### Development

```bash
npm run dev
```

The application will start on `http://localhost:3000`

### Production Build

```bash
npm run build
npm run preview
```

## 📁 Project Structure

```
frontend/
├── src/
│   ├── pages/              # Page components
│   │   ├── LoginPage.jsx
│   │   ├── DashboardPage.jsx
│   │   ├── DocumentTrackingPage.jsx
│   │   ├── DocumentUploadPage.jsx
│   │   └── ReviewerQueuePage.jsx
│   ├── components/         # Reusable components
│   │   ├── Navbar.jsx
│   │   ├── PrivateRoute.jsx
│   │   └── DocumentStats.jsx
│   ├── services/           # API services
│   │   ├── api.js         # Axios configuration
│   │   └── index.js       # API endpoints
│   ├── stores/             # State management (Zustand)
│   │   └── index.js
│   ├── hooks/              # Custom React hooks
│   │   └── useLocalStorage.js
│   ├── utils/              # Utility functions
│   │   └── helpers.js
│   ├── styles/             # CSS files
│   │   └── global.css
│   ├── App.jsx            # Main app component
│   └── main.jsx           # Entry point
├── index.html
├── vite.config.js
├── tailwind.config.js
├── package.json
└── README.md
```

## 🔐 Authentication

### Login Flow

1. User enters email and password
2. Backend validates credentials and returns JWT tokens
3. Tokens stored in localStorage
4. Token included in all API requests via Authorization header
5. Automatic token refresh on 401 response

### Default Test Credentials

```
Email: client@example.com
Password: password123
```

## 📄 Pages Overview

### Login Page
- Modern, secure login form
- Email/password validation
- Error handling and feedback
- Demo credentials display

### Dashboard
- Welcome message with user info
- Stats cards (total, approved, pending, non-compliant)
- Quick action buttons
- Recent documents list

### Document Tracking
- List all submitted documents
- Filter by status (pending, approved, etc.)
- Expandable document details
- Processing timeline visualization
- AI analysis reports
- Compliance rules display

### Document Upload
- Drag-and-drop file upload
- Supported formats: PDF, JPEG, PNG, TIFF
- File size validation (max 10MB)
- Policy selection
- Processing steps information
- Real-time upload feedback

### Reviewer Queue
- List documents pending human review
- AI analysis summary
- Approve/Reject decision buttons
- Feedback textarea
- Automatic queue refresh after decision

## 🎨 UI Components

### DocumentStats
Displays statistics with icon, label, and value in a colored card.

### ProcessingTimeline
Shows the progression of document through processing stages.

### AIReportViewer
Displays AI analysis results including:
- Compliance score with progress bar
- Issues found
- Recommendations

### ComplianceRules
Shows insurance policy requirements and rules.

## 🔌 API Integration

### Authentication Endpoints
```
POST /api/auth/login/         - Login
POST /api/auth/refresh/       - Refresh token
```

### Document Endpoints
```
GET  /api/documents/{matricule}/          - Get documents by matricule
POST /api/documents/upload-with-ocr/      - Upload document
GET  /api/documents/{id}/ocr-status/      - Get OCR status
GET  /api/documents/{id}/text-preview/    - Get extracted text
GET  /api/reviewer-queue/                 - Get documents for review
POST /api/reviewer-decision/{id}/         - Submit review decision
```

## 🎯 State Management

Uses **Zustand** for lightweight state management:

```javascript
// Auth store
useAuthStore()
  .user              - Current user info
  .isAuthenticated   - Auth status
  .setUser()         - Update user
  .logout()          - Clear user

// Document store
useDocumentStore()
  .documents         - List of documents
  .currentDocument   - Selected document
  .setDocuments()    - Update list
  .addDocument()     - Add new document
  .updateDocument()  - Update document
```

## 🔒 Security Features

- **JWT Authentication**: Secure token-based auth
- **Token Refresh**: Automatic token refresh on expiration
- **Protected Routes**: Private route components for authenticated pages
- **CORS Support**: Configured for cross-origin requests
- **Secure Storage**: Tokens in localStorage with XSS protection

## 🎨 Styling

- **Tailwind CSS**: Utility-first CSS framework
- **Custom Theme**: Primary colors, badges, buttons, cards
- **Responsive Design**: Mobile-first approach
- **Animations**: Smooth transitions and keyframe animations

## 📦 Dependencies

```json
{
  "react": "^18.2.0",
  "react-dom": "^18.2.0",
  "react-router-dom": "^6.20.0",
  "axios": "^1.6.0",
  "zustand": "^4.4.0",
  "lucide-react": "^0.292.0",
  "framer-motion": "^10.16.0",
  "react-hot-toast": "^2.4.1",
  "date-fns": "^2.30.0",
  "recharts": "^2.10.0",
  "tailwindcss": "^3.3.0"
}
```

## 🛠️ Development

### Available Scripts

```bash
npm run dev      # Start development server
npm run build    # Build for production
npm run preview  # Preview production build
```

### Environment Configuration

Create a `.env` file if needed:

```env
VITE_API_BASE_URL=http://localhost:8000
```

## 🚨 Error Handling

- **API Errors**: Toast notifications for user feedback
- **Network Issues**: Automatic retry with token refresh
- **Validation**: Client-side form validation
- **Loading States**: Spinners during async operations

## 📱 Responsive Breakpoints

- Mobile: 320px - 640px
- Tablet: 641px - 1024px
- Desktop: 1025px+

## 🔄 File Upload Validation

- **Size**: Maximum 10MB
- **Types**: PDF, JPEG, PNG, TIFF
- **Client-side validation**: Before submission
- **Server-side validation**: On backend

## 📊 Document Status Flows

```
1. Pending
   ↓
2. OCR Processing
   ↓
3. AI Analysis
   ↓
4. Final Review
   ├→ Approved ✓
   ├→ Non-Compliant ✗
   └→ Human Review (requires reviewer decision)
```

## 🐛 Troubleshooting

### CORS Issues
- Ensure backend has CORS enabled
- Check API base URL in axios config

### Authentication Errors
- Clear localStorage and login again
- Verify credentials with backend
- Check token expiration

### Upload Failures
- Check file size (max 10MB)
- Verify file format (PDF, JPEG, PNG, TIFF)
- Ensure backend is running

### Page Not Loading
- Check API connectivity
- Verify token in localStorage
- Check browser console for errors

## 📖 Documentation

For more details on specific components and features, check the inline comments in the source files.

## 🤝 Contributing

1. Create a new branch
2. Make your changes
3. Test thoroughly
4. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues or questions, contact the development team or create an issue in the repository.

---

**Built with ❤️ using React, Tailwind CSS, and Zustand**
