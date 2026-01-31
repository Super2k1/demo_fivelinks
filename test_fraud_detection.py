"""
Comprehensive Fraud Detection Test Suite for Insurance Documents
Tests the fraud detector against various fraudulent and legitimate document patterns
"""

import sys
from datetime import datetime, timedelta
from ai.fraud_detector import FraudDetector


def print_test_header(test_name: str):
    """Print formatted test header"""
    print("\n" + "=" * 80)
    print(f"  {test_name}")
    print("=" * 80)


def print_result(indicator: dict):
    """Print fraud indicator result"""
    check = indicator.get("check", "Unknown")
    fraud = indicator.get("fraud_detected", False)
    risk = indicator.get("risk_level", "unknown")
    details = indicator.get("details", "No details")
    
    status = "🚨 FRAUD" if fraud else "✓ LEGIT"
    risk_color = "🔴" if risk == "high" else "🟡" if risk == "medium" else "🟢"
    
    print(f"\n  {status} | {risk_color} {risk.upper():8} | {check}")
    print(f"    └─ {details}")


def test_legitimate_document():
    """Test 1: Completely legitimate insurance document"""
    print_test_header("TEST 1: Legitimate Insurance Document")
    
    detector = FraudDetector()
    # Use current dates to avoid expiry flags
    today = datetime.now()
    policy_start = today.strftime("%m/%d/%Y")
    policy_end = (today + timedelta(days=365)).strftime("%m/%d/%Y")
    
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE MAROC",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": policy_start,
            "expiry_date": policy_end,
            "premium_amount": "1500 MAD",
        },
        "insured_information": {
            "insured_name": "John Michael Smith",
            "insured_address": "123 Main Street, New York, NY 10001",
            "email": "john.smith@email.com",
            "phone": "+212-5-1234567",
        },
        "vehicle_information": {
            "vehicle_make": "Toyota",
            "vehicle_model": "Camry",
            "vehicle_year": "2022",
            "license_plate": "ABC-1234",
            "vehicle_vin": "1G1FB1RX5D1234567",
        },
        "coverage_types": {
            "comprehensive": True,
            "liability": True,
            "collision": True,
        },
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n🔍 FRAUD INDICATORS ({len(result['indicators'])} checks)")
    for indicator in result["indicators"]:
        print_result(indicator)
    
    print(f"\n💡 RECOMMENDATIONS")
    for rec in result["recommendations"]:
        print(f"  {rec}")
    
    return result["fraud_detected"] == False


def test_fake_insurance_company():
    """Test 2: Document with fake insurance company"""
    print_test_header("TEST 2: Fake Insurance Company")
    
    detector = FraudDetector()
    today = datetime.now()
    policy_start = today.strftime("%m/%d/%Y")
    policy_end = (today + timedelta(days=365)).strftime("%m/%d/%Y")
    
    doc_data = {
        "insurance_company": "TOTALLY REAL INSURANCE CO",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": policy_start,
            "expiry_date": policy_end,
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
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS ({len(result['indicators'])} checks)")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    print(f"\n⚠️  WARNINGS")
    for warning in result["warnings"]:
        print(f"  {warning}")
    
    return result["fraud_detected"] == True


def test_invalid_vin():
    """Test 3: Invalid VIN number"""
    print_test_header("TEST 3: Invalid VIN Number")
    
    detector = FraudDetector()
    doc_data = {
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
            "vehicle_vin": "INVALID-VIN-123",  # Too short and contains invalid chars
        },
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    return result["fraud_detected"] == True


def test_reversed_dates():
    """Test 4: Policy date after expiry date (impossible)"""
    print_test_header("TEST 4: Reversed Dates (Policy After Expiry)")
    
    detector = FraudDetector()
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": "01/15/2025",  # After expiry - FRAUD
            "expiry_date": "01/15/2024",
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
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    print(f"\n⚠️  WARNINGS")
    for warning in result["warnings"]:
        print(f"  {warning}")
    
    return result["fraud_detected"] == True


def test_suspiciously_low_premium():
    """Test 5: Premium amount too low (underpricing)"""
    print_test_header("TEST 5: Suspiciously Low Premium")
    
    detector = FraudDetector()
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": "01/15/2024",
            "expiry_date": "01/15/2025",
            "premium_amount": "5 MAD",  # Suspiciously cheap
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
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    return result["fraud_detected"] == True


def test_expired_policy():
    """Test 6: Expired policy document"""
    print_test_header("TEST 6: Expired Policy (1 Year Old)")
    
    detector = FraudDetector()
    old_expiry = (datetime.now() - timedelta(days=365)).strftime("%m/%d/%Y")
    old_start = (datetime.now() - timedelta(days=730)).strftime("%m/%d/%Y")
    
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": old_start,
            "expiry_date": old_expiry,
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
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    print(f"\n⚠️  WARNINGS")
    for warning in result["warnings"]:
        print(f"  {warning}")
    
    return result["fraud_detected"] == True


def test_missing_insured_info():
    """Test 7: Missing insured information"""
    print_test_header("TEST 7: Missing Insured Information")
    
    detector = FraudDetector()
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": "01/15/2024",
            "expiry_date": "01/15/2025",
            "premium_amount": "1500",
        },
        "insured_information": {
            # Missing required name and address
            "email": "john@email.com",
        },
        "vehicle_information": {
            "vehicle_make": "Toyota",
            "vehicle_model": "Camry",
            "vehicle_year": "2022",
            "license_plate": "ABC-1234",
            "vehicle_vin": "1G1FB1RX5D1234567",
        },
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    return result["fraud_detected"] == True


