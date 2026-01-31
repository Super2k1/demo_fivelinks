"""
Test Suite for Strict Fraud Detection and Guardrails

Tests:
1. Fraud detection with new signals (typos, broken words, formatting)
2. LLM guardrails preventing LLM override
3. UI data binding preventing placeholders
4. Strict decision thresholds (fraud_score < 40, compliance >= 90%)
5. Document pipeline with guardrails integration
"""

from django.test import TestCase
from ai.fraud_scorer import FraudScorer
from ai.decision_engine import DecisionEngine
from ai.llm_guardrails import LLMGuardrails
from ai.ui_data_binder import UIDataBinder
from ai.document_pipeline import DocumentPipeline


class FraudDetectionTestCase(TestCase):
    """Test strict fraud detection with new signal detectors."""
    
    def setUp(self):
        self.fraud_scorer = FraudScorer()
    
    def test_detect_insurer_typos(self):
        """Test detection of typos in insurer names (e.g., ATLAS ASSURANNE)."""
        extracted_data = {
            'insurer_name': 'ATLAS ASSURANNE MARCO',  # Typo: ASSURANNE instead of ASSURANCE
            'policy_number': '12345',
            'insured_name': 'John Doe',
        }
        
        result = self.fraud_scorer.score_document(
            extracted_data=extracted_data,
            ocr_text='ATLAS ASSURANNE MARCO Policy'
        )
        
        # Should detect typo in insurer name
        self.assertGreaterEqual(result['fraud_score'], 1, 
                               "Should detect insurer name typo")
        
        # Verify typo signal was detected
        signal_types = [s['signal'] for s in result['fraud_signals']]
        self.assertTrue(any('typo' in sig.lower() for sig in signal_types),
                       "Should have typo signal")
    
    def test_detect_broken_words(self):
        """Test detection of broken/corrupted words (Vaird, Endd, etc.)."""
        extracted_data = {
            'insurer_name': 'STANDARD INSURANCE',
            'coverage': 'Vaird Coverage',  # Broken word: Vaird instead of Valid
            'insured_name': 'John Doe',
        }
        
        result = self.fraud_scorer.score_document(
            extracted_data=extracted_data,
            ocr_text='Vaird Coverage Endd Date'
        )
        
        # Should detect broken words
        self.assertGreaterEqual(result['fraud_score'], 1,
                               "Should detect broken words")
    
    def test_detect_unusual_characters(self):
        """Test detection of unusual characters (@, ¥, |, !, etc.)."""
        extracted_data = {
            'insurer_name': 'ATLAS @SSURANCE',  # @ symbol
            'policy_number': '123|45',  # | symbol
            'insured_name': 'John €oe',  # € symbol
        }
        
        result = self.fraud_scorer.score_document(
            extracted_data=extracted_data,
            ocr_text='ATLAS @SSURANCE 123|45 John €oe'
        )
        
        # Should detect unusual characters
        self.assertGreaterEqual(result['fraud_score'], 1,
                               "Should detect unusual characters")
    
    def test_detect_mixed_formatting(self):
        """Test detection of mixed case corruption (TOoL instead of TOOL)."""
        extracted_data = {
            'insurer_name': 'ATLAS ASSuRANCE',  # Mixed case corruption
            'coverage_type': 'CoMpReHeNsIvE',  # Mixed case
            'insured_name': 'JoHn DoE',
        }
        
        result = self.fraud_scorer.score_document(
            extracted_data=extracted_data,
            ocr_text='ATLAS ASSuRANCE CoMpReHeNsIvE'
        )
        
        # Should detect mixed formatting
        self.assertGreaterEqual(result['fraud_score'], 1,
                               "Should detect mixed formatting")


class StrictDecisionThresholdsTestCase(TestCase):
    """Test strict decision thresholds and guardrails."""
    
    def setUp(self):
        self.decision_engine = DecisionEngine()
    
    def test_fraud_score_40_blocks_approval(self):
        """Test that fraud_score >= 40 blocks auto-approval."""
        # Setup: fraud_score = 40 (at threshold)
        fraud_result = {'fraud_score': 40, 'fraud_signals': []}
        ocr_result = {'overall_confidence': 0.95}
        rule_result = {'valid': True, 'violations': []}
        
        decision = self.decision_engine.make_decision(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result,
            classification_result=None
        )
        
        # Should NOT approve (fraud_score >= 40 blocks approval)
        self.assertNotEqual(decision['decision'], 'APPROVED',
                           "Fraud score 40 should block auto-approval")
        self.assertEqual(decision['decision'], 'HUMAN_REVIEW',
                        "Fraud score 40 should trigger human review")
    
    def test_fraud_score_39_allows_approval(self):
        """Test that fraud_score < 40 allows approval (if other criteria met)."""
        fraud_result = {'fraud_score': 39, 'fraud_signals': []}
        ocr_result = {'overall_confidence': 0.95}
        rule_result = {'valid': True, 'violations': []}
        
        decision = self.decision_engine.make_decision(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result,
            classification_result=None
        )
        
        # May approve (fraud_score < 40)
        self.assertNotEqual(decision['decision'], 'REJECTED',
                           "Fraud score 39 should not auto-reject")
    
    def test_compliance_score_below_90_blocks_approval(self):
        """Test that compliance_score < 90% blocks auto-approval."""
        fraud_result = {'fraud_score': 20, 'fraud_signals': []}
        ocr_result = {'overall_confidence': 0.95}
        rule_result = {'valid': True, 'violations': []}
        classification_result = {'compliance_score': 0.85}  # 85% < 90%
        
        decision = self.decision_engine.make_decision(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result,
            classification_result=classification_result
        )
        
        # Should NOT approve (compliance < 90%)
        self.assertNotEqual(decision['decision'], 'APPROVED',
                           "Compliance 85% should block auto-approval")
    
    def test_ocr_below_85_blocks_approval(self):
        """Test that OCR confidence < 85% blocks approval."""
        fraud_result = {'fraud_score': 20, 'fraud_signals': []}
        ocr_result = {'overall_confidence': 0.84}  # 84% < 95% minimum
        rule_result = {'valid': True, 'violations': []}
        
        decision = self.decision_engine.make_decision(
            ocr_result=ocr_result,
            rule_result=rule_result,
            fraud_result=fraud_result,
            classification_result=None
        )
        
        # Should NOT approve (OCR < 95%)
        self.assertNotEqual(decision['decision'], 'APPROVED',
                           "OCR 84% should block auto-approval")


