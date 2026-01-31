"""
Test data for validating the 6-agent workflow
"""

TEST_DOCUMENTS = {
    "insurance_policy": {
        "name": "Insurance Policy Document",
        "description": "Sample insurance policy document for testing",
        "document_content": """
ATLAS ASSURANCE MAROC
INSURANCE POLICY DOCUMENT

Policy Number: POL-2024-001234
Effective Date: 01/15/2024
Expiration Date: 01/14/2025

INSURED PARTY
Name: John Michael Smith
Address: 123 Main Street, New York, NY 10001
Email: john.smith@email.com
Phone: 555-123-4567
Policy Holder ID: PH-2024-5678

INSURANCE PROVIDER: Atlas Assurance
Provider Contact: support@atlasassurance.ma

COVERAGE DETAILS
Premium Amount: $1,200.00
Coverage Type: Comprehensive Auto Insurance
Annual Deductible: $500.00
Coverage Limit: $100,000

VEHICLE INFORMATION
Make: Toyota
Model: Camry
Year: 2022
License Plate: ABC-1234
VIN: 1G1FB1RX5D1234567

TERMS AND CONDITIONS
1. Coverage begins upon payment receipt
2. Claims must be filed within 30 days
3. Policy renews automatically annually
4. Maximum coverage limit: $100,000

BENEFICIARY INFORMATION
Primary Beneficiary: Jane Smith
Secondary Beneficiary: Michael Smith Jr.

Date of Issue: January 15, 2024
Authorized Signature: _______________
""",
        "expected_classification": "insurance_policy",
        "expected_extraction": {
            "email": "john.smith@email.com",
            "phone": "555-123-4567",
            "amount": "$1,200.00",
            "policy_number": "POL-2024-001234",
            "client_name": "John Michael Smith",
            "insurance_company": "ATLAS ASSURANCE MAROC",
            "names": ["John Michael Smith", "Jane Smith", "Michael Smith Jr."],
        },
        "expected_compliance": True,
    },
    "passport": {
        "name": "Passport Document",
        "description": "Sample passport for identity verification",
        "document_content": """
PASSPORT

Surname: JOHNSON
Given Names: ROBERT JAMES
Nationality: UNITED STATES OF AMERICA
Date of Birth: 15 MAR 1985
Sex: MALE
Place of Birth: Boston, Massachusetts

PASSPORT NUMBER: C 12345678
Date of Issue: 10 JUN 2019
Authority: Department of State
Expiration Date: 10 JUN 2029

CONTACT
Email: robert.johnson@email.com
Phone: 555-987-6543

VISA STAMPS
Entry to Canada: 05/20/2023
Entry to United Kingdom: 08/15/2023
""",
        "expected_classification": "passport",
        "expected_extraction": {
            "email": "robert.johnson@email.com",
            "phone": "555-987-6543",
            "passport_number": "C 12345678",
            "names": ["ROBERT JAMES", "JOHNSON"],
        },
        "expected_compliance": True,
    },
    "utility_bill": {
        "name": "Utility Bill",
        "description": "Sample utility bill for address verification",
        "document_content": """
ELECTRIC COMPANY
Monthly Utility Bill

ACCOUNT HOLDER
Name: Patricia Davis
Account Number: ACC-2024-987654
Service Address: 456 Oak Avenue, Los Angeles, CA 90001

BILLING PERIOD: December 1, 2023 - December 31, 2023

USAGE SUMMARY
Previous Reading: 45,234 kWh
Current Reading: 45,567 kWh
Usage: 333 kWh

CHARGES
Base Charge: $15.00
Energy Charge: $45.60
Taxes and Fees: $5.25
Total Amount Due: $65.85

Due Date: January 15, 2024

For inquiries:
Email: support@electriccompany.com
Phone: 1-800-555-1234

Account Status: ACTIVE
""",
        "expected_classification": "utility_bill",
        "expected_extraction": {
            "email": "support@electriccompany.com",
            "phone": "1-800-555-1234",
            "account_number": "ACC-2024-987654",
            "amount": "$65.85",
            "names": ["Patricia Davis"],
        },
        "expected_compliance": True,
    },
    "invoice": {
        "name": "Invoice",
        "description": "Sample invoice document",
        "document_content": """
INVOICE

Invoice Number: INV-2024-0045
Date: January 20, 2024
Due Date: February 20, 2024

FROM:
Tech Solutions Inc.
123 Business Park
San Francisco, CA 94102
Phone: 415-555-2222

BILL TO:
David Wilson
Executive Director
Global Enterprises LLC
789 Corporate Blvd
Chicago, IL 60601
Email: d.wilson@globalent.com

DESCRIPTION OF SERVICES
1. Software Development - 40 hours @ $150/hour = $6,000.00
2. UI/UX Design - 20 hours @ $120/hour = $2,400.00
3. Project Management - 10 hours @ $100/hour = $1,000.00

Subtotal: $9,400.00
Tax (8%): $752.00
Total Due: $10,152.00

Payment Terms: Net 30 days
Accept Credit Card payments at: payment@techsolutions.com

Thank you for your business!
""",
        "expected_classification": "invoice",
        "expected_extraction": {
            "email": "d.wilson@globalent.com",
            "phone": "415-555-2222",
            "amount": "$10,152.00",
            "invoice_number": "INV-2024-0045",
            "names": ["David Wilson", "Tech Solutions Inc."],
        },
        "expected_compliance": True,
    },
    "low_quality": {
        "name": "Low Quality Document",
        "description": "Document with quality issues for testing rejection",
        "document_content": "abc 123 | || ¡",
        "expected_classification": "unknown",
        "expected_extraction": {},
        "expected_compliance": False,
    }
}


def get_test_document(doc_type: str) -> dict:
    """Get a test document by type"""
    return TEST_DOCUMENTS.get(doc_type, {})


def get_all_test_documents() -> dict:
    """Get all test documents"""
    return TEST_DOCUMENTS
