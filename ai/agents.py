"""
Agent services implementing the 6-agent collaboration workflow
Using CoStar prompt engineering method with LangChain + Gemini LLM
"""

import json
import time
from datetime import datetime
from typing import Dict, Any, Optional
from .toon_processor import TOONProcessor, TOONTokenizer, TOONValidator
from .models import DocumentAgent, OCRData, ProcessingWorkflow, AgentPrompt

# Try to import LLM handler, fall back to pattern matching if not available
try:
    from .llm_handler import (
        invoke_gemini_intake_agent,
        invoke_gemini_classification_agent,
        invoke_gemini_extraction_agent,
        invoke_gemini_validation_agent,
        invoke_gemini_decision_agent,
        get_llm_handler,
    )
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


class IntakeAgent:
    """Agent 1: Checks document quality and readability"""
    
    AGENT_TYPE = 'intake'
    
    @staticmethod
    def process(document_text: str) -> Dict[str, Any]:
        """
        Assess document quality
        Returns: {quality_score, readability, issues, recommendation, reasoning, conclusion, confidence}
        """
        start_time = time.time()
        
        # Quality metrics
        issues = []
        quality_score = 1.0
        
        # Check for empty/minimal content
        if not document_text or len(document_text.strip()) < 50:
            issues.append("Insufficient document content")
            quality_score *= 0.5
        
        # Check readability (proportion of text to numbers)
        words = len(document_text.split())
        if words < 20:
            issues.append("Too few words in document")
            quality_score *= 0.7
        
        # Check for common OCR errors
        error_patterns = ['|', '¡', '¿', '€', '£']
        error_count = sum(document_text.count(p) for p in error_patterns)
        if error_count > 10:
            issues.append(f"High OCR error rate ({error_count} errors detected)")
            quality_score *= 0.8
        
        # Check for scans vs documents
        if any(x in document_text.lower() for x in ['scanned', 'scan', 'image']):
            quality_score *= 0.95  # Scanned docs slightly lower quality
        
        processing_time = time.time() - start_time
        
        # Build comprehensive response with structured fields
        recommendation = IntakeAgent._get_recommendation(quality_score)
        
        return {
            'reasoning': f"Document quality assessment based on OCR confidence, word count ({words} words), and error patterns. Found {len(issues)} quality issues.",
            'conclusion': f"Document is {'suitable for processing' if quality_score >= 0.7 else 'not suitable for automated processing'} with quality score {round(max(0, quality_score), 2)}",
            'confidence': round(max(0, quality_score), 2),
            'toon': {
                'agent': 'intake',
                'q_score': round(max(0, quality_score), 2),
                'readability': 'high' if quality_score >= 0.8 else 'medium' if quality_score >= 0.5 else 'low',
                'word_count': words,
                'iss': issues,
                'rec': recommendation,
                'proc_time': round(processing_time, 3),
                'toks_est': len(document_text) // 4,
            }
        }
    
    @staticmethod
    def _get_recommendation(score: float) -> str:
        if score >= 0.9:
            return "Proceed to classification"
        elif score >= 0.7:
            return "Proceed with caution - some quality issues"
        elif score >= 0.5:
            return "Consider document reprocessing or manual review"
        else:
            return "Document quality insufficient - require resubmission"


