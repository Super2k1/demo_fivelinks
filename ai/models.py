from django.db import models
from django.conf import settings
from documents.models import Document
import json

class DocumentAgent(models.Model):
    """Base model for tracking agent processing results"""
    AGENT_TYPES = [
        ('intake', 'Intake Agent'),
        ('classification', 'Classification Agent'),
        ('extraction', 'Extraction Agent'),
        ('validation', 'Validation Agent'),
        ('decision', 'Decision Agent'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='agent_results')
    agent_type = models.CharField(max_length=20, choices=AGENT_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # TOON Format Data (Token Oriented Object Notation)
    toon_input = models.JSONField(default=dict, help_text="Input data in TOON format")
    toon_output = models.JSONField(default=dict, help_text="Output data in TOON format")
    
    # Processing details
    processing_time = models.FloatField(null=True, blank=True, help_text="Processing time in seconds")
    error_message = models.TextField(blank=True, help_text="Error message if processing failed")
    confidence_score = models.FloatField(null=True, blank=True, help_text="Confidence score 0-1")
    
    # Metadata
    model_version = models.CharField(max_length=50, default='1.0', help_text="LLM model version used")
    tokens_used = models.IntegerField(default=0, help_text="Tokens consumed by LLM")
    cost = models.DecimalField(max_digits=10, decimal_places=6, default=0, help_text="Estimated cost in USD")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        unique_together = ['document', 'agent_type']
    
    def __str__(self):
        return f"{self.get_agent_type_display()} - {self.document.matricule}"


class OCRData(models.Model):
    """Store OCR results in TOON format for cost-efficient LLM processing"""
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name='ocr_data')
    
    # Raw text from OCR
    raw_text = models.TextField(help_text="Raw text extracted from document")
    
    # TOON Format: Token Oriented Object Notation
    # Structured, minimal format for LLM processing
    toon_data = models.JSONField(
        default=dict,
        help_text="TOON format: {tokens: [], entities: {}, structure: {}}"
    )
    
    # Metadata
    ocr_confidence = models.FloatField(default=0.0, help_text="Overall OCR confidence 0-1")
    total_tokens = models.IntegerField(default=0, help_text="Total tokens in TOON format")
    language = models.CharField(max_length=10, default='en')
    
    processing_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "OCR Data"
        verbose_name_plural = "OCR Data"
    
    def __str__(self):
        return f"OCR for {self.document.matricule}"


class AgentPrompt(models.Model):
    """Store CoStar method prompts for each agent"""
    AGENT_TYPES = [
        ('intake', 'Intake Agent'),
        ('classification', 'Classification Agent'),
        ('extraction', 'Extraction Agent'),
        ('validation', 'Validation Agent'),
        ('decision', 'Decision Agent'),
    ]
    
    agent_type = models.CharField(max_length=20, choices=AGENT_TYPES, unique=True)
    
    # CoStar Components
    context = models.TextField(help_text="Context: Background information and constraints")
    objective = models.TextField(help_text="Objective: Clear goal of the agent")
    style = models.TextField(help_text="Style: Tone and format of response")
    tone = models.TextField(help_text="Tone: Emotional tenor and approach")
    audience = models.TextField(help_text="Audience: Who is receiving the response")
    response_format = models.TextField(help_text="Response: Expected output format in JSON")
    
    version = models.CharField(max_length=20, default='1.0')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Agent Prompt"
        verbose_name_plural = "Agent Prompts"
    
    def get_full_prompt(self):
        """Generate complete prompt using CoStar method"""
        return f"""
# CONTEXT
{self.context}

# OBJECTIVE
{self.objective}

# STYLE
{self.style}

# TONE
{self.tone}

# AUDIENCE
{self.audience}

# RESPONSE FORMAT
{self.response_format}
"""
    
    def __str__(self):
        return f"CoStar Prompt - {self.get_agent_type_display()}"


class ProcessingWorkflow(models.Model):
    """Track the complete workflow of document processing through all agents"""
    STATUS_CHOICES = [
        ('intake', 'Intake'),
        ('classification', 'Classification'),
        ('extraction', 'Extraction'),
        ('validation', 'Validation'),
        ('decision', 'Decision'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name='workflow')
    
    current_stage = models.CharField(max_length=20, choices=STATUS_CHOICES, default='intake')
    overall_confidence = models.FloatField(default=0.0, help_text="Average confidence across all agents")
    total_tokens_used = models.IntegerField(default=0, help_text="Total tokens used across all agents")
    total_cost = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    
    # Timeline
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Summary
    summary = models.JSONField(default=dict, help_text="Final summary from decision agent")
    
    def __str__(self):
        return f"Workflow - {self.document.matricule} ({self.current_stage})"


class TestData(models.Model):
    """Store test documents and expected results for validation"""
    name = models.CharField(max_length=255)
    description = models.TextField()
    
    # Test document content
    document_content = models.TextField(help_text="Sample document text")
    document_type = models.CharField(max_length=50, help_text="Expected classification")
    
    # Expected OCR output
    expected_toon = models.JSONField(help_text="Expected TOON format output")
    
    # Expected agent results
    expected_extraction = models.JSONField(help_text="Expected extraction results")
    expected_validation = models.JSONField(help_text="Expected validation results")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name
