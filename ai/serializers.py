from rest_framework import serializers
from .models import DocumentAgent, OCRData, ProcessingWorkflow, AgentPrompt, TestData


class OCRDataSerializer(serializers.ModelSerializer):
    """Serializer for OCR data in TOON format"""
    class Meta:
        model = OCRData
        fields = [
            'id',
            'document',
            'raw_text',
            'toon_data',
            'ocr_confidence',
            'total_tokens',
            'language',
            'processing_date',
        ]
        read_only_fields = ['id', 'processing_date']


class DocumentAgentSerializer(serializers.ModelSerializer):
    """Serializer for individual agent processing results"""
    class Meta:
        model = DocumentAgent
        fields = [
            'id',
            'agent_type',
            'status',
            'toon_input',
            'toon_output',
            'confidence_score',
            'processing_time',
            'tokens_used',
            'cost',
            'error_message',
            'model_version',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ProcessingWorkflowSerializer(serializers.ModelSerializer):
    """Serializer for complete processing workflow"""
    agent_results = DocumentAgentSerializer(source='agent_results', many=True, read_only=True)
    
    class Meta:
        model = ProcessingWorkflow
        fields = [
            'id',
            'document',
            'current_stage',
            'overall_confidence',
            'total_tokens_used',
            'total_cost',
            'started_at',
            'completed_at',
            'summary',
            'agent_results',
        ]
        read_only_fields = [
            'id',
            'started_at',
            'completed_at',
            'agent_results',
        ]


class AgentPromptSerializer(serializers.ModelSerializer):
    """Serializer for CoStar method prompts"""
    full_prompt = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = AgentPrompt
        fields = [
            'id',
            'agent_type',
            'context',
            'objective',
            'style',
            'tone',
            'audience',
            'response_format',
            'full_prompt',
            'version',
            'created_by',
            'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']
    
    def get_full_prompt(self, obj):
        return obj.get_full_prompt()


class TestDataSerializer(serializers.ModelSerializer):
    """Serializer for test data"""
    class Meta:
        model = TestData
        fields = [
            'id',
            'name',
            'description',
            'document_content',
            'document_type',
            'expected_toon',
            'expected_extraction',
            'expected_validation',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class WorkflowInitiationSerializer(serializers.Serializer):
    """Serializer for initiating workflow on a document"""
    document_id = serializers.IntegerField()
    run_async = serializers.BooleanField(default=False, help_text="Run agents asynchronously")


class WorkflowStatusSerializer(serializers.Serializer):
    """Serializer for workflow status response"""
    workflow_id = serializers.IntegerField()
    document_id = serializers.IntegerField()
    current_stage = serializers.CharField()
    overall_confidence = serializers.FloatField()
    total_tokens_used = serializers.IntegerField()
    total_cost = serializers.DecimalField(max_digits=10, decimal_places=6)
    is_complete = serializers.BooleanField()
    summary = serializers.JSONField()
