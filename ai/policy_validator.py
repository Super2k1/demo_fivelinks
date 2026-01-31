"""
Insurance Policy Validation System

Comprehensive validation for insurance documents including:
- Policy date validation (expiry > issue date, expiry > today)
- VIN format validation (17 alphanumeric, no I/O/Q)
- License plate format validation
- Premium and coverage amount consistency checks
- Email and personal information validation
- Fraud risk assessment
"""

import re
from datetime import datetime, date
from typing import Dict, List, Tuple, Any
import logging

logger = logging.getLogger(__name__)


class ValidationResult:
    """Structured validation result"""
    
    def __init__(self, 
                 policy_number: str = None,
                 client_name: str = None,
                 status: str = "pending",  # approved, rejected, manual_review
                 risk_level: str = "low",  # low, medium, high
                 reasons: List[str] = None,
                 next_action: str = None):
        self.policy_number = policy_number
        self.client_name = client_name
        self.status = status
        self.risk_level = risk_level
        self.reasons = reasons or []
        self.next_action = next_action or self._determine_next_action()
    
    def _determine_next_action(self) -> str:
        """Determine recommended next action"""
        if self.status == "approved":
            return "Process document immediately"
        elif self.status == "rejected":
            return "Reject application - Send rejection letter"
        elif self.status == "manual_review":
            return "Flag for manual review by compliance officer"
        return "Pending review"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'policy_number': self.policy_number,
            'client_name': self.client_name,
            'status': self.status,
            'risk_level': self.risk_level,
            'reasons': self.reasons,
            'next_action': self.next_action,
        }
    
    def add_reason(self, reason: str):
        """Add a validation reason"""
        if reason not in self.reasons:
            self.reasons.append(reason)


