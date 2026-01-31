from django.contrib import admin
from .models import DocumentAgent, OCRData, ProcessingWorkflow, AgentPrompt, TestData


@admin.register(DocumentAgent)
class DocumentAgentAdmin(admin.ModelAdmin):
    list_display = ('document', 'agent_type', 'status', 'confidence_score', 'tokens_used', 'cost')
    list_filter = ('agent_type', 'status', 'created_at')
    search_fields = ('document__matricule', 'agent_type')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Document Info', {'fields': ('document', 'agent_type')}),
        ('Status', {'fields': ('status', 'error_message')}),
        ('TOON Data', {'fields': ('toon_input', 'toon_output')}),
        ('Performance', {'fields': ('confidence_score', 'processing_time', 'tokens_used', 'cost')}),
        ('Metadata', {'fields': ('model_version', 'created_at', 'updated_at')}),
    )


@admin.register(OCRData)
class OCRDataAdmin(admin.ModelAdmin):
    list_display = ('document', 'ocr_confidence', 'total_tokens', 'language', 'processing_date')
    list_filter = ('language', 'ocr_confidence', 'processing_date')
    search_fields = ('document__matricule',)
    readonly_fields = ('processing_date',)
    
    fieldsets = (
        ('Document', {'fields': ('document',)}),
        ('Text Data', {'fields': ('raw_text',)}),
        ('TOON Format', {'fields': ('toon_data',)}),
        ('Metadata', {'fields': ('ocr_confidence', 'total_tokens', 'language', 'processing_date')}),
    )


@admin.register(ProcessingWorkflow)
class ProcessingWorkflowAdmin(admin.ModelAdmin):
    list_display = ('document', 'current_stage', 'overall_confidence', 'total_tokens_used', 'total_cost', 'completed_at')
    list_filter = ('current_stage', 'started_at', 'completed_at')
    search_fields = ('document__matricule',)
    readonly_fields = ('started_at', 'completed_at')
    
    fieldsets = (
        ('Document', {'fields': ('document',)}),
        ('Workflow Status', {'fields': ('current_stage', 'overall_confidence')}),
        ('Resource Usage', {'fields': ('total_tokens_used', 'total_cost')}),
        ('Timeline', {'fields': ('started_at', 'completed_at')}),
        ('Summary', {'fields': ('summary',)}),
    )


@admin.register(AgentPrompt)
class AgentPromptAdmin(admin.ModelAdmin):
    list_display = ('agent_type', 'version', 'updated_at')
    list_filter = ('agent_type', 'updated_at')
    readonly_fields = ('created_by', 'updated_at', 'get_full_prompt')
    
    fieldsets = (
        ('Agent Configuration', {'fields': ('agent_type', 'version')}),
        ('CoStar Components', {
            'fields': ('context', 'objective', 'style', 'tone', 'audience', 'response_format'),
            'classes': ('wide',)
        }),
        ('Metadata', {'fields': ('created_by', 'updated_at', 'get_full_prompt')}),
    )
    
    def save_model(self, request, obj, form, change):
        if not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(TestData)
class TestDataAdmin(admin.ModelAdmin):
    list_display = ('name', 'document_type', 'created_at')
    list_filter = ('document_type', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Test Information', {'fields': ('name', 'description')}),
        ('Document', {'fields': ('document_content', 'document_type')}),
        ('Expected Results', {
            'fields': ('expected_toon', 'expected_extraction', 'expected_validation'),
            'classes': ('wide',)
        }),
        ('Metadata', {'fields': ('created_at',)}),
    )