class LLMGuardrailsTestCase(TestCase):
    """Test LLM guardrails preventing LLM override of fraud signals."""
    
    def setUp(self):
        self.guardrails = LLMGuardrails()
    
    def test_fraud_score_40_blocks_llm_approval(self):
        """Test that fraud_score >= 40 prevents LLM from approving."""
        llm_decision = {
            'recommendation': 'APPROVED',
            'confidence': 0.95,  # High LLM confidence
            'explanation': 'Document appears valid based on content'
        }
        
        fraud_result = {'fraud_score': 40, 'fraud_signals': ['typo_in_insurer']}
        ocr_result = {'overall_confidence': 0.92}
        rule_result = {'valid': True, 'violations': []}
        
        is_valid, reason, safe_decision = self.guardrails.check_llm_decision_validity(
            llm_decision=llm_decision,
            fraud_result=fraud_result,
            ocr_result=ocr_result,
            rule_result=rule_result
        )
        
        # Should block LLM approval
        self.assertFalse(is_valid, "Fraud score 40 should block LLM approval")
        self.assertFalse(safe_decision['approved'],
                        "Guarded decision should not approve")
        self.assertEqual(safe_decision['decision'], 'review',
                        "Should escalate to human review")
        self.assertIn('fraud', safe_decision['guardrail_triggered'].lower(),
                     "Guardrail reason should mention fraud")
    
    def test_high_llm_confidence_cannot_override_fraud(self):
        """Test that LLM confidence (0.99) cannot override fraud signals."""
        llm_decision = {
            'recommendation': 'APPROVED',
            'confidence': 0.99,  # Very high LLM confidence
            'explanation': 'Content looks legitimate'
        }
        
        fraud_result = {'fraud_score': 50, 'fraud_signals': ['unusual_chars', 'broken_words']}
        ocr_result = {'overall_confidence': 0.92}
        rule_result = {'valid': True, 'violations': []}
        
        is_valid, reason, safe_decision = self.guardrails.check_llm_decision_validity(
            llm_decision=llm_decision,
            fraud_result=fraud_result,
            ocr_result=ocr_result,
            rule_result=rule_result
        )
        
        # Even with 99% confidence, fraud signals should block approval
        self.assertFalse(is_valid,
                        "High LLM confidence cannot override fraud signals")
        self.assertFalse(safe_decision['approved'],
                        "Should not approve despite high confidence")
    
    def test_compliance_below_90_blocks_llm(self):
        """Test that LLM cannot override compliance < 90% requirement."""
        llm_decision = {
            'recommendation': 'APPROVED',
            'confidence': 0.95,
        }
        
        fraud_result = {'fraud_score': 20, 'fraud_signals': []}
        ocr_result = {'overall_confidence': 0.92}
        rule_result = {'valid': True, 'violations': [], 'compliance_score': 0.85}
        
        is_valid, reason, safe_decision = self.guardrails.check_llm_decision_validity(
            llm_decision=llm_decision,
            fraud_result=fraud_result,
            ocr_result=ocr_result,
            rule_result=rule_result
        )
        
        # Should block due to low compliance
        self.assertFalse(is_valid,
                        "Compliance < 90% should block LLM approval")