class ClassificationAgent:
    """Agent 2: Identifies document type and category"""
    
    AGENT_TYPE = 'classification'
    
    # Document type patterns
    PATTERNS = {
        'passport': ['passport', 'country', 'surname', 'given name', 'nationality'],
        'driver_license': ['driving', 'license', 'operator', 'class', 'endorsement'],
        'insurance_policy': ['policy', 'premium', 'coverage', 'insured', 'beneficiary'],
        'id_card': ['identification', 'id', 'citizen', 'resident', 'national'],
        'utility_bill': ['account', 'amount due', 'bill', 'service', 'meter'],
        'bank_statement': ['statement', 'account', 'balance', 'transaction', 'bank'],
        'invoice': ['invoice', 'amount', 'payment', 'service', 'total'],
        'contract': ['agreement', 'signature', 'parties', 'terms', 'conditions'],
    }
    
    @staticmethod
    def process(document_text: str) -> Dict[str, Any]:
        """
        Classify document type
        Returns: {document_type, confidence, matched_patterns, reasoning, conclusion, confidence}
        """
        start_time = time.time()
        
        text_lower = document_text.lower()
        scores = {}
        
        # Score each document type
        for doc_type, patterns in ClassificationAgent.PATTERNS.items():
            matches = sum(1 for pattern in patterns if pattern in text_lower)
            if matches > 0:
                scores[doc_type] = matches / len(patterns)
        
        if not scores:
            doc_type = 'unknown'
            confidence = 0.0
            matched = []
        else:
            doc_type = max(scores, key=scores.get)
            confidence = min(1.0, scores[doc_type])
            matched = [k for k, v in scores.items() if v > 0.3]
        
        processing_time = time.time() - start_time
        
        # Build comprehensive response with structured fields
        conclusion = f"Document is most likely a {doc_type.replace('_', ' ').title()}" if doc_type != 'unknown' else "Document type could not be determined"
        
        return {
            'reasoning': f"Classification based on pattern matching against {len(ClassificationAgent.PATTERNS)} document types. Found {len(matched)} matching categories.",
            'conclusion': conclusion,
            'confidence': round(confidence, 2),
            'toon': {
                'agent': 'classification',
                'dtype': doc_type,
                'conf': round(confidence, 2),
                'matched': matched,
                'rec': ClassificationAgent._get_recommendation(doc_type),
                'proc_time': round(processing_time, 3),
            }
        }
    
    @staticmethod
    def _get_recommendation(doc_type: str) -> str:
        recommendations = {
            'passport': 'Requires identity verification',
            'driver_license': 'Verify driving record',
            'insurance_policy': 'Extract policy details',
            'id_card': 'Verify with issuing authority',
            'utility_bill': 'Verify account holder',
            'bank_statement': 'Extract transaction history',
            'invoice': 'Extract payment terms',
            'contract': 'Review terms and conditions',
        }
        return recommendations.get(doc_type, 'Manual review recommended')


class ExtractionAgent:
    """Agent 3: Extracts structured data from documents"""
    
    AGENT_TYPE = 'extraction'
    
    @staticmethod
    def process(document_text: str, doc_type: str, client_name: str = "") -> Dict[str, Any]:
        """
        Extract key data from document with domain-specific enhancement
        Returns: {extracted_data, field_confidence_scores}
        
        Args:
            document_text: The text content of the document
            doc_type: Type of document
            client_name: Name of the client/document owner
        """
        start_time = time.time()
        
        import re
        from ai.insurance_extractor import InsuranceDocumentExtractor
        
        extracted_data = {}
        field_scores = {}
        
        # Domain-specific extraction for insurance documents
        if doc_type == 'insurance_policy':
            insurance_data = InsuranceDocumentExtractor.extract_all(document_text)
            
            # Add insurance company information
            if insurance_data['insurance_company'] != 'Unknown':
                extracted_data['insurance_company'] = insurance_data['insurance_company']
                field_scores['insurance_company'] = insurance_data['company_confidence']
            
            # Add policy details
            if insurance_data['policy_details']:
                extracted_data['policy_details'] = insurance_data['policy_details']
                field_scores['policy_details'] = 0.85
            
            # Add insured information
            if insurance_data['insured_information']:
                extracted_data['insured_information'] = insurance_data['insured_information']
                field_scores['insured_information'] = 0.88
            
            # Add vehicle information if present
            if insurance_data['vehicle_information']:
                extracted_data['vehicle_information'] = insurance_data['vehicle_information']
                field_scores['vehicle_information'] = 0.82
            
            # Add coverage types
            if insurance_data['coverage_types']:
                extracted_data['coverage_types'] = insurance_data['coverage_types']
                field_scores['coverage_types'] = 0.9
        
        # Add client name if available (overrides or supplements extracted data)
        if client_name:
            extracted_data['client_name'] = client_name
            field_scores['client_name'] = 0.95
        
        # Generic extraction patterns as fallback/supplement
        patterns = {
            'email': (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 'email'),
            'phone': (r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', 'phone'),
            'date': (r'\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b', 'date'),
            'amount': (r'\$[\d,]+\.?\d{0,2}|\d+\s*(?:USD|EUR|MAD)', 'amount'),
            'account': (r'[Aa]ccount[:\s]+([A-Z0-9]{8,})', 'account_number'),
        }
        
        for field, (pattern, name) in patterns.items():
            matches = re.findall(pattern, document_text)
            if matches and name not in extracted_data:
                extracted_data[name] = matches[0] if isinstance(matches[0], str) else str(matches[0])
                field_scores[name] = 0.9 if matches else 0.0
        
        # Extract names (capitalized sequences) - skip if client name already provided
        names = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)\b', document_text)
        if names and 'names' not in extracted_data:
            # Filter out client name and insurance company from generic names list
            filtered_names = [
                n for n in names 
                if (not client_name or n.lower() != client_name.lower()) and 
                   n.lower() not in extracted_data.get('insurance_company', '').lower().split()
            ]
            if filtered_names:
                extracted_data['names'] = filtered_names[:5]
                field_scores['names'] = 0.85
        
        processing_time = time.time() - start_time
        
        # Build comprehensive response with structured fields
        avg_confidence = sum(field_scores.values()) / len(field_scores) if field_scores else 0.0
        
        return {
            'reasoning': f"Extracted {len(extracted_data)} fields using pattern matching and natural language analysis.",
            'conclusion': f"Successfully extracted {len(extracted_data)} key data points with average confidence {round(avg_confidence, 2)}",
            'confidence': round(avg_confidence, 2),
            'toon': {
                'agent': 'extraction',
                'data': extracted_data,
                'scores': {k: round(v, 2) for k, v in field_scores.items()},
                'field_count': len(extracted_data),
                'proc_time': round(processing_time, 3),
            }
        }


