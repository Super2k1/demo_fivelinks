from django.urls import path
from .views import DocumentByMatriculeView, ReviewerQueueView, ReviewerDecisionView, MyDocumentsView
from .upload_views import DocumentUploadOCRView, DocumentOCRStatusView, DocumentTextPreviewView

urlpatterns = [
    # New OCR endpoints (more specific patterns first!)
    path('documents/upload-with-ocr/', DocumentUploadOCRView.as_view(), name='upload-ocr'),
    path('documents/my-documents/', MyDocumentsView.as_view(), name='my-documents'),
    path('documents/<int:document_id>/ocr-status/', DocumentOCRStatusView.as_view(), name='ocr-status'),
    path('documents/<int:document_id>/text-preview/', DocumentTextPreviewView.as_view(), name='text-preview'),
    
    # Existing endpoints (less specific patterns after)
    path('documents/<str:matricule>/', DocumentByMatriculeView.as_view()),
    path('reviewer-queue/', ReviewerQueueView.as_view()),
    path('reviewer-decision/<int:document_id>/', ReviewerDecisionView.as_view()),
]
