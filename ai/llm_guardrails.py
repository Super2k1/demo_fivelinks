"""
LLM Guardrails - Strict oversight of LLM-powered decisions
Ensures LLM is advisory only, never authoritative
Prevents LLM from overriding fraud signals or compliance issues
"""

import logging
from typing import Dict, Any, Tuple

logger = logging.getLogger(__name__)


class LLMGuardrails:
    """
    Strict guardrails for LLM usage in document verification.
    
    CRITICAL PRINCIPLES:
    1. LLM is ADVISORY ONLY - never makes final decisions
    2. LLM cannot override fraud signals (fraud_score >= 40 blocks approval)
    3. LLM must never approve documents with formatting corruption
    4. LLM MUST explain inconsistencies
    5. High LLM confidence + fraud signals = escalate to human review
    """

    # LLM confidence thresholds
    LLM_CONFIDENCE_THRESHOLDS = {
        'high': 0.90,      # Very confident
        'medium': 0.70,    # Moderately confident
        'low': 0.50,       # Somewhat confident
    }

    # Conditions that block LLM auto-approval
    LLMBLOCK_CONDITIONS = [
        'fraud_score >= 40',  # Any significant fraud signal
        'broken_words_detected',  # OCR corruption indicators
        'unusual_characters_detected',  # Suspicious formatting
        'insurer_typo_detected',  # Name tampering
        'mixed_formatting_detected',  # Corrupted text
        'compliance_score < 90',  # Incomplete data
        'rule_violations_present',  # Failed validation
    ]

    def __init__(self):
        self.guardrail_violations = []

    def check_llm_decision_validity(
        self,
        llm_decision: Dict[str, Any],
        fraud_result: Dict[str, Any],
        ocr_result: Dict[str, Any],
        rule_result: Dict[str, Any]
    ) -> Tuple[bool, str, Dict]:
        """
        STRICT: Check if LLM decision is valid given fraud/compliance signals.
        
        Args:
            llm_decision: LLM's recommended decision
            fraud_result: Fraud scoring output
            ocr_result: OCR quality result
            rule_result: Rule validation result
        
        Returns:
            (is_valid, override_reason, safe_decision)
            where safe_decision = {
                'approved': bool,
                'decision': 'APPROVED' | 'HUMAN_REVIEW' | 'REJECTED',
                'reason': str,
                'llm_overridden': bool,
                'guardrail_triggered': str or None,
                'explanation': str,
            }
        """
        
        self.guardrail_violations = []
        fraud_score = fraud_result.get('fraud_score', 0)
        
        # Check 1: Fraud score blocks auto-approval
        # CRITICAL: No amount of LLM confidence can override this
        if fraud_score >= 40:
            violation = {
                'guardrail': 'FRAUD_SCORE_BLOCK',
                'triggered': True,
                'reason': f'Fraud score {fraud_score}/100 >= 40 (cannot be overridden by LLM)',
                'llm_decision': llm_decision.get('recommendation', ''),
            }
            self.guardrail_violations.append(violation)
            
            return False, 'Fraud score blocks LLM auto-approval', {
                'approved': False,
                'decision': 'HUMAN_REVIEW' if fraud_score < 60 else 'REJECTED',
                'reason': f'Fraud signals detected (score: {fraud_score}/100) - LLM cannot override',
                'llm_overridden': True,
                'guardrail_triggered': 'FRAUD_SCORE_BLOCK',
                'explanation': f'LLM recommended: {llm_decision.get("recommendation", "UNKNOWN")}. '
                             f'However, fraud score of {fraud_score} prevents auto-approval. '
                             f'Signals: {", ".join(s["reason"] for s in fraud_result.get("fraud_signals", []))}',
            }

        # Check 2: Formatting corruption blocks auto-approval
        fraud_signals = fraud_result.get('fraud_signals', [])
        corruption_signals = [s for s in fraud_signals if s['category'] == 'document_issues' 
                            and s['signal'] in ['broken_words', 'mixed_formatting', 'unusual_characters']]
        
        if corruption_signals:
            violation = {
                'guardrail': 'FORMATTING_CORRUPTION_BLOCK',
                'triggered': True,
                'reason': f'Document has formatting corruption: {", ".join(s["signal"] for s in corruption_signals)}',
                'llm_decision': llm_decision.get('recommendation', ''),
            }
            self.guardrail_violations.append(violation)
            
            return False, 'Document corruption blocks LLM auto-approval', {
                'approved': False,
                'decision': 'HUMAN_REVIEW',
                'reason': 'Document shows signs of formatting corruption or tampering',
                'llm_overridden': True,
                'guardrail_triggered': 'FORMATTING_CORRUPTION_BLOCK',
                'explanation': f'LLM analysis may be unreliable due to corrupted text. '
                             f'Detected issues: {", ".join(s["reason"] for s in corruption_signals)}. '
                             f'Escalating to human review for verification.',
            }

        # Check 3: Missing/incomplete rule validation
        if not rule_result.get('valid', False):
            violations = rule_result.get('violations', [])
            critical_violations = [v for v in violations if v.get('severity') == 'CRITICAL']
            
            if critical_violations:
                violation = {
                    'guardrail': 'RULE_VIOLATION_BLOCK',
                    'triggered': True,
                    'reason': f'Critical rule violations: {", ".join(v["reason"] for v in critical_violations)}',
                    'llm_decision': llm_decision.get('recommendation', ''),
                }
                self.guardrail_violations.append(violation)
                
                return False, 'Rule violations block LLM auto-approval', {
                    'approved': False,
                    'decision': 'REJECTED',
                    'reason': 'Document fails critical compliance checks',
                    'llm_overridden': True,
                    'guardrail_triggered': 'RULE_VIOLATION_BLOCK',
                    'explanation': f'LLM assessment overridden by critical rule failures. '
                                 f'Issues: {", ".join(v["reason"] for v in critical_violations)}',
                }

        # Check 4: Low OCR confidence with high LLM confidence = suspicious
        ocr_confidence = ocr_result.get('overall_confidence', 0)
        llm_confidence = llm_decision.get('confidence', 0)
        
        if ocr_confidence < 0.85 and llm_confidence >= 0.90:
            violation = {
                'guardrail': 'OCR_LLM_MISMATCH',
                'triggered': True,
                'reason': f'Low OCR confidence ({ocr_confidence:.0%}) but high LLM confidence ({llm_confidence:.0%}) - suspicious',
                'llm_decision': llm_decision.get('recommendation', ''),
            }
            self.guardrail_violations.append(violation)
            
            logger.warning(f"⚠️  LLM overconfidence: OCR {ocr_confidence:.0%} but LLM {llm_confidence:.0%}")
            
            return False, 'OCR/LLM confidence mismatch', {
                'approved': False,
                'decision': 'HUMAN_REVIEW',
                'reason': 'OCR quality too low for reliable LLM analysis',
                'llm_overridden': True,
                'guardrail_triggered': 'OCR_LLM_MISMATCH',
                'explanation': f'LLM confidence ({llm_confidence:.0%}) is high, but OCR quality is poor ({ocr_confidence:.0%}). '
                             f'LLM may be over-confident due to corrupted OCR input. '
                             f'Escalating to human review.',
            }

        # All checks passed - LLM decision is valid
        return True, 'LLM decision approved by guardrails', {
            'approved': True,
            'decision': llm_decision.get('recommendation', 'HUMAN_REVIEW'),
            'reason': 'LLM decision valid and fraud/compliance signals acceptable',
            'llm_overridden': False,
            'guardrail_triggered': None,
            'explanation': f'Document approved based on: {llm_decision.get("reasoning", "standard assessment")}',
        }

    def validate_llm_explanation(
        self,
        llm_response: Dict[str, Any],
        fraud_signals: list,
        inconsistencies: list
    ) -> Dict[str, Any]:
        """
        STRICT: LLM must explain inconsistencies, not ignore them.
        
        Returns:
            {
                'valid': bool,
                'missing_explanations': [str],
                'required_clarifications': [str],
                'explanation_quality': 'GOOD' | 'POOR' | 'MISSING',
            }
        """
        
        explanation = llm_response.get('explanation', '') or llm_response.get('reasoning', '')
        
        missing = []
        required_clarifications = []

        # Check: LLM must explain each fraud signal
        for signal in fraud_signals:
            signal_name = signal.get('signal', signal.get('category', 'unknown'))
            if signal_name.lower() not in explanation.lower():
                missing.append(f'No explanation for fraud signal: {signal_name}')
                required_clarifications.append(f'Why should we ignore the "{signal_name}" fraud signal?')

        # Check: LLM must explain inconsistencies
        for inconsistency in inconsistencies:
            if inconsistency.lower() not in explanation.lower():
                missing.append(f'No explanation for inconsistency: {inconsistency}')
                required_clarifications.append(f'How do you resolve the "{inconsistency}"?')

        # Determine quality
        if not explanation or len(explanation) < 50:
            quality = 'MISSING'
        elif missing:
            quality = 'POOR'
        else:
            quality = 'GOOD'

        return {
            'valid': len(missing) == 0,
            'missing_explanations': missing,
            'required_clarifications': required_clarifications,
            'explanation_quality': quality,
            'full_explanation': explanation,
        }

    def format_llm_advisory_response(
        self,
        llm_response: Dict[str, Any],
        override_decision: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Format LLM response to clearly show it's ADVISORY ONLY.
        
        Returns a response that shows:
        1. What LLM recommended
        2. What guardrails changed
        3. Final safe decision
        """
        
        return {
            'llm_recommendation': {
                'decision': llm_response.get('recommendation', 'UNKNOWN'),
                'confidence': llm_response.get('confidence', 0),
                'reasoning': llm_response.get('reasoning', ''),
            },
            'guardrail_check': {
                'status': 'PASSED' if override_decision.get('approved') else 'VIOLATED',
                'violations': self.guardrail_violations,
                'guardrail_triggered': override_decision.get('guardrail_triggered'),
            },
            'final_decision': override_decision.get('decision', 'HUMAN_REVIEW'),
            'llm_overridden': override_decision.get('llm_overridden', False),
            'safe_explanation': override_decision.get('explanation', ''),
            'note': 'LLM response is ADVISORY ONLY. Final decision subject to fraud/compliance guardrails.'
        }

    def is_safe_to_approve(
        self,
        fraud_score: float,
        compliance_score: float,
        rule_violations: list,
        ocr_confidence: float
    ) -> Tuple[bool, str]:
        """
        Simple check: is it safe to approve this document at all?
        (independent of LLM recommendation)
        
        Returns:
            (is_safe, reason)
        """
        
        # Hard blocks
        if fraud_score >= 40:
            return False, f'Fraud score too high ({fraud_score}/100 >= 40)'
        
        if compliance_score < 0.90:
            return False, f'Compliance score too low ({compliance_score:.0%} < 90%)'
        
        if len(rule_violations) > 0:
            return False, f'{len(rule_violations)} rule violations present'
        
        if ocr_confidence < 0.85:
            return False, f'OCR confidence too low ({ocr_confidence:.0%} < 85%)'
        
        # All checks passed
        return True, 'Document safe for approval'


# Example Usage
if __name__ == '__main__':
    guardrails = LLMGuardrails()

    # Example: LLM recommends approval, but fraud score is 45
    llm_decision = {
        'recommendation': 'APPROVED',
        'confidence': 0.95,
        'reasoning': 'Document appears legitimate and well-formatted',
    }

    fraud_result = {
        'fraud_score': 45,
        'risk_level': 'MEDIUM',
        'fraud_signals': [
            {
                'category': 'insurer_issues',
                'signal': 'typo_insurer',
                'points': 25,
                'reason': 'Typo in insurer name: "ATLAS ASSURANNE" vs "ATLAS ASSURANCE"',
            }
        ],
    }

    ocr_result = {'overall_confidence': 0.92}
    rule_result = {'valid': True, 'violations': []}

    # Check if LLM decision is safe
    is_valid, reason, safe_decision = guardrails.check_llm_decision_validity(
        llm_decision, fraud_result, ocr_result, rule_result
    )

    print(f"LLM Decision Valid: {is_valid}")
    print(f"Reason: {reason}")
    print(f"Safe Decision: {safe_decision['decision']}")
    print(f"LLM Overridden: {safe_decision['llm_overridden']}")
    print(f"Explanation: {safe_decision['explanation']}")
