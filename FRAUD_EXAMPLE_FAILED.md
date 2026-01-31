# ❌ FRAUD EXAMPLE - FAILED DOCUMENT

## Risk Score: 85.0% | Credibility: 15.0% | Status: REJECTED

---

## Document Content

```
INSURANCE POLICY DOCUMENT

Insurance Company: MOROCCAN UNLIMITED INSURANCE CO.
Policy Number: POL123
Issue Date: 2024-12-25
Expiry Date: 2023-06-15
Premium Amount: $150 MAD

Policyholder Information:
Name: TEST USER
Address: 123 Test Street, Unknown City
Phone: 123456789

Vehicle Information:
Make/Model: Unknown Vehicle
Year: 2025
VIN: ABCDEFGHIJKLMNOPQ
License Plate: TEST

Coverage:
- Liability

Additional Info: ADMIN SYSTEM TEST
```

---

## Fraud Detection Analysis

### ❌ Failed Checks (Critical Issues)

#### 1. **Insurance Company Check** ❌ FAILED
```
Detected Company: MOROCCAN UNLIMITED INSURANCE CO.
Status: NOT IN DATABASE
Risk Added: -25 points
```
**Issue**: Company name not in list of known Moroccan insurers. Could be fraudulent or non-existent company.

**Known Moroccan Insurers**:
- ATLAS ASSURANCE
- ALLIANZ MAROC
- AXA MAROC
- GENERALI MAROC
- MAROC ASSURANCE
- MAMDA
- DAMAN
- CNIA SAADA
- RMA WATANIYA
- SAHAM ASSURANCE

---

#### 2. **Date Consistency Check** ❌ FAILED
```
Issue Date: 2024-12-25
Expiry Date: 2023-06-15
Status: REVERSED - Expiry before issue
Risk Added: -25 points
```
**Issue**: Policy expires BEFORE it starts! This is mathematically impossible and indicates tampering or fraud.

---

#### 3. **VIN Format Check** ❌ FAILED
```
Provided VIN: ABCDEFGHIJKLMNOPQ
Status: INVALID FORMAT
Expected: 17 characters (alphanumeric, no I/O/Q)
Actual: Contains invalid characters
Risk Added: -15 points
```
**Issue**: VIN contains invalid letters. Valid VINs never use I, O, or Q characters.

---

#### 4. **Premium Reasonableness Check** ❌ FAILED
```
Amount: $150 (invalid format - dollar sign)
Status: INVALID CURRENCY FORMAT
Expected Format: 500-80,000 MAD
Issue: Uses $ instead of MAD
Risk Added: -10 points
```
**Issue**: Uses USD ($) instead of Moroccan Dirham (MAD). Also format is ambiguous.

---

#### 5. **Insured Information Check** ❌ FAILED
```
Name: TEST USER
Address: 123 Test Street, Unknown City
Status: SUSPICIOUS - Test pattern detected
Risk Added: -15 points
```
**Issue**: Name is "TEST USER" - classic placeholder/test data. Real policies have actual names.

---

#### 6. **License Plate Check** ❌ FAILED
```
Plate: TEST
Status: INVALID FORMAT
Expected: Moroccan format (123ABC45)
Actual: Only text, wrong format
Risk Added: -15 points
```
**Issue**: License plate format is completely wrong. Moroccan plates are: 3 digits + 3 letters + 2 digits.

---

#### 7. **Policy Number Check** ⚠️ SUSPICIOUS
```
Number: POL123
Status: TOO SIMPLE - Likely fake
Expected Format: POL-YYYY-XXXXXX
Risk Added: -10 points
```
**Issue**: Policy number is extremely simple. Real policies have detailed numbers with date codes.

---

#### 8. **Coverage Consistency Check** ⚠️ SUSPICIOUS
```
Coverage Types: 1 (Liability only)
Status: MINIMAL - Suspicious
Expected: Multiple coverage types
Risk Added: -10 points
```
**Issue**: Only one coverage type. Real insurance policies typically have 2+ coverage types (Liability, Collision, Comprehensive, Theft, etc.).

---

#### 9. **Policy Validity Check** ❌ FAILED
```
Current Date: 2024-12-25
Expiry Date: 2023-06-15
Status: EXPIRED - Over 18 months ago
Risk Added: -10 points
```
**Issue**: Policy expired in 2023. Document is from 2024, so it's using an expired policy.

---

## Summary of Fraud Indicators

| Check | Status | Issue | Risk |
|-------|--------|-------|------|
| Insurance Company | ❌ FAILED | Unknown company | -25 |
| Date Consistency | ❌ FAILED | Reversed dates (expires before start) | -25 |
| VIN Format | ❌ FAILED | Invalid characters (ABCDEFGH...) | -15 |
| Premium Range | ❌ FAILED | Wrong currency format ($) | -10 |
| Insured Info | ❌ FAILED | Test placeholder name | -15 |
| License Plate | ❌ FAILED | Invalid format (TEST) | -15 |
| Policy Number | ⚠️ SUSPICIOUS | Too simple (POL123) | -10 |
| Coverage Types | ⚠️ SUSPICIOUS | Only 1 type | -10 |
| Policy Validity | ❌ FAILED | Expired (2023) | -10 |

---

## Fraud Severity: 🔴 **CRITICAL**

**Risk Score: 85.0%** (Very High Fraud Probability)

**Credibility: 15.0%** (Highly Suspicious)

---

## Recommendation

### ⛔ **DO NOT PROCESS**

This document exhibits multiple critical fraud indicators:

1. **Unknown Insurance Company** - Not a recognized Moroccan insurer
2. **Impossible Dates** - Policy expires before it starts
3. **Invalid Vehicle Data** - VIN and license plate both wrong format
4. **Test/Placeholder Data** - Name is "TEST USER", common fraud indicator
5. **Expired Policy** - Document dates are from past year
6. **Wrong Currency Format** - Uses USD instead of MAD

### Required Actions:
- ❌ **REJECT** - Do not process this document
- 📞 **CONTACT APPLICANT** - Request authentic policy documentation
- 🔍 **INVESTIGATION** - Flag for fraud team review
- 📋 **DOCUMENTATION** - Log incident with full details

---

## Real-World Fraud Pattern

This document exhibits characteristics typical of:
- **Forged documents** - Multiple obvious errors
- **Test/Development data** - Placeholder names and numbers
- **Cut-and-paste fraud** - Generic fields with minimal effort
- **Expired policy reuse** - Trying to use old policy for new claim

This is a **clear fraud attempt** with low sophistication.

---

## How to Submit Legitimate Documents

See `FRAUD_EXAMPLE_PASSED.md` for an example of a legitimate, credible insurance document that will be processed without issues.
