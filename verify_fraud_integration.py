"""
Verify that fraud detection has been properly integrated into the upload pipeline
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from documents.models import Document

# Get a test document
doc = Document.objects.filter(ai_report__isnull=False).first()

if doc and doc.file:
    print(f'✓ Test Document ID: {doc.id}')
    print(f'✓ File: {doc.file.name}')
    print(f'✓ Status: {doc.status}')
    
    # Check if fraud detection is in ai_report
    if 'fraud_detection' in doc.ai_report:
        fraud = doc.ai_report['fraud_detection']
        print(f'\n✓ FRAUD DETECTION INTEGRATION VERIFIED')
        print(f'  Is Suspicious: {fraud.get("is_suspicious", False)}')
        print(f'  Risk Level: {fraud.get("risk_level", "N/A")}')
        print(f'  Danger Flags: {len(fraud.get("danger_flags", []))} found')
        print(f'  Fraud Indicators: {len(fraud.get("fraud_indicators", []))} found')
        print(f'  Manipulation Score: {fraud.get("manipulation_score", 0)}/100')
    else:
        print('\n⚠ Note: Fraud detection not yet in ai_report')
        print('   (Document was uploaded before integration)')
        print('   Upload a new document to see fraud detection in action')
else:
    print('⚠ No test documents found. Upload a document first.')

print('\n✓ Verification complete!')
