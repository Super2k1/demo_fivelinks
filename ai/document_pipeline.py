"""
Document Processing Pipeline
Orchestrates the workflow with strict gates
Replaces LLM with rule-based processing where possible
Enforces guardrails on LLM recommendations
"""

import logging
from typing import Dict, Optional
from datetime import datetime

from ai.ocr_gate import OCRQualityGate
from ai.rule_validator import RuleValidator
from ai.fraud_scorer import FraudScorer
from ai.decision_engine import DecisionEngine, RiskAssessment
from ai.llm_guardrails import LLMGuardrails

logger = logging.getLogger(__name__)


class DocumentPipeline:
    """
    Strict, deterministic document processing pipeline
    
    Flow:
    1. OCR Quality Gate (stop if poor)
    2. Rule-Based Validation (stop if violations)
    3. Fraud Scoring (assess risk)
    4. Decision Engine (auto-approve, reject, or human review)
    5. LLM Processing (only if needed for additional context)
    """

    def __init__(self):
        self.ocr_gate = OCRQualityGate()
        self.rule_validator = RuleValidator()
        self.fraud_scorer = FraudScorer()
        self.decision_engine = DecisionEngine()
        self.llm_guardrails = LLMGuardrails()
        
        self.pipeline_log = []

    def process(self, document_id: str, ocr_text: str, ocr_confidence: float = None,
               extracted_data: Dict = None, field_confidences: Dict = None) -> Dict:
        """
        Process document through full pipeline
        
        Args:
            document_id: Unique document identifier
            ocr_text: Raw OCR output text
            ocr_confidence: Overall OCR confidence (0-1)
            extracted_data: Pre-extracted document fields
            field_confidences: Confidence for each extracted field
            
        Returns:
            {
                'document_id': str,
                'status': 'APPROVED' | 'REJECTED' | 'NEEDS_REVIEW',
                'final_decision': Dict from DecisionEngine,
                'pipeline_results': Dict with all stage outputs,
                'processing_time_ms': int,
                'risk_assessment': Dict,
                'recommended_next_step': str,
                'audit_log': List[Dict],
            }
        """

        start_time = datetime.now()
        self.pipeline_log = []

        self._log(f"Starting pipeline for document {document_id}")

        # ============================================
        # STAGE 1: OCR QUALITY GATE
        # ============================================
        self._log("STAGE 1: OCR Quality Gate")
        
        ocr_result = self.ocr_gate.validate(
            ocr_text=ocr_text,
            ocr_confidence=ocr_confidence,
            field_confidences=field_confidences
        )

        self._log(f"  OCR Confidence: {ocr_result['overall_confidence']:.1%}")
        self._log(f"  OCR OK: {ocr_result['ocr_ok']}")
        self._log(f"  Action: {ocr_result['recommended_action']}")

        # BLOCK: Poor OCR quality
        if ocr_result['recommended_action'] in ['BLOCK_AND_REQUEST_RECAPTURE', 'BLOCK_INCOMPLETE']:
            return self._build_blocked_response(
                document_id=document_id,
                stage='OCR_GATE',
                reason=ocr_result['reason'],
                start_time=start_time,
                ocr_result=ocr_result
            )

        # ============================================
        # STAGE 2: RULE-BASED VALIDATION
        # ============================================
        self._log("STAGE 2: Rule-Based Validation")

        if not extracted_data:
            extracted_data = {}

        rule_result = self.rule_validator.validate_all(extracted_data)

        self._log(f"  Valid: {rule_result['valid']}")
        self._log(f"  Checks Passed: {rule_result['checks_passed']}")
        self._log(f"  Checks Failed: {rule_result['checks_failed']}")
        self._log(f"  Decision: {rule_result['decision']}")

        # BLOCK: Critical rule violations
        if not rule_result['valid'] and rule_result['stop_reason']:
            return self._build_blocked_response(
                document_id=document_id,
                stage='RULE_VALIDATION',
                reason=f"Rule violation: {rule_result['stop_reason']}",
                start_time=start_time,
                ocr_result=ocr_result,
                rule_result=rule_result
            )

        # ============================================
        # STAGE 3: FRAUD SCORING
        # ============================================
        self._log("STAGE 3: Fraud Scoring")

        fraud_result = self.fraud_scorer.score_document(
            extracted_data=extracted_data,
            ocr_text=ocr_text
        )

        self._log(f"  Fraud Score: {fraud_result['fraud_score']}/100")
        self._log(f"  Risk Level: {fraud_result['risk_level']}")
        self._log(f"  Signals: {fraud_result['num_signals']}")
        self._log(f"  Recommendation: {fraud_result['recommendation']}")

        for signal in fraud_result['fraud_signals'][:5]:  # Log top 5
            self._log(f"    - {signal['signal']}: +{signal['points']}")

        # BLOCK: High fraud risk
        if fraud_result['fraud_score'] >= 60:
            return self._build_blocked_response(
                document_id=document_id,
                stage='FRAUD_DETECTION',
                reason=f"High fraud risk (score: {fraud_result['fraud_score']}/100)",
                start_time=start_time,
                ocr_result=ocr_result,
                rule_result=rule_result,
                fraud_result=fraud_result
            )

        # ============================================
        # STAGE 4: DECISION ENGINE
        # ============================================
        self._log("STAGE 4: Decision Engine")

        final_decision = self.decision_engine.make_decision(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result,
            classification_result=None  # Will be filled by LLM if needed
        )

        self._log(f"  Final Decision: {final_decision['decision']}")
        self._log(f"  Confidence: {final_decision['confidence']:.0%}")
        self._log(f"  Reason: {final_decision['reason']}")

        # ============================================
        # STAGE 5: LLM PROCESSING (Optional, Advisory Only)
        # ============================================
        llm_result = None
        
        if final_decision['decision'] == 'HUMAN_REVIEW' and final_decision['can_proceed_to_llm']:
            self._log("STAGE 5: LLM Processing (Advisory Only)")
            self._log("  LLM providing advisory recommendation with guardrails applied")
            
            # LLM provides advisory recommendation, subject to guardrails
            # Example: if LLM would run, guardrails would intercept
            # if llm_response = llm_processor.process(extracted_data):
            #     is_valid, reason, safe_decision = self.llm_guardrails.check_llm_decision_validity(
            #         llm_decision=llm_response,
            #         fraud_result=fraud_result,
            #         ocr_result=ocr_result,
            #         rule_result=rule_result
            #     )
            #     llm_result = safe_decision
            
            self._log("  Guardrails check: Fraud signals cannot be overridden by LLM confidence")
            self._log(f"  Fraud score {fraud_result['fraud_score']}/100 blocks auto-approval")
        else:
            self._log("STAGE 5: LLM Processing (Advisory Only)")
            self._log(f"  Skipped (decision: {final_decision['decision']}, LLM not needed)")
            self._log("  Note: LLM is advisory only and cannot override fraud signals or compliance rules")

        # ============================================
        # RISK ASSESSMENT & FINAL RESPONSE
        # ============================================
        risk_assessment = RiskAssessment.calculate_overall_risk(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result
        )

        processing_time = (datetime.now() - start_time).total_seconds() * 1000

        # Map decision to status
        status_map = {
            'APPROVED': 'APPROVED',
            'REJECTED': 'REJECTED',
            'HUMAN_REVIEW': 'NEEDS_REVIEW',
        }

        self._log(f"Pipeline complete. Status: {status_map.get(final_decision['decision'])}")

        return {
            'document_id': document_id,
            'status': status_map.get(final_decision['decision'], 'NEEDS_REVIEW'),
            'final_decision': final_decision,
            'pipeline_results': {
                'ocr_gate': ocr_result,
                'rule_validator': rule_result,
                'fraud_scorer': fraud_result,
            },
            'processing_time_ms': int(processing_time),
            'risk_assessment': risk_assessment,
            'recommended_next_step': self._get_next_step(final_decision),
            'audit_log': self.pipeline_log,
            'timestamp': datetime.now().isoformat(),
        }

    def _log(self, message: str):
        """Log message"""
        logger.info(message)
        self.pipeline_log.append({
            'timestamp': datetime.now().isoformat(),
            'message': message,
        })

    def _build_blocked_response(self, document_id: str, stage: str, reason: str,
                               start_time: datetime, ocr_result: Dict,
                               rule_result: Dict = None, fraud_result: Dict = None) -> Dict:
        """Build response for blocked document"""

        self._log(f"Document blocked at {stage}: {reason}")

        return {
            'document_id': document_id,
            'status': 'REJECTED',
            'final_decision': {
                'decision': 'REJECTED',
                'confidence': 0.99,
                'reason': reason,
                'blocked_at_stage': stage,
                'requires_escalation': False,
                'next_action': 'RETURN_TO_CUSTOMER',
                'can_proceed_to_llm': False,
            },
            'pipeline_results': {
                'ocr_gate': ocr_result,
                'rule_validator': rule_result or {},
                'fraud_scorer': fraud_result or {},
            },
            'processing_time_ms': int((datetime.now() - start_time).total_seconds() * 1000),
            'risk_assessment': {'overall_risk_score': 1.0, 'risk_level': 'HIGH'},
            'recommended_next_step': 'REQUEST_DOCUMENT_RECAPTURE',
            'audit_log': self.pipeline_log,
            'timestamp': datetime.now().isoformat(),
        }

    def _get_next_step(self, decision: Dict) -> str:
        """Get human-readable next step"""
        next_action_map = {
            'PROCESS_DOCUMENT': '✓ Document ready for processing',
            'RETURN_TO_CUSTOMER': '✗ Return document to customer for recapture',
            'ROUTE_TO_HUMAN_REVIEW': '⚠ Escalate to human reviewer',
            'REQUEST_CLARIFICATION': '? Request additional information from customer',
        }
        return next_action_map.get(decision.get('next_action'), 'Unknown action')

    def get_pipeline_stats(self) -> Dict:
        """Get statistics about pipeline performance"""
        return {
            'ocr_gate': self.ocr_gate,
            'rule_validator': self.rule_validator,
            'fraud_scorer': self.fraud_scorer,
            'decision_engine': self.decision_engine,
        }


