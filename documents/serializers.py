from rest_framework import serializers
from .models import Document


class DocumentSerializer(serializers.ModelSerializer):
    """
    Serializer for Document model.
    
    Fields:
        - id: Document ID (read-only)
        - client: Foreign key to User who owns the document
        - matricule: Unique document reference number
        - file: Uploaded document file
        - policy: Foreign key to InsurancePolicy
        - status: Document status (read-only): pending, non_compliant, approved, human_review
        - ai_report: AI analysis results (read-only)
        - human_reviewed: Whether document has been reviewed by a human (read-only)
        - human_approved: Human review decision (read-only): True=approved, False=rejected
        - reviewed_by: User who reviewed the document (read-only)
        - reviewed_at: Timestamp of review (read-only)
        - review_notes: Notes from human review
        - created_at: Creation timestamp (read-only)
        - updated_at: Last update timestamp (read-only)
        - created_by: User who created the record
        - updated_by: User who last updated the record
    
    Notes:
        - Status and ai_report are read-only (updated by backend processes)
        - Human review fields are read-only (updated by ReviewerDecisionView)
        - created_at is automatically set on creation
        - Clients typically only see their own documents through the API
    """
    class Meta:
        model = Document
        fields = '__all__'
        read_only_fields = ['status', 'ai_report', 'human_reviewed', 'human_approved', 'reviewed_by', 'reviewed_at', 'created_at']
