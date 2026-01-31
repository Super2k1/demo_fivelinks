"""
Decision Engine
Final decision-making with guardrails
Applies strict logic: when in doubt, route to human review
False negatives are worse than false positives
"""

from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class DecisionEngine:
    """
    Final decision maker for document processing
    Aggregates all signals and applies guardrails
    Philosophy: Default to human review when uncertain
    """

    # Auto-approval criteria (ALL must be met)
    AUTO_APPROVE_CRITERIA = {
        'ocr_confidence_min': 0.95,  # 95%+ OCR confidence
        'classification_confidence_min': 0.90,  # 90%+ confidence in classification
        'fraud_score_max': 40,  # STRICT: Fraud score < 40 (was 10)
        'compliance_score_min': 0.90,  # STRICT: Compliance score >= 90%
        'rule_violations': 0,  # Zero rule violations
        'critical_checks_passed': True,  # All critical checks passed
    }

    # Auto-reject criteria (ANY met)
    AUTO_REJECT_CRITERIA = [
        'fraud_score >= 60',  # High fraud risk
        'any_critical_violation',  # Any critical rule violation
        'missing_critical_fields',  # Can't verify critical info
        'policy_expired',  # Policy date issues
        'edited_or_tampered',  # Signs of document tampering
    ]

    # Human review thresholds
    HUMAN_REVIEW_TRIGGERS = [
        'fraud_score >= 30',  # Medium+ fraud risk
        'compliance_score < 90',  # Incomplete compliance
        'rule_violations > 0',  # Any rule violation
        'ocr_confidence < 85',  # Low OCR confidence
        'classification_confidence < 90',  # Low confidence in classification
        'conflicting_signals',  # Multiple sources disagree
    ]

    def __init__(self):
        self.decision_audit_trail = []

    def make_decision(self, ocr_result: Dict, rule_result: Dict, fraud_result: Dict,
                     classification_result: Dict = None) -> Dict:
        """
        Make final decision on document processing
        
        Args:
            ocr_result: Output from OCRQualityGate
            rule_result: Output from RuleValidator
            fraud_result: Output from FraudScorer
            classification_result: Optional classification confidence
            
        Returns:
            {
                'decision': 'APPROVED' | 'REJECTED' | 'HUMAN_REVIEW',
                'confidence': float (0-1),
                'reason': str,
                'risk_factors': List[str],
                'approval_signals': List[str],
                'rejection_signals': List[str],
                'guardrails_triggered': List[str],
                'audit_trail': List[Dict],
                'requires_escalation': bool,
                'next_action': str,
                'can_proceed_to_llm': bool,
            }
        """

        self.decision_audit_trail = []
        approval_signals = []
        rejection_signals = []
        guardrails_triggered = []
        risk_factors = []

        # GATEKEEP 1: OCR Quality
        if not ocr_result.get('ocr_ok'):
            return self._reject_decision(
                reason=f"OCR Quality Gate Failed: {ocr_result.get('reason')}",
                signals=['OCR quality below threshold'],
                guardrails=['OCR_GATE']
            )

        self._log("✓ OCR quality passed", ocr_result.get('overall_confidence'))

        # GATEKEEP 2: Rule Validation
        if not rule_result.get('valid'):
            violations = rule_result.get('violations', [])
            critical_violations = [v for v in violations if v.get('severity') == 'CRITICAL']
            
            if critical_violations:
                return self._reject_decision(
                    reason=f"Rule Validation Failed: {critical_violations[0].get('reason')}",
                    signals=[v.get('reason') for v in critical_violations],
                    guardrails=['RULE_VALIDATION']
                )

            if rule_result.get('decision') == 'HUMAN_REVIEW':
                guardrails_triggered.append('RULE_VIOLATION_DETECTED')
                risk_factors.extend([v.get('reason') for v in violations])

        self._log("✓ Rule validation passed", rule_result.get('decision'))

        # GATEKEEP 3: Fraud Scoring - STRICT GUARDRAIL
        fraud_score = fraud_result.get('fraud_score', 0)

        # CRITICAL: High LLM confidence must NEVER override fraud signals
        if fraud_score >= 60:
            return self._reject_decision(
                reason=f"High Fraud Risk Detected (Score: {fraud_score}/100) - No auto-approval allowed",
                signals=[s.get('reason') for s in fraud_result.get('fraud_signals', [])],
                guardrails=['FRAUD_GUARD_CRITICAL']
            )
        elif fraud_score >= 40:
            # STRICT: fraud_score >= 40 also blocks auto-approval (even if LLM confident)
            guardrails_triggered.append('FRAUD_HIGH_RISK')
            risk_factors.append(f"Fraud score: {fraud_score}/100 (too high for auto-approval)")
        elif fraud_score >= 30:
            guardrails_triggered.append('FRAUD_MEDIUM_RISK')
            risk_factors.append(f"Fraud score: {fraud_score}/100 (medium risk)")
        else:
            approval_signals.append(f"Low fraud risk (score: {fraud_score}/100)")

        self._log(f"Fraud score: {fraud_score}", fraud_result.get('risk_level'))

        # GATEKEEP 4: Classification Confidence
        classification_confidence = 0.0
        if classification_result:
            classification_confidence = classification_result.get('confidence', 0.0)
            if classification_confidence < 0.90:
                guardrails_triggered.append('LOW_CLASSIFICATION_CONFIDENCE')
                risk_factors.append(f"Classification confidence: {classification_confidence:.0%}")
        else:
            # No classification provided - trigger review
            guardrails_triggered.append('NO_CLASSIFICATION')
            risk_factors.append('No classification result provided')

        # APPLY AUTO-APPROVAL CRITERIA
        auto_approve = self._check_auto_approval(
            ocr_confidence=ocr_result.get('overall_confidence', 0),
            classification_confidence=classification_confidence,
            fraud_score=fraud_score,
            rule_violations=len(rule_result.get('violations', [])),
            rule_valid=rule_result.get('valid', False)
        )

        if auto_approve:
            return self._approve_decision(
                reason="Document meets all auto-approval criteria",
                signals=approval_signals,
                confidence=0.98
            )

        # NO AUTO-APPROVAL - Check if human review needed
        review_triggered = self._check_human_review(
            ocr_confidence=ocr_result.get('overall_confidence', 0),
            fraud_score=fraud_score,
            rule_violations=rule_result.get('violations', []),
            classification_confidence=classification_confidence,
            guardrails=guardrails_triggered
        )

        if review_triggered:
            review_reasons = []
            if ocr_result.get('overall_confidence', 0) < 0.85:
                review_reasons.append('OCR confidence below recommended threshold')
            if fraud_score >= 30:
                review_reasons.append(f'Fraud risk detected (score: {fraud_score}/100)')
            if len(rule_result.get('violations', [])) > 0:
                review_reasons.append(f"{len(rule_result.get('violations', []))} rule violations")
            if classification_confidence < 0.90:
                review_reasons.append('Classification confidence below threshold')

            return self._review_decision(
                reason='Document requires human review',
                signals=review_reasons,
                risk_factors=risk_factors,
                confidence=0.6
            )

        # DEFAULT: Human review (conservative approach)
        return self._review_decision(
            reason='Default to human review due to missing signals',
            signals=['Unable to auto-approve due to missing or ambiguous signals'],
            confidence=0.5
        )

    def _check_auto_approval(self, ocr_confidence: float, classification_confidence: float,
                            fraud_score: float, rule_violations: int, rule_valid: bool) -> bool:
        """Check if ALL auto-approval criteria are met"""
        
        checks = [
            ('OCR Confidence', ocr_confidence >= self.AUTO_APPROVE_CRITERIA['ocr_confidence_min']),
            ('Classification Confidence', classification_confidence >= self.AUTO_APPROVE_CRITERIA['classification_confidence_min']),
            ('Fraud Score', fraud_score < self.AUTO_APPROVE_CRITERIA['fraud_score_max']),
            ('Rule Violations', rule_violations == self.AUTO_APPROVE_CRITERIA['rule_violations']),
            ('Rules Valid', rule_valid == self.AUTO_APPROVE_CRITERIA['critical_checks_passed']),
        ]

        all_passed = all(check[1] for check in checks)

        for check_name, passed in checks:
            self._log(f"Auto-approval check: {check_name}", "✓" if passed else "✗")

        return all_passed

    def _check_human_review(self, ocr_confidence: float, fraud_score: float,
                           rule_violations: List[Dict], classification_confidence: float,
                           guardrails: List[str]) -> bool:
        """Check if human review is triggered by any threshold"""

        review_triggers = [
            ('OCR Confidence', ocr_confidence < 0.85),
            ('Fraud Score', fraud_score >= 30),
            ('Rule Violations', len(rule_violations) > 0),
            ('Classification Confidence', classification_confidence < 0.90),
            ('Guardrails Triggered', len(guardrails) > 0),
        ]

        triggered = any(condition for _, condition in review_triggers)

        for trigger_name, triggered_flag in review_triggers:
            if triggered_flag:
                self._log(f"Human review trigger: {trigger_name}", "TRIGGERED")

        return triggered

    def _approve_decision(self, reason: str, signals: List[str],
                         confidence: float = 0.95) -> Dict:
        """Build approval decision"""
        self._log("DECISION", "APPROVED")

        return {
            'decision': 'APPROVED',
            'confidence': confidence,
            'reason': reason,
            'approval_signals': signals,
            'rejection_signals': [],
            'guardrails_triggered': [],
            'risk_factors': [],
            'audit_trail': self.decision_audit_trail,
            'requires_escalation': False,
            'next_action': 'PROCESS_DOCUMENT',
            'can_proceed_to_llm': False,  # Auto-approval means no LLM needed
        }

    def _reject_decision(self, reason: str, signals: List[str],
                        guardrails: List[str] = None) -> Dict:
        """Build rejection decision"""
        self._log("DECISION", "REJECTED")

        return {
            'decision': 'REJECTED',
            'confidence': 0.99,  # Very high confidence in rejection
            'reason': reason,
            'approval_signals': [],
            'rejection_signals': signals,
            'guardrails_triggered': guardrails or [],
            'risk_factors': signals,
            'audit_trail': self.decision_audit_trail,
            'requires_escalation': False,
            'next_action': 'RETURN_TO_CUSTOMER',
            'can_proceed_to_llm': False,
        }

    def _review_decision(self, reason: str, signals: List[str],
                        risk_factors: List[str] = None, confidence: float = 0.6) -> Dict:
        """Build human review decision"""
        self._log("DECISION", "HUMAN_REVIEW")

        return {
            'decision': 'HUMAN_REVIEW',
            'confidence': confidence,
            'reason': reason,
            'approval_signals': [],
            'rejection_signals': signals,
            'guardrails_triggered': [],
            'risk_factors': risk_factors or [],
            'audit_trail': self.decision_audit_trail,
            'requires_escalation': True,
            'next_action': 'ROUTE_TO_HUMAN_REVIEW',
            'can_proceed_to_llm': False,  # Don't use LLM if uncertain
        }

    def _log(self, action: str, detail: str):
        """Add to audit trail"""
        self.decision_audit_trail.append({
            'action': action,
            'detail': detail,
            'timestamp': str(__import__('datetime').datetime.now().isoformat()),
        })