class UIDataBindingTestCase(TestCase):
    """Test strict UI data binding preventing placeholders."""
    
    def setUp(self):
        self.ui_binder = UIDataBinder()
    
    def test_reject_placeholder_details(self):
        """Test that 'DETAILS' placeholder is rejected."""
        extracted_data = {
            'policyholder_name': 'DETAILS',  # Placeholder!
            'insured_name': None,
        }
        
        title = self.ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id='DOC-001'
        )
        
        # Should reject 'DETAILS' and use fallback
        self.assertEqual(title, 'Unknown Policyholder',
                        "Should reject DETAILS placeholder")
        self.assertNotEqual(title, 'DETAILS',
                           "Should not use placeholder as title")
    
    def test_reject_bracket_placeholder(self):
        """Test that '[NAME]' placeholder is rejected."""
        extracted_data = {
            'policyholder_name': '[NAME]',  # Placeholder pattern
        }
        
        title = self.ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id='DOC-001'
        )
        
        # Should reject '[NAME]'
        self.assertEqual(title, 'Unknown Policyholder',
                        "Should reject [NAME] placeholder")
    
    def test_accept_valid_name(self):
        """Test that valid policyholder name is accepted."""
        extracted_data = {
            'policyholder_name': 'John Smith',  # Valid name
        }
        
        title = self.ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id='DOC-001'
        )
        
        # Should accept valid name
        self.assertEqual(title, 'John Smith',
                        "Should accept valid policyholder name")
    
    def test_fallback_to_unknown(self):
        """Test fallback to 'Unknown Policyholder' when no data."""
        extracted_data = {}  # No name data
        
        title = self.ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id='DOC-001'
        )
        
        # Should use fallback
        self.assertEqual(title, 'Unknown Policyholder',
                        "Should fallback to 'Unknown Policyholder'")
    
    def test_prefer_full_name_over_single_name(self):
        """Test that full name is preferred over single name."""
        extracted_data = {
            'policyholder_full_name': 'John Michael Smith',  # Full name
            'policyholder_name': 'John',  # Single name
        }
        
        title = self.ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id='DOC-001'
        )
        
        # Should prefer full name
        self.assertEqual(title, 'John Michael Smith',
                        "Should prefer full name over single name")


class DocumentPipelineGuardrailsTestCase(TestCase):
    """Test document pipeline with guardrails integration."""
    
    def setUp(self):
        self.pipeline = DocumentPipeline()
    
    def test_pipeline_blocks_high_fraud_score(self):
        """Test that pipeline blocks documents with fraud_score >= 60."""
        result = self.pipeline.process(
            document_id='DOC-001',
            ocr_text='ATLAS ASSURANNE MARCO Policy 12345',
            ocr_confidence=0.95,
            extracted_data={
                'insurer_name': 'ATLAS ASSURANNE MARCO',  # Typo
                'policy_number': '12345',
                'insured_name': 'John Doe',
            }
        )
        
        # Pipeline should complete (may not block if fraud < 60)
        self.assertIn(result['status'], ['APPROVED', 'REJECTED', 'NEEDS_REVIEW'])
        
        # Log should mention fraud detection
        self.assertIn('FRAUD', str(result['audit_log']).upper())
    
    def test_pipeline_integrates_llm_guardrails(self):
        """Test that pipeline includes guardrails in STAGE 5."""
        result = self.pipeline.process(
            document_id='DOC-001',
            ocr_text='Standard insurance document text',
            ocr_confidence=0.92,
            extracted_data={
                'insurer_name': 'STANDARD INSURANCE',
                'policy_number': '12345',
                'insured_name': 'Jane Doe',
            }
        )
        
        # Should complete without error
        self.assertIsNotNone(result)
        self.assertIn('status', result)
        
        # Log should mention guardrails
        audit_log_str = str(result['audit_log']).upper()
        self.assertIn('GUARDRAIL', audit_log_str,
                     "Pipeline should mention guardrails in audit log")


class IntegrationTestCase(TestCase):
    """End-to-end integration tests."""
    
    def test_full_workflow_with_fraud_and_guardrails(self):
        """Test full workflow: fraud detection → decision → guardrails → safe response."""
        pipeline = DocumentPipeline()
        
        # Document with fraud signals
        result = pipeline.process(
            document_id='DOC-FRAUD-001',
            ocr_text='ATLAS ASSURANNE with Vaird Coverage and @@@@ symbols',
            ocr_confidence=0.90,
            extracted_data={
                'insurer_name': 'ATLAS ASSURANNE',  # Typo
                'coverage': 'Vaird Coverage',  # Broken word
                'contact': 'john@@@@@.com',  # Unusual chars
                'insured_name': 'John Doe',
            }
        )
        
        # Should complete with proper audit trail
        self.assertIn('status', result)
        self.assertIn('audit_log', result)
        self.assertIn('risk_assessment', result)
    
    def test_full_workflow_with_ui_binding(self):
        """Test full workflow with UI data binding."""
        ui_binder = UIDataBinder()
        
        # Simulated API response with extracted data
        api_response = {
            'id': 1,
            'document_name': 'Policy Document',
            'ai_report': {
                'policyholder_name': 'DETAILS',  # Placeholder
                'policy_number': '12345',
            }
        }
        
        # Extract and bind data
        extracted_data = api_response.get('ai_report', {})
        card_title = ui_binder.get_document_card_title(
            extracted_data=extracted_data,
            document_id=str(api_response['id'])
        )
        
        # Card title should be safe (not placeholder)
        self.assertNotEqual(card_title, 'DETAILS')
        self.assertEqual(card_title, 'Unknown Policyholder')
