from django.contrib import admin
from .models import Document, DocumentAudit, InsurancePolicy
# Register your models here.
admin.site.register(Document)
admin.site.register(DocumentAudit)
admin.site.register(InsurancePolicy)        
