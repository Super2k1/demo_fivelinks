from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiResponse, OpenApiExample, OpenApiParameter
from django.utils import timezone
from .models import Document
from .serializers import DocumentSerializer
from rest_framework.generics import ListAPIView
from core.permissions import IsClient
from ai.ui_data_binder import UIDataBinder

# Initialize UI data binder for strict data binding
_ui_binder = UIDataBinder()


class DocumentByMatriculeView(APIView):
    """
    API endpoint for retrieving documents by matricule.
    
    GET /api/documents/<matricule>/
        Retrieves a document by its matricule number for the authenticated client.
        
        Permissions: IsClient (authenticated users with 'client' role)
        
        Response (200):
            {
                "id": 1,
                "client": 1,
                "matricule": "MAT001",
                "file": "documents/file.pdf",
                "policy": 1,
                "status": "pending",
                "ai_report": null,
                "created_at": "2024-01-25T10:00:00Z",
                "updated_at": "2024-01-25T10:00:00Z",
                "created_by": 1,
                "updated_by": null
            }
        
        Response (404):
            {
                "detail": "Document not found"
            }
    """
    permission_classes = [IsClient]

    @extend_schema(
        parameters=[
            OpenApiParameter(
                name='matricule',
                location=OpenApiParameter.PATH,
                description='Document matricule number',
                required=True,
                type=str,
                examples=[
                    OpenApiExample(
                        'Valid matricule',
                        value='MAT001'
                    )
                ]
            )
        ],
        responses={
            200: DocumentSerializer,
            404: OpenApiResponse(
                description='Document not found',
                examples=[
                    OpenApiExample(
                        'Not Found',
                        value={"detail": "Document not found"}
                    )
                ]
            )
        },
        tags=['Documents'],
        summary='Retrieve Document by Matricule',
        description='Get a specific document by its matricule number. Only clients can retrieve their own documents.',
    )
    def get(self, request, matricule):
        try:
            # Superusers can see any document, others only their own
            if request.user.is_superuser:
                document = Document.objects.get(matricule=matricule)
            else:
                document = Document.objects.get(
                    matricule=matricule,
                    client=request.user
                )
        except Document.DoesNotExist:
            return Response(
                {"detail": "Document not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = DocumentSerializer(document)
        response_data = serializer.data
        
        # Apply strict UI data binding rules
        # Extract policyholder name from ai_report if available
        extracted_data = {}
        if response_data.get('ai_report') and isinstance(response_data['ai_report'], dict):
            ai_report = response_data['ai_report']
            extracted_data = {
                'policyholder_name': ai_report.get('policyholder_name'),
                'policyholder_full_name': ai_report.get('policyholder_full_name'),
                'insured_name': ai_report.get('insured_name'),
            }
        
        # Get proper card title (never use placeholders like "DETAILS")
        card_title = _ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id=str(document.id)
        )
        
        # Add card title to response
        response_data['card_title'] = card_title
        
        return Response(response_data)

class ReviewerQueueView(ListAPIView):
    """
    API endpoint for retrieving documents pending human review.
    
    GET /api/reviewer-queue/
        Lists all documents with status 'human_review' for the authenticated reviewer.
        
        Permissions: IsAuthenticated (any authenticated user can view)
        
        Response (200):
            [
                {
                    "id": 1,
                    "client": 1,
                    "matricule": "MAT001",
                    "file": "documents/file.pdf",
                    "policy": 1,
                    "status": "human_review",
                    "ai_report": {"compliance": "pending", ...},
                    "created_at": "2024-01-25T10:00:00Z",
                    "updated_at": "2024-01-25T10:00:00Z",
                    "created_by": 1,
                    "updated_by": null
                }
            ]
    """
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentSerializer

    @extend_schema(
        tags=['Document Review'],
        summary='List Documents Pending Review',
        description='Get all documents with status "human_review" that need reviewer approval.',
    )
    def get_queryset(self):
        # Superusers see all documents, reviewers see only human_review documents
        if self.request.user.is_superuser:
            return Document.objects.all()
        return Document.objects.filter(status='human_review')
    
    def list(self, request, *args, **kwargs):
        """Override list to apply UI data binding to each document."""
        response = super().list(request, *args, **kwargs)
        
        # Apply strict UI data binding to each document in the list
        if isinstance(response.data, list):
            for document_data in response.data:
                # Extract policyholder name from ai_report if available
                extracted_data = {}
                if document_data.get('ai_report') and isinstance(document_data['ai_report'], dict):
                    ai_report = document_data['ai_report']
                    extracted_data = {
                        'policyholder_name': ai_report.get('policyholder_name'),
                        'policyholder_full_name': ai_report.get('policyholder_full_name'),
                        'insured_name': ai_report.get('insured_name'),
                    }
                
                # Get proper card title (never use placeholders)
                card_title = _ui_binder.get_document_card_title(
                    extracted_data=extracted_data,
                    document_id=str(document_data.get('id'))
                )
                
                # Add card title to response
                document_data['card_title'] = card_title
        
        return response

class ReviewerDecisionView(APIView):
    """
    API endpoint for submitting reviewer decisions on documents.
    
    POST /api/reviewer-decision/<document_id>/
        Submits a reviewer decision (approve/reject) for a document under human review.
        
        Permissions: IsAuthenticated (any authenticated user can review)
        
        Request body:
            {
                "decision": "approve"  # or "reject"
            }
        
        Response (200):
            {
                "status": "approved"  # or "non_compliant"
            }
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request={
            'application/json': {
                'type': 'object',
                'properties': {
                    'decision': {
                        'type': 'string',
                        'enum': ['approve', 'reject'],
                        'description': 'Review decision'
                    }
                },
                'required': ['decision']
            }
        },
        responses={
            200: OpenApiResponse(
                description='Decision recorded successfully',
                examples=[
                    OpenApiExample(
                        'Approved',
                        value={"status": "approved"}
                    ),
                    OpenApiExample(
                        'Non-compliant',
                        value={"status": "non_compliant"}
                    )
                ]
            )
        },
        parameters=[
            OpenApiParameter(
                name='document_id',
                location=OpenApiParameter.PATH,
                description='Document ID',
                required=True,
                type=int,
                examples=[
                    OpenApiExample('Valid ID', value=1)
                ]
            )
        ],
        tags=['Document Review'],
        summary='Submit Reviewer Decision',
        description='Approve or reject a document pending human review.',
    )
    def post(self, request, document_id):
        try:
            decision = request.data.get("decision")
            
            if not decision:
                return Response(
                    {"error": "decision field is required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if decision not in ['approve', 'reject']:
                return Response(
                    {"error": "decision must be 'approve' or 'reject'"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                document = Document.objects.get(id=document_id)
            except Document.DoesNotExist:
                return Response(
                    {"error": f"Document {document_id} not found"},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Update status based on decision
            document.status = 'approved' if decision == 'approve' else 'non_compliant'
            
            # Record human review information
            document.human_approved = decision == 'approve'
            document.human_reviewed = True
            document.reviewed_by = request.user
            document.reviewed_at = timezone.now()
            # Accept either "notes" or "feedback" field
            document.review_notes = request.data.get("notes") or request.data.get("feedback") or ""
            
            document.save()

            return Response({
                "status": document.status,
                "human_approved": document.human_approved,
                "reviewed_at": document.reviewed_at.isoformat() if document.reviewed_at else None,
                "reviewed_by": request.user.email
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error in ReviewerDecisionView: {str(e)}")
            return Response(
                {"error": f"Failed to process decision: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class MyDocumentsView(ListAPIView):
    """
    API endpoint for retrieving all documents for the authenticated user.
    
    GET /api/documents/my-documents/
        Lists all documents uploaded by the current user.
        
        Permissions: Authenticated users
        
        Response (200):
            [
                {
                    "id": 1,
                    "client": 1,
                    "matricule": "MAT001",
                    "file": "documents/file.pdf",
                    "policy": 1,
                    "status": "approved",
                    "ai_report": {...},
                    "created_at": "2024-01-25T10:00:00Z",
                    "updated_at": "2024-01-25T10:00:00Z"
                }
            ]
    """
    serializer_class = DocumentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Return only documents for the current user
        return Document.objects.filter(client=self.request.user).order_by('-id')
