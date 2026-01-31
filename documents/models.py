from django.db import models
from core.models import BaseMixin, AuditableMixin
from django.conf import settings


class InsurancePolicy(BaseMixin, models.Model):
    name = models.CharField(max_length=255)
    rules = models.JSONField()  # compliance rules


class Document(AuditableMixin, models.Model):
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='documents'
    )

    matricule = models.CharField(max_length=50, db_index=True, blank=True, default='')
    file = models.FileField(upload_to='images/ocuments/%Y/%m/%d/')
    policy = models.ForeignKey("documents.InsurancePolicy", on_delete=models.CASCADE)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('extraction_failed', 'Extraction Failed'),
        ('requires_manual_review', 'Requires Manual Review'),
        ('non_compliant', 'Non compliant'),
        ('approved', 'Approved'),
        ('human_review', 'Human review'),
    ]

    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default='pending'
    )

    ai_report = models.JSONField(null=True, blank=True)
    
    # Human review fields
    human_reviewed = models.BooleanField(default=False)
    human_approved = models.BooleanField(null=True, blank=True)  # True=approved, False=rejected, None=not reviewed
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_documents'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)

class DocumentAudit(BaseMixin, models.Model):
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="audits"
    )
    action = models.CharField(max_length=100)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL
    )
    metadata = models.JSONField()