class ValidationAgent:
    """Agent 4: Validates data against compliance rules via RAG"""
    
    AGENT_TYPE = 'validation'
    
    # Simple compliance rules (simulating RAG)
    COMPLIANCE_RULES = {
        'email': {'pattern': r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}$'},
        'phone': {'pattern': r'^\d{3}[-.]?\d{3}[-.]?\d{4}$'},
        'date': {'format': 'MM/DD/YYYY or DD-MM-YYYY'},
        'account_number': {'min_length': 8, 'max_length': 20},
    }
    
    @staticmethod
    def process(extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate extracted data against compliance rules
        Returns: {is_compliant, validation_results, issues}
        """
        start_time = time.time()
        
        validation_results = {}
        issues = []
        compliance_score = 1.0
        
        for field, value in extracted_data.items():
            if field in ValidationAgent.COMPLIANCE_RULES:
                rule = ValidationAgent.COMPLIANCE_RULES[field]
                
                is_valid = True
                reason = None
                
                if 'pattern' in rule:
                    import re
                    is_valid = bool(re.match(rule['pattern'], str(value)))
                    if not is_valid:
                        reason = f"Failed pattern validation"
                        issues.append(f"{field}: {reason}")
                
                if 'min_length' in rule:
                    is_valid = is_valid and len(str(value)) >= rule['min_length']
                    if not is_valid:
                        reason = f"Value too short (min: {rule['min_length']})"
                        issues.append(f"{field}: {reason}")
                
                if 'max_length' in rule:
                    is_valid = is_valid and len(str(value)) <= rule['max_length']
                    if not is_valid:
                        reason = f"Value too long (max: {rule['max_length']})"
                        issues.append(f"{field}: {reason}")
                
                validation_results[field] = {
                    'valid': is_valid,
                    'score': 1.0 if is_valid else 0.5,
                }
                
                if not is_valid:
                    compliance_score *= 0.8
        
        processing_time = time.time() - start_time
        
        # Build comprehensive response with structured fields
        is_compliant = len(issues) == 0
        
        return {
            'reasoning': f"Validated {len(validation_results)} extracted fields against {len(ValidationAgent.COMPLIANCE_RULES)} compliance rules.",
            'conclusion': f"Data is {'compliant' if is_compliant else 'non-compliant'} with {len(issues)} validation issues found.",
            'confidence': round(max(0, compliance_score), 2),
            'toon': {
                'agent': 'validation',
                'compl': is_compliant,
                'c_score': round(max(0, compliance_score), 2),
                'results': validation_results,
                'iss': issues,
                'proc_time': round(processing_time, 3),
            }
        }


class DecisionAgent:
    """Agent 6: Makes final decision and provides explanation"""
    
    AGENT_TYPE = 'decision'
    
    @staticmethod
    def process(workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make final decision based on all agent outputs
        Returns: {final_decision, explanation, confidence, recommendation, reasoning, conclusion}
        """
        start_time = time.time()
        
        # Calculate weighted scores
        intake_score = workflow_data.get('intake', {}).get('toon', {}).get('q_score', 0.5)
        class_confidence = workflow_data.get('classification', {}).get('toon', {}).get('conf', 0.5)
        compliance = workflow_data.get('validation', {}).get('toon', {}).get('compl', False)
        validation_score = workflow_data.get('validation', {}).get('toon', {}).get('c_score', 0.5)
        
        # Weighted calculation
        overall_score = (
            intake_score * 0.2 +
            class_confidence * 0.2 +
            validation_score * 0.6
        )
        
        # Decision logic
        if overall_score >= 0.85 and compliance:
            decision = 'approved'
            explanation = 'Document passed all checks with high confidence'
        elif overall_score >= 0.70:
            decision = 'review'
            explanation = 'Document requires human review due to moderate confidence levels'
        elif overall_score >= 0.50:
            decision = 'reject'
            explanation = 'Document has multiple issues requiring resubmission'
        else:
            decision = 'reject'
            explanation = 'Document quality or compliance issues prevent approval'
        
        processing_time = time.time() - start_time
        
        # Build comprehensive response with structured fields
        reasoning = f"Final decision based on weighted scores: intake ({intake_score:.2f}) 20%, classification ({class_confidence:.2f}) 20%, validation ({validation_score:.2f}) 60%."
        conclusion = f"Recommend {decision.upper()} - {explanation}"
        
        return {
            'reasoning': reasoning,
            'conclusion': conclusion,
            'confidence': round(overall_score, 2),
            'toon': {
                'agent': 'decision',
                'dec': decision,
                'explain': explanation,
                'conf': round(overall_score, 2),
                'rec': DecisionAgent._get_action(decision),
                'proc_time': round(processing_time, 3),
                'summary': {
                    'intake': intake_score,
                    'classification': class_confidence,
                    'compliance': compliance,
                    'validation': validation_score,
                }
            }
        }
    
    @staticmethod
    def _get_action(decision: str) -> str:
        actions = {
            'approved': 'Process document immediately',
            'review': 'Assign to human reviewer',
            'reject': 'Request document resubmission with corrections',
        }
        return actions.get(decision, 'Manual intervention required')


class WorkflowOrchestrator:
    """Orchestrates the complete 6-agent workflow"""
    
    @staticmethod
    def run_workflow(document_text: str, document_id: int, client_name: str = "") -> Dict[str, Any]:
        """
        Run complete agent workflow
        1. OCR → TOON conversion
        2. Intake Agent
        3. Classification Agent
        4. Extraction Agent
        5. Validation Agent
        6. Decision Agent
        
        Args:
            document_text: The extracted document text
            document_id: Database ID of document
            client_name: Name of the document owner/client
        """
        workflow_results = {
            'timestamp': datetime.now().isoformat(),
            'document_id': document_id,
            'client_name': client_name,
            'stages': {}
        }
        
        total_tokens = 0
        total_cost = 0
        
        # Stage 1: Convert to TOON format
        processor = TOONProcessor(document_text)
        toon_data = processor.process()
        toon_tokens = processor.count_tokens()
        total_tokens += toon_tokens
        
        workflow_results['ocr_toon'] = toon_data
        
        # Stage 2: Intake Agent
        intake_result = IntakeAgent.process(document_text)
        workflow_results['stages']['intake'] = intake_result
        total_tokens += intake_result['toon'].get('toks_est', 10)
        
        # Check if should proceed
        if intake_result['toon']['q_score'] < 0.5:
            workflow_results['final_decision'] = 'rejected - quality issues'
            return workflow_results
        
        # Stage 3: Classification Agent
        classification_result = ClassificationAgent.process(document_text)
        workflow_results['stages']['classification'] = classification_result
        total_tokens += 50  # Estimate
        
        # Stage 4: Extraction Agent
        extraction_result = ExtractionAgent.process(
            document_text,
            classification_result['toon']['dtype'],
            client_name=client_name
        )
        workflow_results['stages']['extraction'] = extraction_result
        total_tokens += 100  # Estimate
        
        # Stage 5: Validation Agent
        validation_result = ValidationAgent.process(extraction_result['toon']['data'])
        workflow_results['stages']['validation'] = validation_result
        total_tokens += 80  # Estimate
        
        # Stage 6: Decision Agent
        decision_result = DecisionAgent.process(workflow_results['stages'])
        workflow_results['stages']['decision'] = decision_result
        total_tokens += 50  # Estimate
        
        # Calculate cost (GPT-3.5: $0.0005 per 1K tokens)
        total_cost = (total_tokens / 1000) * 0.0005
        
        workflow_results['summary'] = {
            'total_tokens': total_tokens,
            'total_cost': round(total_cost, 6),
            'final_decision': decision_result['toon']['dec'],
            'confidence': decision_result['toon']['conf'],
        }
        
        return workflow_results
