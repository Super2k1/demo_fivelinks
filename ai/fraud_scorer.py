"""
Fraud Scoring Engine
Strict rule-based fraud detection (0-100 score)
Detects patterns without relying on ML or LLM
False negatives are worse than false positives
"""

import re
from datetime import datetime
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class FraudScorer:
    """
    Fraud scoring system (0-100)
    
    Score Ranges:
    - 0-29: Low Risk (may proceed)
    - 30-59: Medium Risk (human review required)
    - 60-100: High Risk (rejected)
    """

    # Scoring rules (each adds to total)
    SCORE_THRESHOLDS = {
        'low_risk': 30,
        'medium_risk': 60,
        'high_risk': 100,
    }

    # Suspicious indicators by category
    INDICATORS = {
        'date_issues': {
            'reversed_dates': 25,  # End before start
            'future_issue_date': 20,  # Policy issued in future
            'suspicious_alignment': 10,  # Start/end on round numbers
            'very_old_document': 15,  # From years ago
        },
        'email_domain_issues': {
            'fake_domain': 30,  # test.com, example.com, etc.
            'free_email_corporate': 10,  # @gmail.com for corporate entity
            'typo_domain': 20,  # Likely typo (atlsa.com vs atlas.com)
        },
        'contact_mismatch': {
            'phone_not_morocco': 15,  # Not +212
            'email_phone_mismatch': 20,  # Email one country, phone another
            'generic_contact': 5,  # Generic contact info
        },
        'template_reuse': {
            'generic_name': 25,  # TEST USER, ADMIN, etc.
            'duplicate_blanks': 20,  # Multiple ######## or ___
            'placeholder_text': 30,  # [NAME], {EMAIL}, etc.
            'sample_data': 35,  # john.doe@example.com
        },
        'insurer_issues': {
            'unknown_insurer': 40,  # Not in database
            'typo_insurer': 25,  # ATLAS ASSURANCE vs ATLAS ASURANCE
            'suspicious_insurer': 30,  # Name seems fake
        },
        'document_issues': {
            'edited_dates': 30,  # Signs of tampering
            'inconsistent_fonts': 15,  # Different text styles (OCR artifact?)
            'missing_watermark': 10,  # Official docs have watermarks
        },
        'price_issues': {
            'suspiciously_low': 25,  # <500 MAD
            'suspiciously_high': 20,  # >80,000 MAD
            'round_number': 5,  # Nice round number (5000, 10000)
        },
    }

    # Known good insurers (Morocco)
    LEGITIMATE_INSURERS = {
        'ATLAS ASSURANCE', 'ATLAS',
        'ALLIANZ', 'ALLIANZ MAROC',
        'AXA', 'AXA MAROC',
        'GENERALI', 'GENERALI MAROC',
        'MAROC ASSURANCE',
        'MAMDA',
        'DAMAN',
        'CNIA SAADA',
        'RMA WATANIYA',
        'SAHAM', 'SAHAM ASSURANCE',
    }

    # Known suspicious names
    SUSPICIOUS_NAMES = {
        'TEST USER', 'ADMIN', 'DEMO USER', 'USER', 'UNKNOWN',
        'N/A', 'N.A.', 'NONE', 'SAMPLE', 'EXAMPLE',
        'JOHN DOE', 'JANE DOE', 'TEST', 'ADMIN USER',
    }

    # Broken/corrupted words (common OCR errors or fraud indicators)
    BROKEN_WORDS = {
        'vaird', 'endd', 'startd', 'insurnace', 'assurnce',
        'assurannce', 'polic', 'pocy', 'polcy',
    }

    # Unusual/suspicious characters that shouldn't appear in official documents
    UNUSUAL_CHARS = {'@', '¥', '|', '!', '€', '¢', '£', '©', '®', '™', '°'}

    # Fake/test email domains
    FAKE_DOMAINS = {
        'test.com', 'example.com', 'example.org', 'example.net',
        'fake.com', 'fake.org', 'test.org', 'test.net',
        'demo.com', 'demo.org', 'demo.net',
        'sample.com', 'sample.org', 'sample.net',
        'invalid.com', 'invalid.org', 'invalid.net',
        'localhost', 'example.co.uk', 'example.de',
        'example.fr', 'example.it', 'example.es',
    }

    def __init__(self):
        self.score = 0
        self.signals = []
        self.details = {}

    def score_document(self, extracted_data: Dict, ocr_text: str = '') -> Dict:
        """
        Score document for fraud
        
        Args:
            extracted_data: Dict with insurance document fields
            ocr_text: Raw OCR text (for additional checks)
            
        Returns:
            {
                'fraud_score': 0-100,
                'risk_level': 'LOW' | 'MEDIUM' | 'HIGH',
                'fraud_signals': List[Dict with signal details],
                'recommendation': 'APPROVE' | 'REVIEW' | 'REJECT',
                'confidence': float (0-1),
                'details': Dict with scoring breakdown
            }
        """
        
        self.score = 0
        self.signals = []
        self.details = {}

        # Check 1: Date Issues (25 points max)
        self._check_date_issues(extracted_data)

        # Check 2: Email Domain Issues (30 points max)
        self._check_email_issues(extracted_data)

        # Check 3: Contact Mismatch (20 points max)
        self._check_contact_issues(extracted_data)

        # Check 4: Template Reuse / Generic Data (35 points max)
        self._check_template_reuse(extracted_data)

        # Check 5: Insurer Issues (40 points max)
        self._check_insurer_issues(extracted_data)

        # Check 6: Document Editing Signs (30 points max)
        self._check_document_issues(ocr_text)

        # Check 6.5: Formatting & Corruption (NEW - strict requirement)
        # Typos in insurer, broken words, mixed formatting, unusual characters
        self._check_formatting_and_corruption(ocr_text)
        # Check insurer name - supports multiple field names
        insurer_name = (
            extracted_data.get('insurer_name') or 
            extracted_data.get('insurance_company') or 
            extracted_data.get('issuer') or 
            ''
        )
        self._check_insurer_typos(insurer_name)

        # Check 7: Price Issues (25 points max)
        self._check_price_issues(extracted_data)

        # Cap score at 100
        final_score = min(100, self.score)

        # Determine risk level
        if final_score < self.SCORE_THRESHOLDS['low_risk']:
            risk_level = 'LOW'
            recommendation = 'APPROVE'
            confidence = 0.9
        elif final_score < self.SCORE_THRESHOLDS['medium_risk']:
            risk_level = 'MEDIUM'
            recommendation = 'REVIEW'
            confidence = 0.7
        else:
            risk_level = 'HIGH'
            recommendation = 'REJECT'
            confidence = 0.95

        return {
            'fraud_score': final_score,
            'risk_level': risk_level,
            'fraud_signals': self.signals,
            'recommendation': recommendation,
            'confidence': confidence,
            'details': self.details,
            'num_signals': len(self.signals),
        }

    def _add_signal(self, category: str, signal_type: str, points: int, reason: str):
        """Add a fraud signal"""
        self.score += points
        self.signals.append({
            'category': category,
            'signal': signal_type,
            'points': points,
            'reason': reason,
        })
        
        if category not in self.details:
            self.details[category] = []
        self.details[category].append({
            'signal': signal_type,
            'points': points,
            'reason': reason,
        })

    def _check_date_issues(self, data: Dict):
        """Check for date-related fraud indicators"""
        try:
            start = datetime.strptime(data.get('policy_start_date', ''), '%Y-%m-%d')
            end = datetime.strptime(data.get('policy_end_date', ''), '%Y-%m-%d')
            today = datetime.now()

            # Reversed dates (CRITICAL)
            if start >= end:
                self._add_signal('date_issues', 'reversed_dates',
                               self.INDICATORS['date_issues']['reversed_dates'],
                               'Policy ends before it starts - clear sign of tampering')

            # Future issue date
            if start > today:
                self._add_signal('date_issues', 'future_issue_date',
                               self.INDICATORS['date_issues']['future_issue_date'],
                               'Policy dated in future - impossible')

            # Suspicious alignment (round numbers - template sign)
            if start.day == 1 and end.day == 1 and (end - start).days == 365:
                self._add_signal('date_issues', 'suspicious_alignment',
                               self.INDICATORS['date_issues']['suspicious_alignment'],
                               'Perfectly round dates suggest template reuse')

            # Very old document
            document_age = (today - start).days
            if document_age > 365 * 3:
                self._add_signal('date_issues', 'very_old_document',
                               self.INDICATORS['date_issues']['very_old_document'],
                               f'Document from {document_age // 365} years ago - may be expired/reused')

        except (ValueError, TypeError):
            pass  # Invalid dates handled by rule validator

    def _check_email_issues(self, data: Dict):
        """Check email for fraud indicators"""
        email = data.get('email', '').strip().lower()
        if not email:
            return

        # Extract domain
        if '@' not in email:
            return

        domain = email.split('@')[1]

        # Fake domain
        if domain in self.FAKE_DOMAINS:
            self._add_signal('email_domain_issues', 'fake_domain',
                           self.INDICATORS['email_domain_issues']['fake_domain'],
                           f'Fake domain detected: {domain}')

        # Free email for corporate entity
        if domain in ['gmail.com', 'hotmail.com', 'yahoo.com', 'outlook.com']:
            company = data.get('insurance_company', '').upper()
            if company not in self.SUSPICIOUS_NAMES:  # Real company, not test
                self._add_signal('email_domain_issues', 'free_email_corporate',
                               self.INDICATORS['email_domain_issues']['free_email_corporate'],
                               f'Corporate {company} using free email ({domain})')

        # Possible typo (edit distance)
        if self._is_likely_typo(domain):
            self._add_signal('email_domain_issues', 'typo_domain',
                           self.INDICATORS['email_domain_issues']['typo_domain'],
                           f'Likely typo in domain: {domain}')

    def _check_contact_issues(self, data: Dict):
        """Check for contact information mismatches"""
        phone = data.get('phone', '').strip()
        email = data.get('email', '').strip()

        # Phone not Moroccan
        if phone and not phone.startswith(('+212', '0')):
            self._add_signal('contact_mismatch', 'phone_not_morocco',
                           self.INDICATORS['contact_mismatch']['phone_not_morocco'],
                           f'Phone {phone} is not Moroccan (+212 or 0)')

        # Email/phone country mismatch
        if phone and email:
            email_domain = email.split('@')[1] if '@' in email else ''
            if email_domain.endswith('.ma'):  # Morocco
                if not phone.startswith(('+212', '0')):
                    self._add_signal('contact_mismatch', 'email_phone_mismatch',
                                   self.INDICATORS['contact_mismatch']['email_phone_mismatch'],
                                   'Email is .ma (Morocco) but phone is not Moroccan')

        # Generic contact info
        if email == 'contact@example.com' or phone == '0000000000':
            self._add_signal('contact_mismatch', 'generic_contact',
                           self.INDICATORS['contact_mismatch']['generic_contact'],
                           'Generic contact information provided')

    def _check_template_reuse(self, data: Dict):
        """Check for signs of template reuse or generic data"""
        name = data.get('policyholder_name', '').strip().upper()
        address = data.get('address', '').strip()
        email = data.get('email', '').strip()

        # Suspicious names
        if name in self.SUSPICIOUS_NAMES:
            self._add_signal('template_reuse', 'generic_name',
                           self.INDICATORS['template_reuse']['generic_name'],
                           f'Suspicious placeholder name: {name}')

        # Placeholder text patterns
        if re.search(r'\[.+?\]|\{.+?\}|___+|#+', name or address or email):
            self._add_signal('template_reuse', 'placeholder_text',
                           self.INDICATORS['template_reuse']['placeholder_text'],
                           'Placeholder text detected ([NAME], {EMAIL}, ###, etc.)')

        # Sample data pattern
        if re.search(r'john\.?doe|jane\.?doe|test\.|sample\.', email or name, re.IGNORECASE):
            self._add_signal('template_reuse', 'sample_data',
                           self.INDICATORS['template_reuse']['sample_data'],
                           'Sample/test data detected (john.doe, etc.)')

        # Duplicate blanks/placeholders
        if (name.count('_') > 2 or name.count('#') > 2 or
            (address and (address.count('_') > 3 or address.count('#') > 3))):
            self._add_signal('template_reuse', 'duplicate_blanks',
                           self.INDICATORS['template_reuse']['duplicate_blanks'],
                           'Multiple blank fields suggest incomplete template')

    def _check_insurer_issues(self, data: Dict):
        """Check insurance company for fraud indicators"""
        insurer = data.get('insurance_company', '').strip().upper()

        if not insurer:
            return

        # Unknown insurer
        if insurer not in self.LEGITIMATE_INSURERS:
            # Check for typo
            if self._is_likely_typo(insurer, list(self.LEGITIMATE_INSURERS)):
                self._add_signal('insurer_issues', 'typo_insurer',
                               self.INDICATORS['insurer_issues']['typo_insurer'],
                               f'Possible typo: "{insurer}"')
            else:
                self._add_signal('insurer_issues', 'unknown_insurer',
                               self.INDICATORS['insurer_issues']['unknown_insurer'],
                               f'Unknown insurer: {insurer}')

        # Suspicious insurer names
        if any(word in insurer for word in ['UNLIMITED', 'GUARANTEED', 'BEST', 'SUPREME', 'ROYAL']):
            self._add_signal('insurer_issues', 'suspicious_insurer',
                           self.INDICATORS['insurer_issues']['suspicious_insurer'],
                           f'Suspiciously named insurer: {insurer}')

    def _check_document_issues(self, ocr_text: str):
        """Check OCR text for signs of document editing"""
        if not ocr_text:
            return

        # Signs of edited/tampered dates
        if re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}.*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}.*\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', ocr_text):
            # Multiple dates close together
            self._add_signal('document_issues', 'edited_dates',
                           self.INDICATORS['document_issues']['edited_dates'],
                           'Multiple date occurrences suggest possible editing')

        # Inconsistent fonts/formatting (harder to detect from OCR)
        # This would typically require PDF-level analysis
        # For now, flag if OCR shows formatting artifacts
        if re.search(r'\s{5,}|\n{3,}', ocr_text):
            self._add_signal('document_issues', 'inconsistent_fonts',
                           self.INDICATORS['document_issues']['inconsistent_fonts'],
                           'Unusual spacing/formatting detected')

    def _check_price_issues(self, data: Dict):
        """Check premium for suspiciously low/high amounts"""
        premium_str = data.get('premium_amount', '')
        if not premium_str:
            return

        try:
            # Extract numeric value
            premium_str = str(premium_str).replace('MAD', '').replace('$', '').strip()
            premium = float(premium_str.replace(',', ''))

            # Suspiciously low (< 500 MAD)
            if premium < 500:
                self._add_signal('price_issues', 'suspiciously_low',
                               self.INDICATORS['price_issues']['suspiciously_low'],
                               f'Premium extremely low: {premium} MAD (typical: 5000-20000 MAD)')

            # Suspiciously high (> 80000 MAD)
            elif premium > 80000:
                self._add_signal('price_issues', 'suspiciously_high',
                               self.INDICATORS['price_issues']['suspiciously_high'],
                               f'Premium extremely high: {premium} MAD (typical: 5000-20000 MAD)')

            # Round number (possible sign of template)
            elif premium % 5000 == 0:
                self._add_signal('price_issues', 'round_number',
                               self.INDICATORS['price_issues']['round_number'],
                               f'Premium is suspiciously round: {premium} MAD')

        except (ValueError, TypeError):
            pass

    def _check_formatting_and_corruption(self, text: str):
        """
        STRICT REQUIREMENT: Detect mixed/corrupted formatting, broken words, unusual characters
        These are strong indicators of fraud or OCR problems
        """
        if not text:
            return

        # Check for unusual characters that shouldn't be in insurance docs
        unusual_found = []
        for char in text:
            if char in self.UNUSUAL_CHARS:
                unusual_found.append(char)
        
        if unusual_found:
            self._add_signal('document_issues', 'unusual_characters',
                           10,
                           f'Found suspicious characters: {", ".join(set(unusual_found))}')

        # Check for broken words (OCR artifacts or corruption)
        words_lower = text.lower().split()
        broken_count = 0
        for word in words_lower:
            # Remove punctuation for matching
            clean_word = ''.join(c for c in word if c.isalnum())
            if clean_word in self.BROKEN_WORDS and len(clean_word) > 2:
                broken_count += 1
        
        if broken_count > 0:
            self._add_signal('document_issues', 'broken_words',
                           min(15, broken_count * 5),
                           f'Found {broken_count} broken/corrupted words (OCR artifact or tampering)')

        # Check for excessive mixed case (TOoL instead of TOOL)
        # Important: Check ORIGINAL text for case, not lowercased version
        words_original = text.split()
        mixed_case_words = 0
        for word in words_original:
            if len(word) > 3:
                # Count case changes in the original word
                case_changes = 0
                for i in range(len(word)-1):
                    if word[i].isalpha() and word[i+1].isalpha():
                        if word[i].isupper() != word[i+1].isupper():
                            case_changes += 1
                
                # Unusual number of case changes = corrupted (>2 changes)
                if case_changes > 2:
                    mixed_case_words += 1
        
        if mixed_case_words > 0:
            self._add_signal('document_issues', 'mixed_formatting',
                           10,
                           f'Detected mixed/corrupted formatting in {mixed_case_words} words')

    def _check_insurer_typos(self, insurer: str):
        """
        STRICT REQUIREMENT: Detect typos in insurer names
        Examples: 'ATLAS ASSURANNE MARCO' instead of 'ATLAS ASSURANCE MAROC'
        Handles country suffixes (MAROC, MARCO, MOROCCO, MAROCCO, etc.)
        """
        if not insurer:
            return

        insurer_upper = insurer.strip().upper()
        
        # Remove common country suffixes to avoid distance inflation
        # Variants: MAROC, MARCO, MOROCCO, MAROCCO, MARROC, MAROKO, MARUKA
        country_suffixes = [
            'MAROC', 'MARCO', 'MOROCCO', 'MAROCCO', 'MARROC', 'MAROKO',
            'MARUKA', ' MA', ' MAR'
        ]
        
        insurer_clean = insurer_upper
        for suffix in country_suffixes:
            if insurer_clean.endswith(suffix):
                insurer_clean = insurer_clean[:-len(suffix)].strip()
                break
        
        # Check against all legitimate insurers for typos
        for legit in self.LEGITIMATE_INSURERS:
            legit_upper = legit.upper()
            
            # Exact match = good
            if insurer_clean == legit_upper or insurer_upper == legit_upper:
                return
            
            # Check edit distance for typos
            distance = self._levenshtein_distance(insurer_clean, legit_upper)
            
            # If very similar (1-3 characters different), it's likely a typo
            if 1 <= distance <= 3:
                self._add_signal('insurer_issues', 'typo_insurer',
                               self.INDICATORS['insurer_issues']['typo_insurer'],
                               f'Typo detected: "{insurer}" vs "{legit}" (distance: {distance})')
                return

    def _is_likely_typo(self, text: str, candidates: List[str] = None) -> bool:
        """
        Simple edit distance check
        Returns True if text is likely a typo of a known value
        """
        if not candidates:
            candidates = list(self.LEGITIMATE_INSURERS)

        text_lower = text.lower()

        for candidate in candidates:
            candidate_lower = candidate.lower()

            # Simple check: same first 3 chars
            if len(text_lower) >= 3 and len(candidate_lower) >= 3:
                if text_lower[:3] == candidate_lower[:3]:
                    # Possible typo
                    edit_distance = self._levenshtein_distance(text_lower, candidate_lower)
                    if edit_distance <= 2:  # Max 2 character differences
                        return True

        return False

    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        """Calculate Levenshtein distance between two strings"""
        if len(s1) < len(s2):
            return FraudScorer._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]


