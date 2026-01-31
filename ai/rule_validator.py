"""
Rule-Based Pre-Validation
Strict, deterministic validation BEFORE any LLM processing
No machine learning, no ambiguity - just rules
"""

import re
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class RuleValidator:
    """
    Deterministic rule-based validation
    Rules are applied in order of severity
    First failed rule stops processing
    """

    # Policy date rules (Morocco as default)
    POLICY_WINDOW_DAYS = 365 * 3  # Policies valid for up to 3 years
    POLICY_FUTURE_DAYS = 30  # Can't issue policy more than 30 days in future

    # Policy number format (standard formats)
    POLICY_NUMBER_PATTERNS = {
        "standard": r'^POL-\d{4}-\d{6}$',  # POL-2024-123456
        "compact": r'^[A-Z]{2}\d{8}$',  # AT20240123
        "numeric": r'^[0-9]{8,12}$',  # At least 8 digits
        "alphanumeric": r'^[A-Z0-9]{6,20}$',  # General format
    }

    # Email domain validation
    SUSPICIOUS_EMAIL_DOMAINS = {
        'test.com', 'example.com', 'fake.com', 'demo.com',
        'temp.com', 'invalid.com', 'none.com', 'sample.com',
    }

    # Phone format validation (Morocco: +212 or 0)
    PHONE_PATTERNS = {
        "morocco": r'^(?:\+212|0)[1-9]\d{8}$',
        "international": r'^\+[1-9]\d{1,14}$',
        "generic": r'^[0-9\-\+\(\)\s]{10,20}$',
    }

    # VIN validation (17 characters, specific rules)
    VIN_PATTERN = r'^[A-HJ-NPR-Z0-9]{17}$'  # No I, O, Q

    # License plate patterns (Morocco: ABC1234YY)
    LICENSE_PLATE_PATTERNS = {
        "morocco": r'^[A-Z]{3}\d{4}[A-Z]{2}$',  # ABC1234YY
        "old_morocco": r'^[A-Z]{2}-\d{4,6}$',  # AB-1234
        "generic": r'^[A-Z0-9]{4,10}$',
    }

    # Critical fields that must be present
    REQUIRED_FIELDS = {
        "insurance_company": {"required": True, "severity": "CRITICAL"},
        "policy_number": {"required": True, "severity": "CRITICAL"},
        "policy_start_date": {"required": True, "severity": "CRITICAL"},
        "policy_end_date": {"required": True, "severity": "CRITICAL"},
        "premium_amount": {"required": True, "severity": "CRITICAL"},
        "policyholder_name": {"required": True, "severity": "CRITICAL"},
        "phone": {"required": False, "severity": "HIGH"},
        "email": {"required": False, "severity": "MEDIUM"},
        "vehicle_vin": {"required": False, "severity": "MEDIUM"},
        "license_plate": {"required": False, "severity": "MEDIUM"},
    }

    def __init__(self):
        self.violations = []
        self.warnings = []

    def validate_all(self, extracted_data: Dict) -> Dict:
        """
        Run all validation rules
        Returns on first critical failure
        
        Args:
            extracted_data: Dict with fields like insurance_company, policy_number, etc.
            
        Returns:
            {
                'valid': bool,
                'decision': str ('APPROVED', 'REJECTED', 'HUMAN_REVIEW'),
                'violations': List[Dict with rule, field, reason, severity],
                'warnings': List[str],
                'checks_passed': int,
                'checks_failed': int,
                'stop_reason': str,
            }
        """
        
        self.violations = []
        self.warnings = []
        checks_passed = 0
        checks_failed = 0

        # Rule 1: Check mandatory fields presence
        mandatory_check = self._check_mandatory_fields(extracted_data)
        if not mandatory_check['passed']:
            checks_failed += 1
            self.violations.extend(mandatory_check['violations'])
            return self._build_response(False, 'REJECTED', 
                                       'MISSING_MANDATORY_FIELDS', checks_passed, checks_failed)
        checks_passed += 1

        # Rule 2: Validate policy dates (critical)
        date_check = self._validate_policy_dates(extracted_data)
        if not date_check['passed']:
            checks_failed += 1
            self.violations.append(date_check['violation'])
            return self._build_response(False, 'REJECTED',
                                       'INVALID_POLICY_DATES', checks_passed, checks_failed)
        checks_passed += 1

        # Rule 3: Validate policy number format
        policy_num_check = self._validate_policy_number(extracted_data.get('policy_number'))
        if not policy_num_check['passed']:
            checks_failed += 1
            self.violations.append(policy_num_check['violation'])
            # Policy number format is critical
            return self._build_response(False, 'REJECTED',
                                       'INVALID_POLICY_NUMBER', checks_passed, checks_failed)
        checks_passed += 1

        # Rule 4: Validate email (if provided)
        if extracted_data.get('email'):
            email_check = self._validate_email(extracted_data['email'])
            if not email_check['passed']:
                checks_failed += 1
                if email_check['is_critical']:
                    self.violations.append(email_check['violation'])
                    return self._build_response(False, 'REJECTED',
                                               'INVALID_EMAIL', checks_passed, checks_failed)
                else:
                    self.warnings.append(email_check['violation']['reason'])
            else:
                checks_passed += 1

        # Rule 5: Validate phone (if provided)
        if extracted_data.get('phone'):
            phone_check = self._validate_phone(extracted_data['phone'])
            if not phone_check['passed']:
                checks_failed += 1
                self.warnings.append(phone_check['reason'])
            else:
                checks_passed += 1

        # Rule 6: Validate VIN (if provided)
        if extracted_data.get('vehicle_vin'):
            vin_check = self._validate_vin(extracted_data['vehicle_vin'])
            if not vin_check['passed']:
                checks_failed += 1
                self.warnings.append(vin_check['reason'])
            else:
                checks_passed += 1

        # Rule 7: Validate license plate (if provided)
        if extracted_data.get('license_plate'):
            plate_check = self._validate_license_plate(extracted_data['license_plate'])
            if not plate_check['passed']:
                checks_failed += 1
                self.warnings.append(plate_check['reason'])
            else:
                checks_passed += 1

        # Rule 8: Validate premium amount is reasonable
        premium_check = self._validate_premium(extracted_data.get('premium_amount'))
        if not premium_check['passed']:
            checks_failed += 1
            self.violations.append(premium_check['violation'])
            return self._build_response(False, 'HUMAN_REVIEW',
                                       'SUSPICIOUS_PREMIUM', checks_passed, checks_failed)
        checks_passed += 1

        # Rule 9: Check for date consistency (start before end, not too old)
        consistency_check = self._check_date_consistency(extracted_data)
        if not consistency_check['passed']:
            checks_failed += 1
            self.violations.append(consistency_check['violation'])
            return self._build_response(False, 'REJECTED',
                                       'DATE_INCONSISTENCY', checks_passed, checks_failed)
        checks_passed += 1

        # All rules passed
        return self._build_response(True, 'APPROVED_BY_RULES',
                                   None, checks_passed, checks_failed)

    def _check_mandatory_fields(self, data: Dict) -> Dict:
        """Check that all mandatory fields are present and non-empty"""
        violations = []
        
        for field, rules in self.REQUIRED_FIELDS.items():
            if rules['required']:
                value = data.get(field, '').strip() if isinstance(data.get(field), str) else data.get(field)
                if not value:
                    violations.append({
                        'rule': 'MANDATORY_FIELD',
                        'field': field,
                        'reason': f'Mandatory field missing: {field}',
                        'severity': rules['severity']
                    })
        
        return {'passed': len(violations) == 0, 'violations': violations}

    def _validate_policy_dates(self, data: Dict) -> Dict:
        """Validate policy start and end dates"""
        try:
            start = datetime.strptime(data.get('policy_start_date', ''), '%Y-%m-%d').date()
            end = datetime.strptime(data.get('policy_end_date', ''), '%Y-%m-%d').date()
            today = datetime.now().date()

            # Check: start <= today <= end
            if start > today:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'POLICY_DATES',
                        'field': 'policy_start_date',
                        'reason': f'Policy starts in future ({start}). Today is {today}',
                        'severity': 'CRITICAL'
                    }
                }

            if end < today:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'POLICY_DATES',
                        'field': 'policy_end_date',
                        'reason': f'Policy expired ({end}). Today is {today}',
                        'severity': 'CRITICAL'
                    }
                }

            # Check: reasonable duration
            duration = (end - start).days
            if duration < 30:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'POLICY_DATES',
                        'field': 'policy_dates',
                        'reason': f'Policy duration too short ({duration} days). Minimum 30 days',
                        'severity': 'CRITICAL'
                    }
                }

            if duration > self.POLICY_WINDOW_DAYS:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'POLICY_DATES',
                        'field': 'policy_dates',
                        'reason': f'Policy duration too long ({duration} days). Maximum {self.POLICY_WINDOW_DAYS}',
                        'severity': 'CRITICAL'
                    }
                }

            return {'passed': True}

        except (ValueError, TypeError) as e:
            return {
                'passed': False,
                'violation': {
                    'rule': 'POLICY_DATES',
                    'field': 'policy_dates',
                    'reason': f'Invalid date format: {str(e)}',
                    'severity': 'CRITICAL'
                }
            }

    def _validate_policy_number(self, policy_number: str) -> Dict:
        """Validate policy number format"""
        if not policy_number:
            return {
                'passed': False,
                'violation': {
                    'rule': 'POLICY_NUMBER',
                    'field': 'policy_number',
                    'reason': 'Policy number is empty',
                    'severity': 'CRITICAL'
                }
            }

        policy_number = policy_number.strip().upper()

        # Check against known patterns
        for pattern_name, pattern in self.POLICY_NUMBER_PATTERNS.items():
            if re.match(pattern, policy_number):
                return {'passed': True}

        return {
            'passed': False,
            'violation': {
                'rule': 'POLICY_NUMBER_FORMAT',
                'field': 'policy_number',
                'reason': f'Policy number "{policy_number}" does not match any valid format',
                'severity': 'CRITICAL'
            }
        }

    def _validate_email(self, email: str) -> Dict:
        """Validate email format and domain"""
        email = email.strip().lower()

        # Basic email format
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return {
                'passed': False,
                'is_critical': False,
                'violation': {
                    'rule': 'EMAIL_FORMAT',
                    'field': 'email',
                    'reason': f'Invalid email format: {email}',
                    'severity': 'MEDIUM'
                },
                'reason': f'Invalid email format: {email}'
            }

        # Check for suspicious domains
        domain = email.split('@')[1].lower()
        if domain in self.SUSPICIOUS_EMAIL_DOMAINS:
            return {
                'passed': False,
                'is_critical': True,  # Fake domain is suspicious
                'violation': {
                    'rule': 'SUSPICIOUS_EMAIL_DOMAIN',
                    'field': 'email',
                    'reason': f'Suspicious email domain: {domain}',
                    'severity': 'HIGH'
                },
                'reason': f'Suspicious email domain: {domain}'
            }

        return {'passed': True}

    def _validate_phone(self, phone: str) -> Dict:
        """Validate phone number format"""
        phone = phone.strip().replace(' ', '').replace('-', '')

        # Check against known patterns
        for pattern_name, pattern in self.PHONE_PATTERNS.items():
            if re.match(pattern, phone):
                return {'passed': True, 'reason': ''}

        return {
            'passed': False,
            'reason': f'Phone number "{phone}" does not match valid format'
        }

    def _validate_vin(self, vin: str) -> Dict:
        """Validate Vehicle Identification Number"""
        vin = vin.strip().upper()

        if not re.match(self.VIN_PATTERN, vin):
            return {
                'passed': False,
                'reason': f'Invalid VIN: {vin}. Must be 17 alphanumeric characters (no I, O, Q)'
            }

        return {'passed': True, 'reason': ''}

    def _validate_license_plate(self, plate: str) -> Dict:
        """Validate license plate format"""
        plate = plate.strip().upper().replace(' ', '')

        # Check against known patterns
        for pattern_name, pattern in self.LICENSE_PLATE_PATTERNS.items():
            if re.match(pattern, plate):
                return {'passed': True, 'reason': ''}

        return {
            'passed': False,
            'reason': f'Invalid license plate format: {plate}'
        }

    def _validate_premium(self, premium_str: str) -> Dict:
        """
        Validate premium amount is reasonable
        Morocco: 500-80,000 MAD/year
        """
        if not premium_str:
            return {
                'passed': False,
                'violation': {
                    'rule': 'PREMIUM_AMOUNT',
                    'field': 'premium_amount',
                    'reason': 'Premium amount is missing',
                    'severity': 'CRITICAL'
                }
            }

        # Extract numeric value
        premium_str = str(premium_str).replace('MAD', '').replace('$', '').strip()
        try:
            premium = float(premium_str.replace(',', ''))
        except ValueError:
            return {
                'passed': False,
                'violation': {
                    'rule': 'PREMIUM_AMOUNT',
                    'field': 'premium_amount',
                    'reason': f'Premium amount not numeric: {premium_str}',
                    'severity': 'CRITICAL'
                }
            }

        # Moroccan market: 500-80,000 MAD
        if premium < 500:
            return {
                'passed': False,
                'violation': {
                    'rule': 'PREMIUM_AMOUNT',
                    'field': 'premium_amount',
                    'reason': f'Premium suspiciously low: {premium} MAD (min: 500 MAD)',
                    'severity': 'CRITICAL'
                }
            }

        if premium > 80000:
            return {
                'passed': False,
                'violation': {
                    'rule': 'PREMIUM_AMOUNT',
                    'field': 'premium_amount',
                    'reason': f'Premium suspiciously high: {premium} MAD (max: 80,000 MAD)',
                    'severity': 'CRITICAL'
                }
            }

        return {'passed': True}

    def _check_date_consistency(self, data: Dict) -> Dict:
        """Check for date consistency and tampering signs"""
        try:
            start = datetime.strptime(data.get('policy_start_date', ''), '%Y-%m-%d')
            end = datetime.strptime(data.get('policy_end_date', ''), '%Y-%m-%d')

            # Start must be before end
            if start >= end:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'DATE_CONSISTENCY',
                        'field': 'policy_dates',
                        'reason': 'Policy start date is after or equal to end date (reversed)',
                        'severity': 'CRITICAL'
                    }
                }

            # Check if dates are suspiciously round (sign of template reuse)
            if start.day == 1 and end.day == 1:
                # This is okay, common pattern

                pass

            # Check for impossible scenarios (e.g., renewal > 3 years apart)
            delta = (end - start).days
            if delta < 30 or delta > 1095:
                return {
                    'passed': False,
                    'violation': {
                        'rule': 'DATE_CONSISTENCY',
                        'field': 'policy_dates',
                        'reason': f'Policy duration unrealistic: {delta} days',
                        'severity': 'CRITICAL'
                    }
                }

            return {'passed': True}

        except Exception as e:
            return {
                'passed': False,
                'violation': {
                    'rule': 'DATE_CONSISTENCY',
                    'field': 'policy_dates',
                    'reason': f'Error checking date consistency: {str(e)}',
                    'severity': 'CRITICAL'
                }
            }

    def _build_response(self, valid: bool, decision: str, stop_reason: str,
                       checks_passed: int, checks_failed: int) -> Dict:
        """Build validation response"""
        return {
            'valid': valid,
            'decision': decision,
            'violations': self.violations,
            'warnings': self.warnings,
            'checks_passed': checks_passed,
            'checks_failed': checks_failed,
            'stop_reason': stop_reason,
            'total_checks': checks_passed + checks_failed,
        }


