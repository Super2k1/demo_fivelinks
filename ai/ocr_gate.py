"""
OCR Quality Gate
Validates OCR output before any LLM processing
Ensures only high-confidence documents proceed to analysis
"""

import re
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class OCRQualityGate:
    """Validates OCR quality and blocks low-confidence documents"""

    # Confidence thresholds
    MIN_OCR_CONFIDENCE = 0.85  # 85% minimum
    AUTO_APPROVE_CONFIDENCE = 0.95  # 95% for auto-approval
    CRITICAL_FIELD_CONFIDENCE = 0.80  # Critical fields must be 80%+

    # Critical fields that must be present and readable
    CRITICAL_FIELDS = {
        "insurance_company",
        "policy_number",
        "policy_date",
        "expiry_date",
        "premium_amount",
        "policyholder_name",
        "vehicle_info",
    }

    # OCR noise patterns (red flags)    
    NOISE_PATTERNS = {
        "excessive_symbols": r'[^a-zA-Z0-9\s\.\,\-/\+\$€£₦₲₴₱฿₡₨₩₪₫₦₱₹৳₮₺₼₾⋄⋅◦○◉●◐◑◒◓◔◕◖◗◘◙◚◛◜◝◞◟◠◡◢◣◤◥',
        "mojibake": r'[\x80-\xFF]{2,}',  # Non-UTF8 sequences
        "repeated_chars": r'(.)\1{5,}',  # Same char 6+ times
        "broken_words": r'\b[a-z]{1}\b',  # Single letter "words"
    }

    # Common critical document blocks (sections we must extract)
    REQUIRED_SECTIONS = {
        "policy_info": r'(?:policy|polic[ée]|apólice|السياسة)',
        "date_info": r'(?:date|fecha|data|تاريخ|issue|expir)',
        "amount_info": r'(?:premium|price|amount|price|montant|cantidad|مبلغ)',
        "policyholder": r'(?:policyholder|name|nom|nombre|اسم)',
    }

    def __init__(self):
        self.confidence_scores = {}
        self.field_confidences = {}
        self.noise_indicators = []

    def validate(self, ocr_text: str, ocr_confidence: float = None, 
                 field_confidences: Dict[str, float] = None) -> Dict:
        """
        Validate OCR quality before proceeding
        
        Args:
            ocr_text: Raw OCR output text
            ocr_confidence: Overall OCR confidence (0-1)
            field_confidences: Dict of field -> confidence scores
            
        Returns:
            {
                'ocr_ok': bool,
                'overall_confidence': float,
                'confidence_level': str (EXCELLENT, GOOD, MARGINAL, POOR),
                'passed_checks': List[str],
                'failed_checks': List[str],
                'noise_detected': List[str],
                'missing_fields': List[str],
                'reason': str,
                'recommended_action': str
            }
        """
        
        self.noise_indicators = []
        failed_checks = []
        passed_checks = []
        missing_fields = []

        # Check 1: Overall OCR Confidence
        if ocr_confidence is None:
            ocr_confidence = self._estimate_confidence(ocr_text)
        
        confidence_check = ocr_confidence >= self.MIN_OCR_CONFIDENCE
        (passed_checks if confidence_check else failed_checks).append(
            f"Overall Confidence: {ocr_confidence:.1%}"
        )

        # Check 2: OCR Noise Detection
        noise_check, noise_found = self._check_noise(ocr_text)
        if noise_check:
            passed_checks.append("Noise Check: Acceptable")
        else:
            failed_checks.append(f"Noise Detected: {', '.join(noise_found)}")
            self.noise_indicators.extend(noise_found)

        # Check 3: Critical Field Presence
        fields_check, missing = self._check_critical_fields(ocr_text)
        if fields_check:
            passed_checks.append(f"Critical Fields: All {len(self.CRITICAL_FIELDS)} present")
        else:
            failed_checks.append(f"Missing Critical Fields: {', '.join(missing)}")
            missing_fields = missing

        # Check 4: Field Confidence Validation
        field_confidence_check = True
        if field_confidences:
            low_confidence_fields = [
                f"{field}: {conf:.0%}"
                for field, conf in field_confidences.items()
                if conf < self.CRITICAL_FIELD_CONFIDENCE
            ]
            if low_confidence_fields:
                field_confidence_check = False
                failed_checks.append(f"Low Field Confidence: {', '.join(low_confidence_fields)}")
            else:
                passed_checks.append(f"Field Confidence: All fields >= {self.CRITICAL_FIELD_CONFIDENCE:.0%}")

        # Check 5: Required Document Sections
        sections_check, sections_found = self._check_required_sections(ocr_text)
        if sections_check:
            passed_checks.append(f"Document Sections: {len(sections_found)}/{len(self.REQUIRED_SECTIONS)} found")
        else:
            failed_checks.append("Required Sections Missing: Incomplete document structure")

        # Determine confidence level
        confidence_level = self._determine_confidence_level(ocr_confidence)

        # Build decision
        ocr_ok = confidence_check and noise_check and fields_check and field_confidence_check and sections_check
        
        # Determine action
        if ocr_confidence < 0.70:
            recommended_action = "BLOCK_AND_REQUEST_RECAPTURE"
            reason = "OCR quality too poor. Document must be re-scanned."
        elif missing_fields or not sections_check:
            recommended_action = "BLOCK_INCOMPLETE"
            reason = f"Critical information missing or unreadable: {', '.join(missing_fields or ['document structure'])}"
        elif self.noise_indicators:
            recommended_action = "MANUAL_REVIEW_OCR"
            reason = f"OCR noise detected. Requires manual verification: {', '.join(self.noise_indicators)}"
        elif ocr_confidence < self.MIN_OCR_CONFIDENCE:
            recommended_action = "MANUAL_VERIFICATION"
            reason = f"OCR confidence {ocr_confidence:.0%} below threshold ({self.MIN_OCR_CONFIDENCE:.0%})"
        elif ocr_confidence >= self.AUTO_APPROVE_CONFIDENCE:
            recommended_action = "PROCEED_NO_VERIFICATION"
            reason = f"Excellent OCR quality ({ocr_confidence:.0%}). Ready for automated processing."
        else:
            recommended_action = "PROCEED_WITH_MONITORING"
            reason = f"OCR quality acceptable ({ocr_confidence:.0%}). Requires standard LLM verification."

        return {
            "ocr_ok": ocr_ok,
            "overall_confidence": ocr_confidence,
            "confidence_level": confidence_level,
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "noise_detected": self.noise_indicators,
            "missing_fields": missing_fields,
            "reason": reason,
            "recommended_action": recommended_action,
            "can_proceed_to_llm": ocr_ok,
            "can_auto_approve": ocr_confidence >= self.AUTO_APPROVE_CONFIDENCE and not missing_fields,
        }

    def _estimate_confidence(self, text: str) -> float:
        """Estimate OCR confidence from text characteristics"""
        if not text or len(text) < 50:
            return 0.5  # Too short, unreliable

        # Count readable words vs noise
        words = text.split()
        readable_words = sum(1 for w in words if len(w) >= 3 and w.isalnum())
        
        confidence = min(0.99, readable_words / len(words)) if words else 0.5
        return max(0.0, confidence)

    def _check_noise(self, text: str) -> Tuple[bool, List[str]]:
        """Check for OCR noise patterns"""
        noise_found = []

        for noise_type, pattern in self.NOISE_PATTERNS.items():
            if re.search(pattern, text):
                noise_found.append(noise_type)

        # Excessive whitespace
        if re.search(r'\n{5,}', text):
            noise_found.append("excessive_whitespace")

        # Mixed character encoding issues
        if any(ord(c) > 127 for c in text if c not in 'éèêëàâäùûüôöçñ'):
            noise_found.append("encoding_issues")

        noise_ok = len(noise_found) == 0
        return noise_ok, noise_found

    def _check_critical_fields(self, text: str) -> Tuple[bool, List[str]]:
        """Check that critical fields are present in text"""
        missing = []

        # Insurance company keywords
        if not re.search(r'(?:insurance|assurance|asegur|保険|شركة|takaful)', text, re.IGNORECASE):
            missing.append("insurance_company")

        # Policy number patterns
        if not re.search(r'(?:policy|polic[ée]|apólice)\s*(?:no|number|num|n[°º]|#)[\s:]*[\w\d\-]{3,}', text, re.IGNORECASE):
            missing.append("policy_number")

        # Date patterns
        if not re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)', text, re.IGNORECASE):
            missing.append("policy_date")

        # Premium/amount
        if not re.search(r'(?:premium|price|amount|montant|coût|costo|цена|سعر)[:\s]*[\$€£₦]?[\s]?[\d,]+', text, re.IGNORECASE):
            missing.append("premium_amount")

        # Policyholder name
        if not re.search(r'(?:name|nom|nombre|اسم)[:\s]+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*', text):
            missing.append("policyholder_name")

        # Vehicle info (for auto insurance)
        if not re.search(r'(?:vehicle|car|auto|voiture|véhicule|automobile|السيارة)', text, re.IGNORECASE):
            missing.append("vehicle_info")

        return len(missing) == 0, missing

    def _check_required_sections(self, text: str) -> Tuple[bool, List[str]]:
        """Check for required document sections"""
        sections_found = []

        for section_name, pattern in self.REQUIRED_SECTIONS.items():
            if re.search(pattern, text, re.IGNORECASE):
                sections_found.append(section_name)

        required_min = len(self.REQUIRED_SECTIONS) - 1  # At least 3 of 4
        return len(sections_found) >= required_min, sections_found

    def _determine_confidence_level(self, confidence: float) -> str:
        """Map confidence score to human-readable level"""
        if confidence >= 0.95:
            return "EXCELLENT"
        elif confidence >= 0.85:
            return "GOOD"
        elif confidence >= 0.70:
            return "MARGINAL"
        else:
            return "POOR"


