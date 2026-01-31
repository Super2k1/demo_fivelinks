"""
Fraud Detection Engine for Insurance Documents
Analyzes documents for inconsistencies, suspicious patterns, and credibility issues
"""

import re
from typing import Dict, List, Tuple
from datetime import datetime, timedelta


class FraudDetector:
    """Detects fraudulent patterns in insurance documents"""

    # Known fraud patterns
    FRAUD_PATTERNS = {
        "mismatched_names": r"(?P<first>\w+)\s+(?P<last>\w+).*(?P=last)\s+(?P=first)",
        "fake_policy_number": r"POL[^\d]*(\d{2})[^\d]*(\d{2})[^\d]*(\d{2,4})",
        "inconsistent_dates": None,  # Handled separately
        "suspicious_vin": r"^[0-9]{3}[A-Z]{5}[0-9]{2}[A-Z0-9]{9}$",
        "duplicate_plates": None,  # Handled separately
        "impossible_coverage": None,  # Handled separately
    }

    FRAUD_SEVERITY_LEVELS = {
        "critical": 0.9,  # >90% fraud probability
        "high": 0.7,      # 70-90% fraud probability
        "medium": 0.5,    # 50-70% fraud probability
        "low": 0.3,       # 30-50% fraud probability
        "minimal": 0.1,   # <30% fraud probability
    }

    # Known legitimate Moroccan insurance companies
    LEGITIMATE_COMPANIES = {
        "ATLAS ASSURANCE",
        "ALLIANZ",
        "AXA",
        "GENERALI",
        "MAROC ASSURANCE",
        "MAMDA",
        "DAMAN",
        "CNIA SAADA",
        "RMA WATANIYA",
        "SAHAM",
    }

    def __init__(self):
        self.fraud_indicators = []
        self.risk_score = 0.0
        self.severity_level = "minimal"

    def analyze_document(self, document_text: str, extracted_data: Dict) -> Dict:
        """
        Comprehensive fraud analysis of insurance document
        
        Args:
            document_text: Raw document text
            extracted_data: Extracted structured data from agent
            
        Returns:
            Dict with fraud analysis results
        """
        self.fraud_indicators = []
        
        results = {
            "fraud_detected": False,
            "risk_score": 0.0,
            "severity_level": "minimal",
            "indicators": [],
            "credibility_score": 100.0,
            "recommendations": [],
            "warnings": [],
        }

        # Check 1: Insurance Company Legitimacy
        company_check = self._check_insurance_company(extracted_data)
        if company_check["fraud_detected"]:
            self.fraud_indicators.append(company_check)
            results["indicators"].append(company_check)
            results["risk_score"] += 0.25

        # Check 2: Policy Number Format
        policy_check = self._check_policy_number(extracted_data)
        if policy_check["fraud_detected"]:
            self.fraud_indicators.append(policy_check)
            results["indicators"].append(policy_check)
            results["risk_score"] += 0.20

        # Check 3: Date Consistency
        date_check = self._check_date_consistency(extracted_data)
        if date_check["fraud_detected"]:
            self.fraud_indicators.append(date_check)
            results["indicators"].append(date_check)
            results["risk_score"] += 0.20

        # Check 4: VIN Format (for vehicles)
        if "vehicle_vin" in extracted_data and extracted_data["vehicle_vin"]:
            vin_check = self._check_vin_format(extracted_data["vehicle_vin"])
            if vin_check["fraud_detected"]:
                self.fraud_indicators.append(vin_check)
                results["indicators"].append(vin_check)
                results["risk_score"] += 0.15

        # Check 5: License Plate Format
        if "license_plate" in extracted_data and extracted_data["license_plate"]:
            plate_check = self._check_license_plate(extracted_data["license_plate"])
            if plate_check["fraud_detected"]:
                self.fraud_indicators.append(plate_check)
                results["indicators"].append(plate_check)
                results["risk_score"] += 0.10

        # Check 6: Insured Information Consistency
        insured_check = self._check_insured_consistency(extracted_data)
        if insured_check["fraud_detected"]:
            self.fraud_indicators.append(insured_check)
            results["indicators"].append(insured_check)
            results["risk_score"] += 0.15

        # Check 7: Premium Amount Reasonableness
        premium_check = self._check_premium_reasonableness(extracted_data)
        if premium_check["fraud_detected"]:
            self.fraud_indicators.append(premium_check)
            results["indicators"].append(premium_check)
            results["risk_score"] += 0.10

        # Check 8: Coverage Logical Consistency
        coverage_check = self._check_coverage_consistency(extracted_data)
        if coverage_check["fraud_detected"]:
            self.fraud_indicators.append(coverage_check)
            results["indicators"].append(coverage_check)
            results["risk_score"] += 0.15

        # Check 9: Document Age and Validity Period
        validity_check = self._check_document_validity(extracted_data)
        if validity_check["fraud_detected"]:
            self.fraud_indicators.append(validity_check)
            results["indicators"].append(validity_check)
            results["risk_score"] += 0.10

        # Cap risk score at 1.0
        results["risk_score"] = min(results["risk_score"], 1.0)

        # Set severity level
        for level, threshold in sorted(
            self.FRAUD_SEVERITY_LEVELS.items(), key=lambda x: x[1], reverse=True
        ):
            if results["risk_score"] >= threshold:
                results["severity_level"] = level
                break

        # Set fraud detection flag
        results["fraud_detected"] = results["risk_score"] >= 0.5

        # Calculate credibility score (inverse of risk)
        results["credibility_score"] = max(0, 100.0 - (results["risk_score"] * 100))

        # Generate recommendations
        results["recommendations"] = self._generate_recommendations(
            results["fraud_detected"], results["severity_level"], results["indicators"]
        )

        # Add warnings for high-risk issues
        if results["fraud_detected"]:
            results["warnings"] = self._generate_warnings(results["indicators"])

        return results

    def _check_insurance_company(self, data: Dict) -> Dict:
        """Check if insurance company is legitimate"""
        company = data.get("insurance_company", "").upper()
        
        # Check if company is in known legitimate list
        is_legitimate = any(
            known in company for known in self.LEGITIMATE_COMPANIES
        )

        return {
            "check": "Insurance Company Legitimacy",
            "fraud_detected": not is_legitimate,
            "company": company,
            "details": "Unknown or suspicious insurance company" if not is_legitimate else "Verified company",
            "risk_level": "high" if not is_legitimate else "minimal",
        }

    def _check_policy_number(self, data: Dict) -> Dict:
        """Check policy number format"""
        policy_num = data.get("policy_details", {}).get("policy_number", "")
        
        if not policy_num:
            return {
                "check": "Policy Number Format",
                "fraud_detected": True,
                "details": "Missing policy number",
                "risk_level": "high",
            }

        # Valid format: POL-YYYY-XXXXXX or similar
        valid_format = re.match(r"^[A-Z]{2,4}[-\s]?\d{2,4}[-\s]?\d{4,6}$", policy_num)

        if not valid_format:
            return {
                "check": "Policy Number Format",
                "fraud_detected": True,
                "policy_number": policy_num,
                "details": "Invalid policy number format",
                "risk_level": "high",
            }

        return {
            "check": "Policy Number Format",
            "fraud_detected": False,
            "policy_number": policy_num,
            "details": "Valid policy number format",
            "risk_level": "minimal",
        }

    def _check_date_consistency(self, data: Dict) -> Dict:
        """Check for inconsistent dates"""
        policy = data.get("policy_details", {})
        
        try:
            policy_date = policy.get("policy_date")
            expiry_date = policy.get("expiry_date")
            
            if not policy_date or not expiry_date:
                return {
                    "check": "Date Consistency",
                    "fraud_detected": True,
                    "details": "Missing policy or expiry date",
                    "risk_level": "medium",
                }

            # Parse dates (assuming format MM/DD/YYYY)
            start = datetime.strptime(policy_date, "%m/%d/%Y")
            end = datetime.strptime(expiry_date, "%m/%d/%Y")

            # Check if policy date is before expiry date
            if start >= end:
                return {
                    "check": "Date Consistency",
                    "fraud_detected": True,
                    "policy_date": policy_date,
                    "expiry_date": expiry_date,
                    "details": "Policy date is same or after expiry date",
                    "risk_level": "high",
                }

            # Check if policy period is reasonable (1-3 years)
            days_diff = (end - start).days
            if days_diff < 180 or days_diff > 1825:  # 180 days to 5 years
                return {
                    "check": "Date Consistency",
                    "fraud_detected": True,
                    "details": f"Unusual policy duration: {days_diff} days",
                    "risk_level": "medium",
                }

            return {
                "check": "Date Consistency",
                "fraud_detected": False,
                "policy_date": policy_date,
                "expiry_date": expiry_date,
                "duration_days": days_diff,
                "details": "Dates are consistent and reasonable",
                "risk_level": "minimal",
            }
        except Exception as e:
            return {
                "check": "Date Consistency",
                "fraud_detected": True,
                "details": f"Date parsing error: {str(e)}",
                "risk_level": "medium",
            }

    def _check_vin_format(self, vin: str) -> Dict:
        """Check VIN format validity"""
        vin = vin.upper().strip()
        
        # VIN should be 17 characters
        if len(vin) != 17:
            return {
                "check": "VIN Format",
                "fraud_detected": True,
                "vin": vin,
                "details": f"Invalid VIN length: {len(vin)} (should be 17)",
                "risk_level": "high",
            }

        # VIN should not contain I, O, Q
        if any(char in vin for char in ["I", "O", "Q"]):
            return {
                "check": "VIN Format",
                "fraud_detected": True,
                "vin": vin,
                "details": "VIN contains invalid characters (I, O, or Q)",
                "risk_level": "high",
            }

        # VIN should be alphanumeric
        if not vin.replace("-", "").isalnum():
            return {
                "check": "VIN Format",
                "fraud_detected": True,
                "vin": vin,
                "details": "VIN contains non-alphanumeric characters",
                "risk_level": "high",
            }

        return {
            "check": "VIN Format",
            "fraud_detected": False,
            "vin": vin,
            "details": "Valid VIN format",
            "risk_level": "minimal",
        }

    def _check_license_plate(self, plate: str) -> Dict:
        """Check license plate format"""
        plate = plate.upper().strip()

        # Moroccan format: 3 digits + 3 letters + 2 digits (e.g., 123ABC45)
        # Or: 2 letters + 5 digits + 2 letters (regional)
        moroccan_format = re.match(r"^[\dA-Z]+-?[\dA-Z]+$", plate)

        if not moroccan_format:
            return {
                "check": "License Plate Format",
                "fraud_detected": True,
                "plate": plate,
                "details": "Invalid license plate format",
                "risk_level": "medium",
            }

        return {
            "check": "License Plate Format",
            "fraud_detected": False,
            "plate": plate,
            "details": "Valid license plate format",
            "risk_level": "minimal",
        }

    def _check_insured_consistency(self, data: Dict) -> Dict:
        """Check insured party information consistency"""
        insured = data.get("insured_information", {})
        
        # Check for required fields
        required_fields = ["insured_name", "insured_address"]
        missing_fields = [f for f in required_fields if not insured.get(f)]

        if missing_fields:
            return {
                "check": "Insured Information Consistency",
                "fraud_detected": True,
                "missing_fields": missing_fields,
                "details": f"Missing required fields: {', '.join(missing_fields)}",
                "risk_level": "high",
            }

        # Check for suspicious patterns in name
        name = insured.get("insured_name", "").upper()
        
        # Check if name is too short or too generic
        if len(name) < 5:
            return {
                "check": "Insured Information Consistency",
                "fraud_detected": True,
                "name": name,
                "details": "Insured name is suspiciously short",
                "risk_level": "medium",
            }

        # Check for common fraud names
        fraud_names = ["TEST USER", "ADMIN", "CUSTOMER", "UNKNOWN", "N/A"]
        if any(fraud_name in name for fraud_name in fraud_names):
            return {
                "check": "Insured Information Consistency",
                "fraud_detected": True,
                "name": name,
                "details": "Insured name matches suspicious test patterns",
                "risk_level": "high",
            }

        return {
            "check": "Insured Information Consistency",
            "fraud_detected": False,
            "name": name,
            "details": "Insured information appears legitimate",
            "risk_level": "minimal",
        }

    def _check_premium_reasonableness(self, data: Dict) -> Dict:
        """Check if premium amount is reasonable"""
        policy = data.get("policy_details", {})
        premium = policy.get("premium_amount")

        if not premium:
            return {
                "check": "Premium Reasonableness",
                "fraud_detected": True,
                "details": "Missing premium amount",
                "risk_level": "medium",
            }

        try:
            # Extract numeric value if it's a string
            if isinstance(premium, str):
                premium_value = float(re.sub(r"[^\d.]", "", premium))
            else:
                premium_value = float(premium)

            # Reasonable range for auto insurance in Morocco: 500 - 80,000 MAD per year
            if premium_value < 500:
                return {
                    "check": "Premium Reasonableness",
                    "fraud_detected": True,
                    "premium": premium_value,
                    "details": f"Premium too low: {premium_value} MAD (suspicious underpricing)",
                    "risk_level": "medium",
                }

            if premium_value > 80000:
                return {
                    "check": "Premium Reasonableness",
                    "fraud_detected": True,
                    "premium": premium_value,
                    "details": f"Premium too high: {premium_value} MAD (suspicious overpricing)",
                    "risk_level": "low",
                }

            return {
                "check": "Premium Reasonableness",
                "fraud_detected": False,
                "premium": premium_value,
                "details": "Premium amount is within reasonable range",
                "risk_level": "minimal",
            }
        except Exception as e:
            return {
                "check": "Premium Reasonableness",
                "fraud_detected": True,
                "details": f"Could not parse premium: {str(e)}",
                "risk_level": "medium",
            }

    def _check_coverage_consistency(self, data: Dict) -> Dict:
        """Check coverage types for logical consistency"""
        coverage = data.get("coverage_types", {})

        if not coverage:
            return {
                "check": "Coverage Consistency",
                "fraud_detected": True,
                "details": "No coverage types specified",
                "risk_level": "high",
            }

        # Check for suspicious combinations
        coverage_list = list(coverage.keys()) if isinstance(coverage, dict) else coverage

        # Liability without other coverage can be suspicious
        if len(coverage_list) == 1 and "liability" in str(coverage_list).lower():
            return {
                "check": "Coverage Consistency",
                "fraud_detected": True,
                "coverage": coverage_list,
                "details": "Only liability coverage (no collision/comprehensive) - suspicious",
                "risk_level": "low",
            }

        return {
            "check": "Coverage Consistency",
            "fraud_detected": False,
            "coverage": coverage_list,
            "details": "Coverage types are logically consistent",
            "risk_level": "minimal",
        }

    def _check_document_validity(self, data: Dict) -> Dict:
        """Check if document is currently valid"""
        policy = data.get("policy_details", {})
        expiry_date = policy.get("expiry_date")

        if not expiry_date:
            return {
                "check": "Document Validity",
                "fraud_detected": True,
                "details": "Missing expiry date",
                "risk_level": "medium",
            }

        try:
            expiry = datetime.strptime(expiry_date, "%m/%d/%Y")
            today = datetime.now()

            # If policy expired more than 6 months ago, it's suspicious
            if expiry < today - timedelta(days=180):
                return {
                    "check": "Document Validity",
                    "fraud_detected": True,
                    "expiry_date": expiry_date,
                    "details": "Policy has been expired for more than 6 months",
                    "risk_level": "medium",
                }

            # If policy will expire within 30 days, flag as warning
            if expiry < today + timedelta(days=30) and expiry > today:
                return {
                    "check": "Document Validity",
                    "fraud_detected": False,
                    "expiry_date": expiry_date,
                    "details": "Policy expiring soon (within 30 days)",
                    "risk_level": "low",
                }

            return {
                "check": "Document Validity",
                "fraud_detected": False,
                "expiry_date": expiry_date,
                "details": "Document is currently valid",
                "risk_level": "minimal",
            }
        except Exception as e:
            return {
                "check": "Document Validity",
                "fraud_detected": True,
                "details": f"Could not parse validity date: {str(e)}",
                "risk_level": "medium",
            }

    def _generate_recommendations(
        self, fraud_detected: bool, severity: str, indicators: List[Dict]
    ) -> List[str]:
        """Generate recommendations based on fraud analysis"""
        recommendations = []

        if not fraud_detected:
            recommendations.append("✓ Document appears legitimate - proceed with processing")
            recommendations.append("• Continue with standard workflow")
            return recommendations

        if severity == "critical":
            recommendations.append("⚠ CRITICAL: Reject document immediately")
            recommendations.append("• Flag account for manual review")
            recommendations.append("• Consider notifying compliance team")
            recommendations.append("• Do not process this document")

        elif severity == "high":
            recommendations.append("⚠ HIGH RISK: Require manual verification")
            recommendations.append("• Request additional supporting documents")
            recommendations.append("• Verify directly with insurance company")
            recommendations.append("• Consider additional identity verification")

        elif severity == "medium":
            recommendations.append("⚠ MEDIUM RISK: Request clarification")
            recommendations.append("• Request explanation for discrepancies")
            recommendations.append("• Obtain supporting documentation")
            recommendations.append("• Increase review scrutiny")

        elif severity == "low":
            recommendations.append("ℹ LOW RISK: Continue with caution")
            recommendations.append("• Process with heightened monitoring")
            recommendations.append("• Flag for post-processing review")

        return recommendations

    def _generate_warnings(self, indicators: List[Dict]) -> List[str]:
        """Generate warning messages for high-risk indicators"""
        warnings = []

        for indicator in indicators:
            if indicator.get("fraud_detected") and indicator.get("risk_level") in [
                "high",
                "critical",
            ]:
                check = indicator.get("check", "Unknown Check")
                details = indicator.get("details", "Suspicious activity detected")
                warnings.append(f"🚨 {check}: {details}")

        return warnings


# Test function
if __name__ == "__main__":
    detector = FraudDetector()
    
    # Test with legitimate document
    legit_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": "01/15/2024",
            "expiry_date": "01/15/2025",
            "premium_amount": "1500",
        },
        "insured_information": {
            "insured_name": "John Michael Smith",
            "insured_address": "123 Main Street, New York, NY 10001",
        },
        "vehicle_information": {
            "vehicle_make": "Toyota",
            "vehicle_model": "Camry",
            "vehicle_year": "2022",
            "license_plate": "ABC-1234",
            "vehicle_vin": "1G1FB1RX5D1234567",
        },
        "coverage_types": {"comprehensive": True, "liability": True},
    }
    
    result = detector.analyze_document("", legit_data)
    print("Legitimate Document Analysis:")
    print(f"Risk Score: {result['risk_score']:.2%}")
    print(f"Credibility: {result['credibility_score']:.1f}%")
    print(f"Fraud Detected: {result['fraud_detected']}")
    print(f"Severity: {result['severity_level']}")
