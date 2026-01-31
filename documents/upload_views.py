"""
Document upload and OCR processing views.
Handles PDF and image uploads with automatic text extraction.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter
from django.utils import timezone
from documents.models import Document, InsurancePolicy
from ai.models import OCRData
from ai.ocr_engine import DocumentExtractor, OCREngine
from ai.serializers import DocumentAgentSerializer, OCRDataSerializer
import logging
import os
import random
import string

logger = logging.getLogger(__name__)


def generate_random_matricule():
    """
    Generate a random matricule (document ID) in format: MAT-XXXXXX
    Where X is a random alphanumeric character (uppercase)
    
    Examples: MAT-A9K2L7, MAT-P5Q8R3, etc.
    Ensures uniqueness by checking against existing matricules.
    """
    while True:
        # Generate random 6 character alphanumeric string
        random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        matricule = f'MAT-{random_suffix}'
        
        # Check if this matricule already exists
        if not Document.objects.filter(matricule=matricule).exists():
            return matricule


class DocumentUploadOCRView(APIView):
    """
    API endpoint for uploading documents (PDF/Image) with OCR processing.
    
    POST /api/documents/upload-with-ocr/
        Upload a document file and automatically extract text via OCR.
        Supports PDF, PNG, JPG, JPEG, BMP, TIFF formats.
        
    Request:
        - file: Document file (PDF or image) - REQUIRED
        - policy_id: Insurance policy ID - REQUIRED
        - matricule: Document reference number (optional - auto-generated if not provided)
    
    Response:
        {
            "document_id": <int>,
            "matricule": <string>,
            "status": "pending",
            "ocr": {
                "success": <boolean>,
                "confidence": <float 0-1>,
                "text_preview": <first 500 chars>,
                "page_count": <int>,
                "extraction_time": <float>,
                "warnings": [<list>],
                "ready_for_processing": <boolean>
            },
            "next_steps": <string>
        }
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        tags=['Documents'],
        summary='Upload Document with OCR Processing',
        description='''
        Upload a PDF or image document and automatically extract text.
        Extracts text from all pages/images and prepares document for agent workflow.
        
        Supported formats:
        - PDF (all pages processed)
        - PNG, JPG, JPEG, BMP, TIFF (single image)
        ''',
        parameters=[
            OpenApiParameter(
                name='file',
                location=OpenApiParameter.QUERY,
                description='Document file (PDF or image)',
                required=True,
            ),
            OpenApiParameter(
                name='matricule',
                location=OpenApiParameter.QUERY,
                description='Document reference number (auto-generated if not provided)',
                required=False,
            ),
            OpenApiParameter(
                name='policy_id',
                location=OpenApiParameter.QUERY,
                description='Insurance policy ID',
                required=True,
            ),
        ],
    )
    def post(self, request):
        """Handle document upload with OCR extraction"""
        
        # Validate required fields
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No file provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        matricule = request.data.get('matricule')
        policy_id = request.data.get('policy_id')
        
        # Auto-generate matricule if not provided
        if not matricule:
            matricule = generate_random_matricule()
        
        if not policy_id:
            return Response(
                {'error': 'policy_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Get or create policy
            policy = InsurancePolicy.objects.get(id=policy_id)
        except InsurancePolicy.DoesNotExist:
            return Response(
                {'error': f'Policy {policy_id} not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        uploaded_file = request.FILES['file']
        
        # Validate file extension
        file_ext = os.path.splitext(uploaded_file.name)[1].lower().lstrip('.')
        supported_formats = ['pdf', 'png', 'jpg', 'jpeg', 'bmp', 'tiff']
        
        if file_ext not in supported_formats:
            return Response(
                {'error': f'Unsupported file format: {file_ext}. Supported: {", ".join(supported_formats)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Create new document (don't update existing ones with same matricule)
            document = Document.objects.create(
                matricule=matricule,
                client=request.user,
                policy=policy,
                file=uploaded_file,
                status='pending',
                ai_report={
                    'upload_timestamp': timezone.now().isoformat(),
                    'original_filename': uploaded_file.name,
                }
            )
            created = True
            # Save the file
            file_path = document.file.path
            
            # Extract text from document
            extractor = DocumentExtractor()
            extraction_result = extractor.extract_document_data(file_path, document.id)
            
            # Check if extraction was successful
            if not extraction_result.get('is_valid', False):
                # OCR failed - still save document but mark as extraction_failed
                document.status = 'extraction_failed'
                document.ai_report.update({
                    'ocr_extraction': {
                        'success': False,
                        'confidence': extraction_result['metadata']['confidence'],
                        'page_count': extraction_result['metadata']['page_count'],
                        'text_length': 0,
                        'errors': extraction_result['metadata']['errors'],
                        'warnings': extraction_result['metadata']['warnings'],
                    },
                    'text': '',
                    'text_preview': 'OCR extraction failed - unable to process document',
                })
                document.save()
                
                return Response({
                    'document_id': document.id,
                    'matricule': document.matricule,
                    'status': document.status,
                    'created': created,
                    'ocr': {
                        'success': False,
                        'confidence': extraction_result['metadata']['confidence'],
                        'text_preview': '',
                        'page_count': extraction_result['metadata']['page_count'],
                        'extraction_time': extraction_result['metadata']['extraction_time'],
                        'errors': extraction_result['metadata']['errors'],
                        'warnings': extraction_result['metadata']['warnings'],
                        'ready_for_processing': False,
                    },
                    'next_steps': f"⚠ OCR extraction failed: {', '.join(extraction_result['metadata']['errors'][:2])}",
                }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
            
            # Create OCR data record
            ocr_data, _ = OCRData.objects.update_or_create(
                document=document,
                defaults={
                    'raw_text': extraction_result['raw_text'],
                    'toon_data': {
                        'metadata': extraction_result['metadata'],
                        'extraction_status': 'success' if extraction_result['is_valid'] else 'failed',
                    },
                    'ocr_confidence': extraction_result['metadata']['confidence'],
                    'total_tokens': len(extraction_result['raw_text']) // 4,  # Estimate
                }
            )
            
            # Extract fraud detection results
            fraud_detection = extraction_result.get('fraud_detection', {})
            
            # Update document with extracted text and fraud detection
            document.ai_report.update({
                'ocr_extraction': {
                    'success': extraction_result['is_valid'],
                    'confidence': extraction_result['metadata']['confidence'],
                    'page_count': extraction_result['metadata']['page_count'],
                    'text_length': len(extraction_result['raw_text']),
                    'errors': extraction_result['metadata']['errors'],
                    'warnings': extraction_result['metadata']['warnings'],
                },
                'client_name': extraction_result.get('client_name', ''),
                'fraud_detection': {
                    'is_suspicious': fraud_detection.get('is_suspicious', False),
                    'risk_level': fraud_detection.get('risk_level', 'safe'),
                    'manipulation_score': fraud_detection.get('manipulation_score', 0),
                    'fraud_indicators': fraud_detection.get('fraud_indicators', []),
                    'danger_flags': fraud_detection.get('danger_flags', []),
                    'recommendations': fraud_detection.get('recommendations', []),
                },
                'text': extraction_result['raw_text'],
                'text_preview': extraction_result['raw_text'][:500],
            })
            
            # Flag document if fraud detected
            if fraud_detection.get('is_suspicious', False):
                document.status = 'requires_manual_review'
                logger.warning(f"Document {document.id} flagged for manual review due to fraud detection. Risk level: {fraud_detection.get('risk_level')}")
            
            document.save()
            
            # Prepare response with fraud detection info
            return Response({
                'document_id': document.id,
                'matricule': document.matricule,
                'status': document.status,
                'created': created,
                'ocr': {
                    'success': extraction_result['is_valid'],
                    'confidence': extraction_result['metadata']['confidence'],
                    'text_preview': extraction_result['raw_text'][:500],
                    'page_count': extraction_result['metadata']['page_count'],
                    'extraction_time': extraction_result['metadata']['extraction_time'],
                    'errors': extraction_result['metadata']['errors'],
                    'warnings': extraction_result['metadata']['warnings'],
                    'ready_for_processing': extraction_result['ready_for_processing'],
                },
                'fraud_detection': {
                    'is_suspicious': fraud_detection.get('is_suspicious', False),
                    'risk_level': fraud_detection.get('risk_level', 'safe'),
                    'manipulation_score': fraud_detection.get('manipulation_score', 0),
                    'danger_flags': fraud_detection.get('danger_flags', []),
                    'fraud_indicators': fraud_detection.get('fraud_indicators', []),
                },
                'next_steps': (
                    f'⚠️ Document flagged as {fraud_detection.get("risk_level", "safe").upper()} risk - Requires manual review' 
                    if fraud_detection.get('is_suspicious')
                    else '→ Run workflow via POST /api/workflow/initiate/ with this document_id' 
                    if extraction_result['ready_for_processing']
                    else '⚠ Document needs review before processing'
                ),
            }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)
        
        except Exception as e:
            logger.error(f"Document upload/OCR failed: {str(e)}")
            return Response(
                {'error': f'Processing failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DocumentOCRStatusView(APIView):
    """
    API endpoint for checking OCR extraction status and results.
    
    GET /api/documents/{document_id}/ocr-status/
        Get OCR extraction status and results for a document.
    
    Response:
        {
            "document_id": <int>,
            "matricule": <string>,
            "ocr_status": "success|pending|failed",
            "ocr": {
                "confidence": <float>,
                "page_count": <int>,
                "text_preview": <string>,
                "extraction_time": <float>,
                "warnings": [<list>],
                "errors": [<list>],
            },
            "ready_for_processing": <boolean>,
            "extracted_text_length": <int>
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, document_id):
        """Get OCR extraction status for a document"""
        try:
            document = Document.objects.get(id=document_id)
            
            # Check permissions
            if not request.user.is_superuser and document.client != request.user:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Get OCR data if exists
            try:
                ocr_data = OCRData.objects.get(document=document)
                has_ocr = True
            except OCRData.DoesNotExist:
                has_ocr = False
                ocr_data = None
            
            # Get OCR info from document ai_report
            ai_report = document.ai_report or {}
            ocr_extraction = ai_report.get('ocr_extraction', {})
            
            return Response({
                'document_id': document.id,
                'matricule': document.matricule,
                'ocr_status': 'success' if ocr_extraction.get('success') else 'pending' if has_ocr else 'not_extracted',
                'ocr': {
                    'confidence': ocr_extraction.get('confidence', 0.0),
                    'page_count': ocr_extraction.get('page_count', 0),
                    'text_preview': ai_report.get('text_preview', '')[:500],
                    'extraction_time': ocr_extraction.get('extraction_time', 0),
                    'text_length': ocr_extraction.get('text_length', 0),
                    'warnings': ocr_extraction.get('warnings', []),
                    'errors': ocr_extraction.get('errors', []),
                },
                'ready_for_processing': (
                    ocr_extraction.get('success') and 
                    ocr_extraction.get('confidence', 0) >= 0.7 and
                    ocr_extraction.get('text_length', 0) >= 50
                ),
                'extracted_text_length': ocr_extraction.get('text_length', 0),
            })
        
        except Document.DoesNotExist:
            return Response(
                {'error': 'Document not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class DocumentTextPreviewView(APIView):
    """
    API endpoint for previewing extracted text from a document.
    
    GET /api/documents/{document_id}/text-preview/
        Get full extracted text or preview.
        
    Query parameters:
        - preview_length: Number of characters to return (default: 1000, max: 10000)
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, document_id):
        """Get text preview from a document"""
        try:
            document = Document.objects.get(id=document_id)
            
            # Check permissions
            if not request.user.is_superuser and document.client != request.user:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Get preview length
            preview_length = int(request.query_params.get('preview_length', 1000))
            preview_length = min(preview_length, 10000)  # Cap at 10k chars
            full_text = request.query_params.get('full', 'false').lower() == 'true'
            
            # Get extracted text
            ai_report = document.ai_report or {}
            extracted_text = ai_report.get('text', '')
            
            if not extracted_text:
                return Response({
                    'document_id': document.id,
                    'matricule': document.matricule,
                    'text': '',
                    'text_length': 0,
                    'message': 'No extracted text available. Upload document with OCR first.'
                })
            
            if full_text:
                response_text = extracted_text
            else:
                response_text = extracted_text[:preview_length]
            
            return Response({
                'document_id': document.id,
                'matricule': document.matricule,
                'text': response_text,
                'text_length': len(extracted_text),
                'preview_length': preview_length,
                'is_preview': not full_text,
                'message': 'Use ?full=true to get complete text' if not full_text else 'Full text'
            })
        
        except Document.DoesNotExist:
            return Response(
                {'error': 'Document not found'},
                status=status.HTTP_404_NOT_FOUND
            )
