from backend.documents.models import DocumentAudit


def log_action(document, action, actor=None, metadata=None):
    DocumentAudit.objects.create(
        document=document,
        action=action,
        actor=actor,
        metadata=metadata or {}
    )
