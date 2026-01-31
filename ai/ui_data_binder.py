"""
UI Data Binding - Strict data binding rules for frontend
Ensures extracted policyholder name is used, never placeholders
Proper fallbacks and validation
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class UIDataBinder:
    """
    Strict data binding for UI components.
    
    CRITICAL RULE 1: If extracted policyholder full name exists, use it as card title
    CRITICAL RULE 2: Never use placeholders like "DETAILS" when actual data available
    CRITICAL RULE 3: Fallback title should be "Unknown Policyholder"
    
    This ensures UI always shows real data or clear "Unknown" state, never placeholders.
    """

    def __init__(self):
        self.binding_violations = []

    def get_document_card_title(
        self,
        extracted_data: Dict[str, Any],
        document_id: str = '',
        default_fallback: str = "Unknown Policyholder"
    ) -> str:
        """
        STRICT: Get proper title for document card.
        
        Priority order:
        1. Extracted policyholder_full_name (if not empty/placeholder)
        2. policyholder_name (if not empty/placeholder)
        3. Fallback: "Unknown Policyholder"
        
        NEVER use "DETAILS" or other placeholders when real data available.
        
        Args:
            extracted_data: Dict from insurance extractor
            document_id: Optional document ID for logging
            default_fallback: Default fallback if no name found
        
        Returns:
            str: Clean, validated title for UI display
        """
        
        # RULE 1: Try extracted_policyholder_full_name first (most complete)
        full_name = extracted_data.get('policyholder_full_name', '').strip()
        if full_name and self._is_valid_name(full_name):
            logger.info(f"✓ Using full name for doc {document_id}: {full_name}")
            return full_name

        # RULE 2: Try policyholder_name (fallback if full name not available)
        name = extracted_data.get('policyholder_name', '').strip()
        if name and self._is_valid_name(name):
            logger.info(f"✓ Using name for doc {document_id}: {name}")
            return name

        # RULE 3: Try insured_name (alternative field)
        insured_name = extracted_data.get('insured_name', '').strip()
        if insured_name and self._is_valid_name(insured_name):
            logger.info(f"✓ Using insured_name for doc {document_id}: {insured_name}")
            return insured_name

        # RULE 4: Fallback - NEVER use placeholder like "DETAILS"
        logger.warning(f"⚠️  No valid policyholder name found for doc {document_id}. Using fallback: {default_fallback}")
        self.binding_violations.append({
            'type': 'MISSING_POLICYHOLDER_NAME',
            'document_id': document_id,
            'extracted_data': extracted_data,
            'fallback_used': default_fallback,
        })
        return default_fallback

    def _is_valid_name(self, name: str) -> bool:
        """
        Check if name is valid (not a placeholder or empty).
        
        Returns False for:
        - Empty strings
        - Placeholder patterns: "DETAILS", "[NAME]", "N/A", "TEST", etc.
        - Single character names
        - All uppercase non-words (AAAA, TEST USER, etc.)
        """
        
        if not name or len(name.strip()) == 0:
            return False

        # Reject obvious placeholders
        placeholder_patterns = {
            'DETAILS', '[NAME]', '[POLICYHOLDER]', '{NAME}',
            'N/A', 'N.A.', 'NONE', 'UNKNOWN', 'NAME',
            'TEST', 'TEST USER', 'ADMIN', 'DEMO', 'SAMPLE',
            'JOHN DOE', 'JANE DOE', 'EXAMPLE',
            '-----', '______', '......', 
        }
        
        if name.upper() in placeholder_patterns:
            return False

        # Reject single character
        if len(name) < 2:
            return False

        # Reject if contains suspicious patterns
        if any(p in name.lower() for p in ['placeholder', 'temp', 'sample', 'example', 'test']):
            return False

        # Reject if only non-alphabetic characters (besides spaces and hyphens)
        letters = sum(1 for c in name if c.isalpha())
        if letters == 0:
            return False

        return True

    def format_document_response(
        self,
        document: Dict[str, Any],
        extracted_data: Dict[str, Any],
        ai_report: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Format document for API response with proper data binding.
        
        Ensures:
        - Card title uses real policyholder name
        - No placeholders in critical fields
        - All extracted data properly formatted
        """
        
        # Get proper card title
        card_title = self.get_document_card_title(extracted_data, document.get('id'))

        return {
            'id': document.get('id'),
            'matricule': document.get('matricule'),
            'status': document.get('status'),
            # STRICT: Use real policyholder name, never placeholder
            'card_title': card_title,
            'policyholder': {
                'full_name': card_title,
                'name': extracted_data.get('policyholder_name', 'Unknown'),
                'email': extracted_data.get('email', ''),
                'phone': extracted_data.get('phone', ''),
            },
            'policy': {
                'company': extracted_data.get('insurance_company', ''),
                'number': extracted_data.get('policy_number', ''),
                'start_date': extracted_data.get('policy_start_date', ''),
                'end_date': extracted_data.get('policy_end_date', ''),
                'premium': extracted_data.get('premium_amount', ''),
            },
            'vehicle': {
                'vin': extracted_data.get('vin', ''),
                'license_plate': extracted_data.get('license_plate', ''),
                'make': extracted_data.get('vehicle_make', ''),
                'model': extracted_data.get('vehicle_model', ''),
                'year': extracted_data.get('vehicle_year', ''),
            },
            'ai_analysis': {
                'fraud_score': ai_report.get('fraud_score', 0) if ai_report else None,
                'compliance_score': ai_report.get('compliance_score', 0) if ai_report else None,
                'decision': ai_report.get('final_decision', 'PENDING') if ai_report else 'PENDING',
                'ocr_confidence': ai_report.get('ocr_confidence', 0) if ai_report else None,
            },
            'created_at': document.get('created_at'),
            'updated_at': document.get('updated_at'),
        }

    def validate_extracted_data(
        self,
        extracted_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate that all critical extracted data fields have real values.
        
        Returns:
            {
                'valid': bool,
                'missing_critical_fields': [str],
                'placeholder_fields': [str],
                'warnings': [str],
                'data_quality': 'HIGH' | 'MEDIUM' | 'LOW',
            }
        """
        
        missing = []
        placeholders = []
        warnings = []

        # Critical fields that must exist and be real
        critical_fields = {
            'policyholder_name': 'Policyholder name',
            'insurance_company': 'Insurance company',
            'policy_number': 'Policy number',
            'policy_start_date': 'Policy start date',
            'policy_end_date': 'Policy end date',
        }

        for field, label in critical_fields.items():
            value = extracted_data.get(field, '').strip() if extracted_data.get(field) else ''
            
            if not value:
                missing.append(f'{label} ({field})')
            elif not self._is_valid_name(value) and field.endswith('_name'):
                placeholders.append(f'{label} appears to be placeholder: "{value}"')

        # Warn about concerning patterns
        email = extracted_data.get('email', '').lower()
        if '@test.com' in email or '@example.com' in email:
            warnings.append(f'Suspicious email domain: {email}')

        phone = extracted_data.get('phone', '')
        if phone and 'test' in phone.lower():
            warnings.append(f'Suspicious phone number: {phone}')

        # Determine data quality
        if missing or len(placeholders) > 2:
            quality = 'LOW'
        elif placeholders or warnings:
            quality = 'MEDIUM'
        else:
            quality = 'HIGH'

        return {
            'valid': len(missing) == 0 and len(placeholders) == 0,
            'missing_critical_fields': missing,
            'placeholder_fields': placeholders,
            'warnings': warnings,
            'data_quality': quality,
        }


# Example Usage
if __name__ == '__main__':
    binder = UIDataBinder()

    # Example 1: Good data
    good_data = {
        'policyholder_full_name': 'Ahmed Hassan Mohamed',
        'insurance_company': 'ATLAS ASSURANCE',
        'policy_number': 'POL-2024-123456',
        'email': 'ahmed@company.com',
    }

    title = binder.get_document_card_title(good_data, document_id='DOC-001')
    print(f"✓ Good data title: '{title}'")
    # Expected: "Ahmed Hassan Mohamed"

    # Example 2: Placeholder data - should use fallback
    bad_data = {
        'policyholder_name': 'DETAILS',  # Placeholder!
        'policyholder_full_name': '[NAME]',  # Also placeholder!
        'insurance_company': 'UNKNOWN',
    }

    title = binder.get_document_card_title(bad_data, document_id='DOC-002')
    print(f"✓ Bad data title (should use fallback): '{title}'")
    # Expected: "Unknown Policyholder"

    # Example 3: Missing data - use fallback
    missing_data = {
        'insurance_company': 'ATLAS',
    }

    title = binder.get_document_card_title(missing_data, document_id='DOC-003')
    print(f"✓ Missing data title (should use fallback): '{title}'")
    # Expected: "Unknown Policyholder"

    # Validate extracted data
    validation = binder.validate_extracted_data(good_data)
    print(f"\n✓ Good data validation: {validation['valid']}")
    print(f"  Quality: {validation['data_quality']}")