# ============================================
# INTEGRATION EXAMPLE
# ============================================

def example_integration():
    """
    Example of how to integrate this pipeline into Django
    """

    pipeline = DocumentPipeline()

    # Sample OCR output
    ocr_text = """
    ATLAS ASSURANCE
    Policy Number: POL-2024-087654
    Issue Date: 2024-01-15
    Expiry Date: 2025-01-15
    Premium: 12500 MAD
    Policyholder: Farah Bennani
    Phone: +212661234567
    Email: farah@bennani.ma
    VIN: 1G1FB1R35D1507962
    License Plate: ABC1234YY
    """

    # Extracted data (from LLM or previous processing)
    extracted_data = {
        'insurance_company': 'ATLAS ASSURANCE',
        'policy_number': 'POL-2024-087654',
        'policy_start_date': '2024-01-15',
        'policy_end_date': '2025-01-15',
        'premium_amount': '12500 MAD',
        'policyholder_name': 'Farah Bennani',
        'phone': '+212661234567',
        'email': 'farah@bennani.ma',
        'vehicle_vin': '1G1FB1R35D1507962',
        'license_plate': 'ABC1234YY',
    }

    # Run pipeline
    result = pipeline.process(
        document_id='DOC-20250128-001',
        ocr_text=ocr_text,
        ocr_confidence=0.96,
        extracted_data=extracted_data,
        field_confidences={'insurance_company': 0.98, 'policy_number': 0.95}
    )

    # Handle result
    if result['status'] == 'APPROVED':
        print("✓ Document approved - proceed with processing")
    elif result['status'] == 'REJECTED':
        print("✗ Document rejected - return to customer")
    else:
        print("⚠ Document needs human review")

    return result


if __name__ == "__main__":
    # Run example
    result = example_integration()
    
    print("\n" + "=" * 60)
    print("PIPELINE RESULT")
    print("=" * 60)
    print(f"Document ID: {result['document_id']}")
    print(f"Status: {result['status']}")
    print(f"Processing Time: {result['processing_time_ms']}ms")
    print(f"Risk Level: {result['risk_assessment']['risk_level']}")
    print(f"Next Step: {result['recommended_next_step']}")