if __name__ == "__main__":
    # Example usage
    gate = OCRQualityGate()
    
    # Good document
    good_text = """
    ATLAS ASSURANCE
    AUTO INSURANCE POLICY
    
    Policy Number: POL-2024-087654
    Issue Date: 2024-01-15
    Expiry Date: 2025-01-15
    
    Policyholder Name: Farah Bennani
    Premium Amount: 12,500 MAD
    
    Vehicle Information:
    Make/Model: Peugeot 3008
    VIN: 1G1FB1R35D1507962
    """
    
    result = gate.validate(good_text, ocr_confidence=0.96)
    print("Good Document:")
    print(f"  OCR OK: {result['ocr_ok']}")
    print(f"  Confidence: {result['overall_confidence']:.1%}")
    print(f"  Action: {result['recommended_action']}")
    print()
    
    # Poor document
    poor_text = """
    ░░░░ ▓▓▓▓▓
    T3ST 1NS@@RANC€
    POL123
    ######### NOISE #########
    """
    
    result = gate.validate(poor_text, ocr_confidence=0.45)
    print("Poor Document:")
    print(f"  OCR OK: {result['ocr_ok']}")
    print(f"  Confidence: {result['overall_confidence']:.1%}")
    print(f"  Action: {result['recommended_action']}")
    print(f"  Noise: {result['noise_detected']}")