if __name__ == "__main__":
    # Example usage
    validator = RuleValidator()

    # Good data
    good_data = {
        'insurance_company': 'ATLAS ASSURANCE',
        'policy_number': 'POL-2024-087654',
        'policy_start_date': '2024-01-15',
        'policy_end_date': '2025-01-15',
        'premium_amount': '12500 MAD',
        'policyholder_name': 'Farah Bennani',
        'phone': '+212661234567',
        'email': 'farah@example.com',
        'vehicle_vin': '1G1FB1R35D1507962',
        'license_plate': 'ABC1234YY',
    }

    result = validator.validate_all(good_data)
    print("Good Data Result:")
    print(f"  Valid: {result['valid']}")
    print(f"  Decision: {result['decision']}")
    print(f"  Checks: {result['checks_passed']} passed, {result['checks_failed']} failed")
    print()

    # Bad data
    bad_data = {
        'insurance_company': 'UNKNOWN COMPANY',
        'policy_number': 'POL123',
        'policy_start_date': '2023-01-15',
        'policy_end_date': '2023-01-10',  # End before start!
        'premium_amount': '50 MAD',  # Too low
        'policyholder_name': 'TEST USER',
        'email': 'test@test.com',
    }

    result = validator.validate_all(bad_data)
    print("Bad Data Result:")
    print(f"  Valid: {result['valid']}")
    print(f"  Decision: {result['decision']}")
    print(f"  Stop Reason: {result['stop_reason']}")
    print(f"  Violations: {len(result['violations'])}")
    for v in result['violations']:
        print(f"    - {v['field']}: {v['reason']}")
