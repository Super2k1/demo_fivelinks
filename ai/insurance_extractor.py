"""
Advanced Insurance Document Extractor
Extracts detailed information from insurance documents using pattern matching and NLP
"""

import re
from typing import Dict, Any, List, Tuple
import json

class InsuranceDocumentExtractor:
    """Specialized extractor for insurance documents"""
    
    # Insurance company patterns
    INSURANCE_COMPANIES = {
        'atlas': r'(?:atlas\s+assurance|atlas)',
        'allianz': r'(?:allianz)',
        'axa': r'(?:axa)',
        'generali': r'(?:generali)',
        'maroc': r'(?:maroc|assurance\s+maroc)',
        'mamda': r'(?:mamda)',
        'daman': r'(?:daman)',
    }
    
    # Policy number patterns
    POLICY_PATTERNS = {
        'policy_number': r'(?:policy\s*(?:number|no|n°|#)\s*:?\s*)([A-Z0-9\-\/]+)',
        'policy_date': r'(?:policy\s*date|effective\s*date)\s*:?\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{4})',
        'expiry_date': r'(?:expiry\s*date|expiration|expires)\s*:?\s*(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{4})',
        'premium': r'(?:premium|amount\s*due)\s*:?\s*\$?([\d,\.]+)',
        'coverage_amount': r'(?:coverage|sum\s*insured|liability\s*limit)\s*:?\s*\$?([\d,\.]+)',
    }
    
    # Insured person patterns
    INSURED_PATTERNS = {
        'insured_name': r'(?:insured|policyholder|assured)\s*(?:name)?\s*:?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        'insured_address': r'(?:address|location)\s*:?\s*([^,\n]+(?:,\s*[^,\n]+)*)',
    }
    
    # Vehicle patterns (for auto insurance)
    VEHICLE_PATTERNS = {
        'vehicle_make': r'(?:make|manufacturer|brand)\s*:?\s*([A-Z][a-z]+)',
        'vehicle_model': r'(?:model)\s*:?\s*([A-Z0-9][a-z0-9\s]*)',
        'vehicle_year': r'(?:year|manufacturing)\s*:?\s*(19|20)\d{2}',
        'license_plate': r'(?:license\s*plate|registration|plate\s*no)\s*:?\s*([A-Z0-9\-]+)',
        'vin': r'(?:vin|chassis\s*no|serial)\s*:?\s*([A-Z0-9]{17}|[A-Z0-9]{10,})',
    }
    
    # Coverage types
    COVERAGE_TYPES = {
        'liability': r'(?:third\s*party\s*liability|liability\s*insurance)',
        'collision': r'(?:collision\s*coverage|collision)',
        'comprehensive': r'(?:comprehensive|all\s*risk)',
        'property_damage': r'(?:property\s*damage)',
        'bodily_injury': r'(?:bodily\s*injury)',
        'medical': r'(?:medical\s*payments|med\s*pay)',
    }
    
    @staticmethod
    def extract_insurance_company(text: str) -> Tuple[str, float]:
        """Extract insurance company name with confidence"""
        text_lower = text.lower()
        
        for company, pattern in InsuranceDocumentExtractor.INSURANCE_COMPANIES.items():
            if re.search(pattern, text_lower, re.IGNORECASE):
                return company.upper(), 0.95
        
        return "Unknown", 0.0
    
    @staticmethod
    def extract_policy_details(text: str) -> Dict[str, Any]:
        """Extract policy-specific details"""
        details = {}
        
        for field, pattern in InsuranceDocumentExtractor.POLICY_PATTERNS.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                details[field] = matches[0]
        
        return details
    
    @staticmethod
    def extract_insured_information(text: str) -> Dict[str, Any]:
        """Extract insured person information"""
        info = {}
        
        for field, pattern in InsuranceDocumentExtractor.INSURED_PATTERNS.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                info[field] = matches[0]
        
        return info
    
    @staticmethod
    def extract_vehicle_information(text: str) -> Dict[str, Any]:
        """Extract vehicle details from auto insurance"""
        vehicle = {}
        
        for field, pattern in InsuranceDocumentExtractor.VEHICLE_PATTERNS.items():
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                vehicle[field] = matches[0]
        
        return vehicle if vehicle else None
    
    @staticmethod
    def extract_coverage(text: str) -> Dict[str, bool]:
        """Extract coverage types included in policy"""
        coverage = {}
        text_lower = text.lower()
        
        for coverage_type, pattern in InsuranceDocumentExtractor.COVERAGE_TYPES.items():
            coverage[coverage_type] = bool(re.search(pattern, text_lower))
        
        return {k: v for k, v in coverage.items() if v}
    
    @staticmethod
    def extract_all(text: str) -> Dict[str, Any]:
        """Extract all insurance document information"""
        return {
            'insurance_company': InsuranceDocumentExtractor.extract_insurance_company(text)[0],
            'company_confidence': InsuranceDocumentExtractor.extract_insurance_company(text)[1],
            'policy_details': InsuranceDocumentExtractor.extract_policy_details(text),
            'insured_information': InsuranceDocumentExtractor.extract_insured_information(text),
            'vehicle_information': InsuranceDocumentExtractor.extract_vehicle_information(text),
            'coverage_types': InsuranceDocumentExtractor.extract_coverage(text),
        }
