from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema
from documents.models import Document
from .models import DocumentAgent, OCRData, ProcessingWorkflow, AgentPrompt, TestData
from .serializers import (
    DocumentAgentSerializer, OCRDataSerializer, ProcessingWorkflowSerializer,
    AgentPromptSerializer, TestDataSerializer, WorkflowInitiationSerializer,
    WorkflowStatusSerializer
)
from .agents import WorkflowOrchestrator
from .toon_processor import TOONProcessor, TOONValidator
from .test_data import get_test_document, get_all_test_documents
import json
from django.utils import timezone


class WorkflowInitiationView(APIView):
    """
    API endpoint to initiate the 6-agent workflow on a document.
    
    POST /api/workflow/initiate/
        Starts the complete agent processing pipeline:
        1. Intake Agent (quality check)
        2. Classification Agent (document type)
        3. Extraction Agent (data extraction)
        4. Validation Agent (compliance check via RAG)
        5. Decision Agent (final decision)
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        request=WorkflowInitiationSerializer,
        responses={
            200: WorkflowStatusSerializer,
            404: {'description': 'Document not found'},
        },
        tags=['Workflow'],
        summary='Initiate 6-Agent Processing Workflow',
        description='Start the complete AI-powered document processing workflow',
    )
    def post(self, request):
        serializer = WorkflowInitiationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            document = Document.objects.get(id=serializer.validated_data['document_id'])
        except Document.DoesNotExist:
            return Response(
                {'detail': 'Document not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get or create workflow
        workflow, created = ProcessingWorkflow.objects.get_or_create(document=document)
        
        # Get document text (from ai_report for now, or from file)
        document_text = document.ai_report.get('text', '') if document.ai_report else ''
        client_name = document.ai_report.get('client_name', '') if document.ai_report else ''
        
        if not document_text:
            return Response(
                {'detail': 'No document text available for processing'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Run workflow with client name
        workflow_result = WorkflowOrchestrator.run_workflow(document_text, document.id, client_name=client_name)
        
        # Update workflow with results
        workflow.current_stage = workflow_result['summary']['final_decision']
        workflow.total_tokens_used = workflow_result['summary']['total_tokens']
        workflow.total_cost = workflow_result['summary']['total_cost']
        workflow.overall_confidence = workflow_result['summary']['confidence']
        workflow.summary = workflow_result['stages']
        workflow.completed_at = timezone.now()
        workflow.save()
        
        # Update document with workflow results
        # NOTE: AI decision is now a RECOMMENDATION only - document stays in review/pending state
        # Only user manual approval via ReviewerDecisionView will change status to 'approved'
        # This prevents auto-approval and ensures human oversight
        
        # Store AI decision in report but DON'T change document status
        if document.ai_report is None:
            document.ai_report = {}
        document.ai_report['ai_recommendation'] = workflow_result['summary']['final_decision']  # Store AI's recommendation
        document.ai_report['summary'] = workflow_result['stages']
        document.ai_report['workflow_completed_at'] = timezone.now().isoformat()
        document.ai_report['overall_confidence'] = workflow_result['summary']['confidence']
        
        # Keep document in requires_manual_review state for user decision
        # Status will only change to 'approved' when user manually approves via ReviewerDecisionView
        if document.status != 'requires_manual_review':
            document.status = 'requires_manual_review'
        
        document.save()
        
        # Save individual agent results
        for stage_name, stage_result in workflow_result['stages'].items():
            DocumentAgent.objects.update_or_create(
                document=document,
                agent_type=stage_name,
                defaults={
                    'status': 'completed',
                    'toon_input': {},
                    'toon_output': stage_result.get('toon', {}),
                    'confidence_score': stage_result.get('toon', {}).get('conf', 0),
                    'tokens_used': int(stage_result.get('toon', {}).get('toks_est', 0)),
                    'cost': 0,
                }
            )
        
        # Save OCR data
        processor = TOONProcessor(document_text)
        toon_data = processor.process()
        OCRData.objects.update_or_create(
            document=document,
            defaults={
                'raw_text': document_text,
                'toon_data': toon_data,
                'ocr_confidence': 0.95,
                'total_tokens': processor.count_tokens(),
            }
        )
        
        return Response(
            {
                'workflow_id': workflow.id,
                'document_id': document.id,
                'current_stage': workflow.current_stage,
                'overall_confidence': workflow.overall_confidence,
                'total_tokens_used': workflow.total_tokens_used,
                'total_cost': float(workflow.total_cost),
                'is_complete': True,
                'summary': workflow.summary,
            },
            status=status.HTTP_200_OK
        )


class WorkflowStatusView(APIView):
    """
    API endpoint to get the status of a processing workflow.
    
    GET /api/workflow/status/<document_id>/
        Returns the current status and results of the document processing workflow
    """
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        responses=WorkflowStatusSerializer,
        tags=['Workflow'],
        summary='Get Workflow Status',
        description='Retrieve the current status and progress of document processing',
    )
    def get(self, request, document_id):
        try:
            document = Document.objects.get(id=document_id)
            workflow = ProcessingWorkflow.objects.get(document=document)
        except ProcessingWorkflow.DoesNotExist:
            return Response(
                {'detail': 'No workflow found for this document'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ProcessingWorkflowSerializer(workflow)
        return Response(serializer.data)


class OCRDataView(RetrieveUpdateDestroyAPIView):
    """
    API endpoint for OCR data in TOON format.
    
    GET /api/ocr/<document_id>/
        Retrieve OCR data in optimized TOON format
    """
    serializer_class = OCRDataSerializer
    lookup_field = 'document_id'
    lookup_url_kwarg = 'document_id'
    
    def get_queryset(self):
        return OCRData.objects.all()
    
    @extend_schema(
        tags=['OCR'],
        summary='Get OCR Data in TOON Format',
        description='Retrieve document OCR data in Token Oriented Object Notation format for efficient LLM processing',
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class TestWorkflowView(APIView):
    """
    API endpoint to test the workflow with sample documents.
    
    POST /api/test-workflow/
        Run workflow on test documents
    """
    permission_classes = [AllowAny]  # Allow testing without authentication
    
    @extend_schema(
        responses=WorkflowStatusSerializer,
        tags=['Testing'],
        summary='Test Workflow with Sample Data',
        description='Run the 6-agent workflow on predefined test documents',
    )
    def post(self, request):
        test_type = request.data.get('test_type', 'insurance_policy')
        
        test_doc = get_test_document(test_type)
        if not test_doc:
            return Response(
                {'detail': f'Test document type "{test_type}" not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create a temporary document for testing
        document_text = test_doc['document_content']
        client_name = test_doc.get('expected_extraction', {}).get('client_name', test_doc.get('client_name', ''))
        
        # Run workflow on test data with client name
        workflow_result = WorkflowOrchestrator.run_workflow(document_text, 0, client_name=client_name)
        
        return Response(
            {
                'test_type': test_type,
                'test_document_name': test_doc['name'],
                'workflow_result': workflow_result,
                'expected_results': {
                    'classification': test_doc['expected_classification'],
                    'extraction': test_doc['expected_extraction'],
                    'compliance': test_doc['expected_compliance'],
                }
            },
            status=status.HTTP_200_OK
        )


class TestDataListView(ListCreateAPIView):
    """
    API endpoint for managing test data.
    
    GET /api/test-data/
        List all test data
    POST /api/test-data/
        Create new test data
    """
    queryset = TestData.objects.all()
    serializer_class = TestDataSerializer
    permission_classes = [AllowAny]  # Allow testing without authentication
    
    @extend_schema(
        tags=['Testing'],
        summary='Manage Test Data',
        description='View and create test documents for workflow validation',
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class AvailableTestsView(APIView):
    """
    API endpoint to list available test documents.
    
    GET /api/available-tests/
        List all predefined test documents
    """
    permission_classes = [AllowAny]  # Allow testing without authentication
    
    @extend_schema(
        tags=['Testing'],
        summary='List Available Tests',
        description='Get all predefined test documents with their configurations',
    )
    def get(self, request):
        tests = get_all_test_documents()
        return Response(
            {
                'total_tests': len(tests),
                'tests': {
                    name: {
                        'description': data['description'],
                        'expected_classification': data['expected_classification'],
                        'has_expected_extraction': bool(data['expected_extraction']),
                        'expected_compliance': data['expected_compliance'],
                    }
                    for name, data in tests.items()
                }
            },
            status=status.HTTP_200_OK
        )


class AgentPromptView(ListCreateAPIView):
    """
    API endpoint for CoStar method prompts.
    
    GET /api/agent-prompts/
        List all agent prompts
    POST /api/agent-prompts/
        Create new agent prompt
    """
    queryset = AgentPrompt.objects.all()
    serializer_class = AgentPromptSerializer
    
    @extend_schema(
        tags=['Configuration'],
        summary='Manage Agent Prompts',
        description='View and configure CoStar method prompts for each agent',
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