class RiskAssessment:
    """
    Risk assessment and scoring for final reporting
    """

    @staticmethod
    def calculate_overall_risk(ocr_result: Dict, rule_result: Dict,
                              fraud_result: Dict) -> Dict:
        """Calculate overall risk score and breakdown"""

        # Weight components
        ocr_risk = 1.0 - ocr_result.get('overall_confidence', 0.0)
        rule_risk = len(rule_result.get('violations', [])) * 0.1  # 10% per violation
        fraud_risk = fraud_result.get('fraud_score', 0) / 100.0

        # Overall risk (weighted average)
        overall_risk = (ocr_risk * 0.2 + rule_risk * 0.3 + fraud_risk * 0.5)
        overall_risk = min(1.0, overall_risk)

        return {
            'overall_risk_score': overall_risk,
            'ocr_risk_component': ocr_risk,
            'rule_risk_component': rule_risk,
            'fraud_risk_component': fraud_risk,
            'risk_level': 'LOW' if overall_risk < 0.3 else 'MEDIUM' if overall_risk < 0.7 else 'HIGH',
        }


if __name__ == "__main__":
    # Example usage
    engine = DecisionEngine()

    # Good case
    ocr_good = {'ocr_ok': True, 'overall_confidence': 0.96, 'reason': 'Excellent'}
    rule_good = {'valid': True, 'violations': [], 'decision': 'APPROVED_BY_RULES'}
    fraud_good = {'fraud_score': 5, 'risk_level': 'LOW'}
    classification_good = {'confidence': 0.92}

    decision = engine.make_decision(ocr_good, rule_good, fraud_good, classification_good)
    print("Good Case Decision:")
    print(f"  Decision: {decision['decision']}")
    print(f"  Confidence: {decision['confidence']:.0%}")
    print()

    # Risky case
    ocr_risky = {'ocr_ok': True, 'overall_confidence': 0.82, 'reason': 'Acceptable'}
    rule_risky = {'valid': False, 'violations': [{'severity': 'MEDIUM', 'reason': 'Minor issue'}], 'decision': 'HUMAN_REVIEW'}
    fraud_risky = {'fraud_score': 35, 'risk_level': 'MEDIUM'}
    classification_risky = {'confidence': 0.75}

    decision = engine.make_decision(ocr_risky, rule_risky, fraud_risky, classification_risky)
    print("Risky Case Decision:")
    print(f"  Decision: {decision['decision']}")
    print(f"  Reason: {decision['reason']}")