if __name__ == "__main__":
    # Example usage
    scorer = FraudScorer()

    # Good document
    good_data = {
        'insurance_company': 'ATLAS ASSURANCE',
        'policy_number': 'POL-2024-087654',
        'policy_start_date': '2024-01-15',
        'policy_end_date': '2025-01-15',
        'premium_amount': '12500 MAD',
        'policyholder_name': 'Farah Bennani',
        'phone': '+212661234567',
        'email': 'farah@bennani.ma',
        'address': 'Casablanca, Morocco',
    }

    result = scorer.score_document(good_data)
    print("Good Document Fraud Score:")
    print(f"  Score: {result['fraud_score']}/100")
    print(f"  Risk: {result['risk_level']}")
    print(f"  Recommendation: {result['recommendation']}")
    print()

    # Fraudulent document
    fraud_data = {
        'insurance_company': 'UNKNOWN INSURANCE CO',
        'policy_number': 'POL123',
        'policy_start_date': '2023-12-25',
        'policy_end_date': '2023-06-15',  # End before start!
        'premium_amount': '50 MAD',  # Suspiciously low
        'policyholder_name': 'TEST USER',
        'phone': '+44701234567',  # UK phone, not Morocco
        'email': 'test@test.com',
        'address': 'Test Street, Unknown City',
    }

    result = scorer.score_document(fraud_data)
    print("Fraudulent Document Fraud Score:")
    print(f"  Score: {result['fraud_score']}/100")
    print(f"  Risk: {result['risk_level']}")
    print(f"  Recommendation: {result['recommendation']}")
    print(f"  Signals: {result['num_signals']}")
    for signal in result['fraud_signals']:
        print(f"    - {signal['signal']}: +{signal['points']} ({signal['reason']})")