def test_invalid_policy_number():
    """Test 8: Invalid policy number format"""
    print_test_header("TEST 8: Invalid Policy Number Format")
    
    detector = FraudDetector()
    today = datetime.now()
    policy_start = today.strftime("%m/%d/%Y")
    policy_end = (today + timedelta(days=365)).strftime("%m/%d/%Y")
    
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "TOTALLY_NOT_A_POLICY_123",  # Invalid format
            "policy_date": policy_start,
            "expiry_date": policy_end,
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
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    return result["fraud_detected"] == True


def test_suspicious_test_name():
    """Test 9: Document with suspicious test names"""
    print_test_header("TEST 9: Suspicious Test Names")
    
    detector = FraudDetector()
    today = datetime.now()
    policy_start = today.strftime("%m/%d/%Y")
    policy_end = (today + timedelta(days=365)).strftime("%m/%d/%Y")
    
    doc_data = {
        "insurance_company": "ATLAS ASSURANCE",
        "policy_details": {
            "policy_number": "POL-2024-001234",
            "policy_date": policy_start,
            "expiry_date": policy_end,
            "premium_amount": "1500",
        },
        "insured_information": {
            "insured_name": "TEST USER",  # Suspicious test name
            "insured_address": "123 Main Street, New York, NY 10001",
        },
        "vehicle_information": {
            "vehicle_make": "Toyota",
            "vehicle_model": "Camry",
            "vehicle_year": "2022",
            "license_plate": "ABC-1234",
            "vehicle_vin": "1G1FB1RX5D1234567",
        },
        "coverage_types": {"comprehensive": True},
    }
    
    result = detector.analyze_document("", doc_data)
    
    print(f"\n📊 OVERALL FRAUD ANALYSIS")
    print(f"  Fraud Detected: {'YES 🚨' if result['fraud_detected'] else 'NO ✓'}")
    print(f"  Risk Score: {result['risk_score']:.1%}")
    print(f"  Credibility Score: {result['credibility_score']:.1f}%")
    print(f"  Severity Level: {result['severity_level'].upper()}")
    
    print(f"\n⚠️  FRAUD INDICATORS")
    for indicator in result["indicators"]:
        if indicator.get("fraud_detected"):
            print_result(indicator)
    
    return result["fraud_detected"] == True


def run_all_tests():
    """Run all fraud detection tests"""
    print("\n")
    print("╔" + "=" * 78 + "╗")
    print("║" + " " * 78 + "║")
    print("║" + "  🔒 INSURANCE DOCUMENT FRAUD DETECTION TEST SUITE".center(78) + "║")
    print("║" + " " * 78 + "║")
    print("╚" + "=" * 78 + "╝")
    
    tests = [
        ("Legitimate Document", test_legitimate_document),
        ("Fake Insurance Company", test_fake_insurance_company),
        ("Invalid VIN", test_invalid_vin),
        ("Reversed Dates", test_reversed_dates),
        ("Low Premium", test_suspiciously_low_premium),
        ("Expired Policy", test_expired_policy),
        ("Missing Information", test_missing_insured_info),
        ("Invalid Policy Number", test_invalid_policy_number),
        ("Suspicious Names", test_suspicious_test_name),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n❌ ERROR in {test_name}: {str(e)}")
            results[test_name] = False
    
    # Print summary
    print("\n\n" + "=" * 80)
    print("  FRAUD DETECTION TEST SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, passed_test in results.items():
        status = "✓ PASS" if passed_test else "✗ FAIL"
        print(f"  {status:8} | {test_name}")
    
    print("\n" + "=" * 80)
    print(f"  OVERALL: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print("=" * 80 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