class PolicyValidator:
    """Main policy validation engine"""
    
    # Constants for validation
    VIN_PATTERN = re.compile(r'^[A-HJ-NPR-Z0-9]{17}$')  # No I, O, Q
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    PHONE_PATTERN = re.compile(r'^[\d\s\-\+\(\)]{10,20}$')
    
    # Reasonable ranges for validation
    MIN_PREMIUM = 100  # Minimum annual premium
    MAX_PREMIUM = 50000  # Maximum annual premium
    MIN_COVERAGE = 1000  # Minimum coverage amount
    MAX_COVERAGE = 10000000  # Maximum coverage amount
    
    def __init__(self, policy_data: Dict[str, Any]):
        """
        Initialize validator with policy data
        
        Args:
            policy_data: Dictionary containing extracted policy information
        """
        self.data = policy_data
        self.result = ValidationResult()
        self.critical_issues = []
        self.warnings = []
    
    def validate(self) -> ValidationResult:
        """
        Run all validations and return structured result
        
        Returns:
            ValidationResult object with status, risk level, and reasons
        """
        logger.info(f"Starting validation for policy: {self.data.get('policy_number')}")
        
        # Extract basic info
        self.result.policy_number = self.data.get('policy_details', {}).get('policy_number')
        self.result.client_name = self.data.get('client_name') or self.data.get('policyholder_name')
        
        # Run all validation checks
        self._validate_policy_dates()
        self._validate_policy_expiry()
        self._validate_vehicle_info()
        self._validate_premium_coverage()
        self._validate_contact_info()
        self._assess_fraud_risk()
        
        # Determine final status and risk level
        self._determine_status_and_risk()
        
        logger.info(f"Validation complete. Status: {self.result.status}, Risk: {self.result.risk_level}")
        return self.result
    
    def _validate_policy_dates(self):
        """Validate policy issue and expiry dates"""
        policy_details = self.data.get('policy_details', {})
        issue_date_str = policy_details.get('policy_date') or policy_details.get('issue_date')
        expiry_date_str = policy_details.get('expiry_date')
        
        if not issue_date_str or not expiry_date_str:
            self.result.add_reason("⚠ Missing issue date or expiry date")
            return
        
        try:
            # Parse dates (handle multiple formats)
            issue_date = self._parse_date(issue_date_str)
            expiry_date = self._parse_date(expiry_date_str)
            
            if not issue_date or not expiry_date:
                self.result.add_reason("⚠ Could not parse policy dates")
                return
            
            # Check: expiry date must be after issue date
            if expiry_date <= issue_date:
                self.critical_issues.append(
                    f"❌ Policy expiry date ({expiry_date.date()}) is before or equal to issue date ({issue_date.date()})"
                )
                self.result.add_reason("❌ Date Inconsistency: Expiry before issue date")
                return
            
            # Check: issue date should not be in the future
            if issue_date > datetime.now():
                self.warnings.append(f"⚠ Issue date ({issue_date.date()}) is in the future")
                self.result.add_reason("⚠ Issue date is in the future")
            
            # Success
            self.result.add_reason(f"✓ Policy dates valid (Issued: {issue_date.date()}, Expires: {expiry_date.date()})")
            
        except Exception as e:
            logger.error(f"Error parsing dates: {str(e)}")
            self.result.add_reason(f"⚠ Error validating dates: {str(e)}")
    
    def _validate_policy_expiry(self):
        """Check if policy is expired"""
        policy_details = self.data.get('policy_details', {})
        expiry_date_str = policy_details.get('expiry_date')
        
        if not expiry_date_str:
            return
        
        try:
            expiry_date = self._parse_date(expiry_date_str)
            if not expiry_date:
                return
            
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            expiry_normalized = expiry_date.replace(hour=0, minute=0, second=0, microsecond=0)
            
            if expiry_normalized < today:
                self.critical_issues.append(
                    f"❌ EXPIRED POLICY: Expiration date {expiry_date.date()} is in the past"
                )
                self.result.add_reason(f"❌ EXPIRED: Policy expired on {expiry_date.date()}")
                return
            
            # Check if expiring soon (within 30 days)
            days_until_expiry = (expiry_normalized - today).days
            if days_until_expiry <= 30 and days_until_expiry > 0:
                self.warnings.append(
                    f"⚠ Policy expiring soon: {days_until_expiry} days remaining"
                )
                self.result.add_reason(f"⚠ Policy expiring in {days_until_expiry} days")
            elif days_until_expiry > 0:
                self.result.add_reason(f"✓ Policy valid until {expiry_date.date()} ({days_until_expiry} days)")
            
        except Exception as e:
            logger.error(f"Error validating expiry: {str(e)}")
    
    def _validate_vehicle_info(self):
        """Validate VIN and license plate formats"""
        vehicle_info = self.data.get('vehicle_information', {})
        vin = vehicle_info.get('vin')
        license_plate = vehicle_info.get('license_plate')
        
        vin_valid = False
        plate_valid = False
        
        # Validate VIN
        if vin:
            # Clean VIN (remove spaces and hyphens)
            clean_vin = vin.replace(' ', '').replace('-', '').upper()
            
            if self.VIN_PATTERN.match(clean_vin):
                vin_valid = True
                self.result.add_reason(f"✓ VIN format valid: {clean_vin[:4]}...{clean_vin[-4:]}")
            else:
                self.warnings.append(
                    f"⚠ Invalid VIN format: {vin} (must be 17 alphanumeric, no I/O/Q)"
                )
                self.result.add_reason(f"⚠ Invalid VIN format: {vin}")
        else:
            self.result.add_reason("⚠ VIN not provided")
        
        # Validate License Plate
        if license_plate:
            # License plate validation (basic - alphanumeric with spaces/hyphens)
            clean_plate = license_plate.replace(' ', '').replace('-', '').upper()
            
            if len(clean_plate) >= 3 and len(clean_plate) <= 10 and clean_plate.replace(' ', '').isalnum():
                plate_valid = True
                self.result.add_reason(f"✓ License plate format valid: {license_plate}")
            else:
                self.warnings.append(f"⚠ Invalid license plate format: {license_plate}")
                self.result.add_reason(f"⚠ Invalid license plate format: {license_plate}")
        else:
            self.result.add_reason("⚠ License plate not provided")
    
    def _validate_premium_coverage(self):
        """Validate premium and coverage amounts"""
        policy_details = self.data.get('policy_details', {})
        coverage_types = self.data.get('coverage_types', {})
        
        # Parse premium
        premium_str = policy_details.get('premium', '0')
        premium = self._parse_amount(premium_str)
        
        # Parse coverage amount
        coverage_str = policy_details.get('coverage_amount', '0')
        coverage = self._parse_amount(coverage_str)
        
        issues = []
        
        if premium is not None:
            if premium < self.MIN_PREMIUM:
                issues.append(f"⚠ Premium ${premium} is unusually low (minimum: ${self.MIN_PREMIUM})")
            elif premium > self.MAX_PREMIUM:
                issues.append(f"⚠ Premium ${premium} is unusually high (maximum: ${self.MAX_PREMIUM})")
            else:
                self.result.add_reason(f"✓ Premium ${premium:,.2f} is within normal range")
        
        if coverage is not None:
            if coverage < self.MIN_COVERAGE:
                issues.append(f"⚠ Coverage ${coverage} is unusually low (minimum: ${self.MIN_COVERAGE})")
            elif coverage > self.MAX_COVERAGE:
                issues.append(f"⚠ Coverage ${coverage} exceeds maximum (maximum: ${self.MAX_COVERAGE})")
            else:
                self.result.add_reason(f"✓ Coverage ${coverage:,.2f} is within normal range")
        
        # Check coverage consistency
        if premium is not None and coverage is not None and coverage > 0:
            coverage_to_premium_ratio = coverage / premium
            if coverage_to_premium_ratio < 5:  # Minimum 5x ratio
                self.warnings.append(
                    f"⚠ Coverage to premium ratio {coverage_to_premium_ratio:.1f}x is low (typical: 10-100x)"
                )
            elif coverage_to_premium_ratio > 1000:  # Maximum 1000x ratio
                self.warnings.append(
                    f"⚠ Coverage to premium ratio {coverage_to_premium_ratio:.0f}x seems inconsistent"
                )
            else:
                self.result.add_reason(f"✓ Coverage to premium ratio {coverage_to_premium_ratio:.1f}x is normal")
        
        for issue in issues:
            self.warnings.append(issue)
            self.result.add_reason(issue)
    
    def _validate_contact_info(self):
        """Validate email and phone numbers"""
        contact_issues = []
        
        # Validate email
        email = self.data.get('email') or self.data.get('contact_email')
        if email:
            if self.EMAIL_PATTERN.match(email):
                self.result.add_reason(f"✓ Email format valid")
            else:
                contact_issues.append(f"⚠ Invalid email format: {email}")
                self.result.add_reason(f"⚠ Invalid email format: {email}")
        
        # Validate phone
        phone = self.data.get('phone') or self.data.get('contact_phone')
        if phone:
            if self.PHONE_PATTERN.match(phone):
                self.result.add_reason(f"✓ Phone format valid")
            else:
                contact_issues.append(f"⚠ Invalid phone format: {phone}")
                self.result.add_reason(f"⚠ Invalid phone format: {phone}")
        
        # Validate policyholder name
        client_name = self.data.get('client_name') or self.data.get('policyholder_name')
        if client_name:
            if len(client_name.strip()) >= 3 and client_name.replace(' ', '').isalpha():
                self.result.add_reason(f"✓ Policyholder name valid")
            else:
                contact_issues.append(f"⚠ Invalid policyholder name: {client_name}")
                self.result.add_reason(f"⚠ Invalid policyholder name format")
        
        self.warnings.extend(contact_issues)
    
    def _assess_fraud_risk(self):
        """Assess fraud risk based on multiple factors"""
        fraud_indicators = self.data.get('fraud_detection', {}).get('fraud_indicators', [])
        danger_flags = self.data.get('fraud_detection', {}).get('danger_flags', [])
        is_suspicious = self.data.get('fraud_detection', {}).get('is_suspicious', False)
        
        fraud_score = 0
        
        # Count fraud indicators
        if fraud_indicators:
            fraud_score += len(fraud_indicators) * 5
            for indicator in fraud_indicators:
                self.result.add_reason(f"🚩 Fraud indicator: {indicator}")
        
        # Count danger flags
        if danger_flags:
            fraud_score += len(danger_flags) * 10
            for flag in danger_flags:
                self.critical_issues.append(f"🚨 Danger flag: {flag}")
                self.result.add_reason(f"🚨 Danger flag: {flag}")
        
        # Check if marked suspicious by OCR
        if is_suspicious:
            fraud_score += 25
            self.result.add_reason("⚠ Document flagged as suspicious by OCR analysis")
        
        # Map score to risk level
        if fraud_score >= 50:
            self.result.risk_level = "high"
        elif fraud_score >= 20:
            self.result.risk_level = "medium"
        else:
            self.result.risk_level = "low"
        
        if self.result.risk_level != "low":
            self.result.add_reason(f"📊 Fraud risk assessment: {self.result.risk_level} (score: {fraud_score})")
    
    def _determine_status_and_risk(self):
        """Determine final status based on all validations"""
        
        # CRITICAL: Reject if any critical issue
        if self.critical_issues:
            self.result.status = "rejected"
            self.result.risk_level = "high"
            for issue in self.critical_issues:
                logger.warning(f"Critical issue: {issue}")
            return
        
        # HIGH RISK: Manual review for high fraud risk
        if self.result.risk_level == "high":
            self.result.status = "manual_review"
            return
        
        # MEDIUM RISK: Manual review
        if self.result.risk_level == "medium":
            self.result.status = "manual_review"
            return
        
        # WARNINGS: Manual review if there are any warnings
        # Warnings include: invalid VIN, invalid email, coverage/premium issues, etc.
        if self.warnings:
            self.result.status = "manual_review"
            return
        
        # APPROVED: No issues found
        self.result.status = "approved"
    
    @staticmethod
    def _parse_date(date_str: str) -> datetime:
        """
        Parse date string from multiple formats
        
        Args:
            date_str: Date string to parse
            
        Returns:
            datetime object or None
        """
        if not date_str or not isinstance(date_str, str):
            return None
        
        # Common date formats
        formats = [
            '%Y-%m-%d',
            '%d-%m-%Y',
            '%m-%d-%Y',
            '%Y/%m/%d',
            '%d/%m/%Y',
            '%m/%d/%Y',
            '%d.%m.%Y',
            '%Y.%m.%d',
            '%B %d, %Y',
            '%b %d, %Y',
            '%d %B %Y',
            '%d %b %Y',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue
        
        logger.warning(f"Could not parse date: {date_str}")
        return None
    
    @staticmethod
    def _parse_amount(amount_str: str) -> float:
        """
        Parse amount/currency string
        
        Args:
            amount_str: Amount string (e.g., "$1,234.56", "1234.56 MAD")
            
        Returns:
            Float value or None
        """
        if not amount_str or not isinstance(amount_str, str):
            return None
        
        try:
            # Remove currency symbols and letters
            clean = re.sub(r'[^\d.,\-]', '', amount_str.strip())
            # Replace comma with dot if needed (European format)
            if clean.count(',') == 1 and clean.count('.') == 0:
                clean = clean.replace(',', '.')
            elif clean.count(',') > 1:
                clean = clean.replace(',', '')
            
            return float(clean)
        except ValueError:
            logger.warning(f"Could not parse amount: {amount_str}")
            return None


def validate_insurance_policy(policy_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main validation function
    
    Args:
        policy_data: Dictionary with policy information from OCR/extraction
        
    Returns:
        Structured validation result
    """
    validator = PolicyValidator(policy_data)
    result = validator.validate()
    return result.to_dict()
