"""
LangChain + Google Gemini 2.0 Flash Lite Integration for AI Agents
Provides LLM-powered responses with CoStar prompt engineering.

NOTE: LLM is ADVISORY ONLY
- Cannot override fraud signals (fraud_score >= 40)
- Cannot override compliance requirements (compliance < 90%)
- Must explain all inconsistencies
- Never makes final approval decisions alone
"""

import os
import json
from typing import Dict, Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
import logging

logger = logging.getLogger(__name__)


class GeminiLLMHandler:
    """
    Handle LLM interactions with Google Gemini 2.0 Flash Lite using LangChain.
    Uses CoStar method prompts for structured responses.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash-lite"):
        """
        Initialize Gemini LLM handler.
        
        Args:
            api_key: Google API key (uses GOOGLE_API_KEY env var if not provided)
            model: Model name (default: gemini-2.0-flash-lite)
        """
        self.api_key = api_key or os.getenv('GOOGLE_API_KEY')
        self.model_name = model
        
        if not self.api_key:
            logger.warning("GOOGLE_API_KEY not found. Set it in environment or provide as parameter.")
            self.llm = None
        else:
            try:
                self.llm = ChatGoogleGenerativeAI(
                    model=model,
                    google_api_key=self.api_key,
                    temperature=0.3,  # Lower temp for more consistent, factual responses
                    top_p=0.9,
                    top_k=40,
                )
                logger.info(f"✅ Gemini LLM initialized: {model}")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini LLM: {e}")
                self.llm = None
    
    def is_available(self) -> bool:
        """Check if LLM is available and configured."""
        return self.llm is not None
    
    def apply_decision_guardrails(
        self,
        llm_response: Dict[str, Any],
        fraud_result: Dict[str, Any],
        ocr_result: Dict[str, Any],
        rule_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply guardrails to LLM decision to ensure fraud signals are respected.
        LLM is ADVISORY ONLY - cannot override fraud signals.
        
        Args:
            llm_response: LLM's decision/recommendation
            fraud_result: Fraud scoring results
            ocr_result: OCR quality results
            rule_result: Rule validation results
        
        Returns:
            Dict with guarded decision:
            {
                'approved': bool,
                'decision': str (approved|review|rejected),
                'reason': str,
                'llm_overridden': bool,
                'guardrail_triggered': str or None,
                'explanation': str
            }
        """
        try:
            # Import guardrails here to avoid circular imports
            from .llm_guardrails import LLMGuardrails
            
            guardrails = LLMGuardrails()
            
            # Check if LLM decision is valid against guardrails
            is_valid, reason, safe_decision = guardrails.check_llm_decision_validity(
                llm_decision=llm_response,
                fraud_result=fraud_result,
                ocr_result=ocr_result,
                rule_result=rule_result
            )
            
            return safe_decision
        
        except ImportError:
            logger.warning("LLMGuardrails not available, returning LLM response as-is")
            return llm_response
        except Exception as e:
            logger.error(f"Error applying guardrails: {e}")
            # Fail-safe: escalate to human review if guardrails fail
            return {
                'approved': False,
                'decision': 'review',
                'reason': 'System safeguard: escalating to human review',
                'llm_overridden': True,
                'guardrail_triggered': 'system_error',
                'explanation': f'Guardrails check failed: {str(e)}'
            }
    
    def invoke_with_costar(
        self,
        agent_name: str,
        context: str,
        objective: str,
        style: str,
        tone: str,
        audience: str,
        response_format: str,
        document_text: str
    ) -> Dict[str, Any]:
        """
        Invoke LLM with CoStar method prompt structure.
        
        Args:
            agent_name: Name of the agent calling this
            context: Background information
            objective: Clear goal
            style: Format and style
            tone: Emotional tenor
            audience: Target audience
            response_format: Expected output format
            document_text: Document content to process
        
        Returns:
            Dict with LLM response and metadata
        """
        if not self.is_available():
            logger.warning(f"LLM not available for {agent_name}")
            return self._fallback_response(agent_name)
        
        try:
            # Build CoStar prompt
            costar_prompt = f"""
# CONTEXT
{context}

# OBJECTIVE
{objective}

# STYLE
{style}

# TONE
{tone}

# AUDIENCE
{audience}

# RESPONSE FORMAT
{response_format}

---

# DOCUMENT TO PROCESS
{document_text[:2000]}  # Limit input to avoid token overload

Please respond in the exact format specified above.
"""
            
            # Call LLM
            messages = [HumanMessage(content=costar_prompt)]
            response = self.llm.invoke(messages)
            
            # Parse response
            response_text = response.content
            
            # Try to parse as JSON if response format requests it
            try:
                if "JSON" in response_format.upper():
                    # Extract JSON from response
                    json_start = response_text.find('{')
                    json_end = response_text.rfind('}') + 1
                    if json_start >= 0 and json_end > json_start:
                        json_str = response_text[json_start:json_end]
                        parsed_response = json.loads(json_str)
                    else:
                        parsed_response = {"raw_response": response_text}
                else:
                    parsed_response = {"response": response_text}
            except json.JSONDecodeError:
                parsed_response = {"response": response_text}
            
            return {
                "success": True,
                "agent": agent_name,
                "response": parsed_response,
                "model": self.model_name,
                "status": "completed",
            }
        
        except Exception as e:
            logger.error(f"Error invoking LLM for {agent_name}: {e}")
            return self._fallback_response(agent_name)
    
    def _fallback_response(self, agent_name: str) -> Dict[str, Any]:
        """Return fallback response when LLM is not available."""
        return {
            "success": False,
            "agent": agent_name,
            "response": {"error": "LLM not available"},
            "model": self.model_name,
            "status": "fallback",
        }


# Global LLM handler instance
_llm_handler: Optional[GeminiLLMHandler] = None


def get_llm_handler() -> GeminiLLMHandler:
    """Get or create global LLM handler instance."""
    global _llm_handler
    if _llm_handler is None:
        _llm_handler = GeminiLLMHandler()
    return _llm_handler


def invoke_gemini_intake_agent(
    document_text: str,
    context: str = "You are an expert document quality assessor.",
    costar_prompt: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Invoke Gemini for Intake Agent (quality assessment).
    
    Args:
        document_text: Document to assess
        context: CoStar context
        costar_prompt: Full CoStar prompt dict
    
    Returns:
        Dict with quality assessment
    """
    handler = get_llm_handler()
    
    if not costar_prompt:
        costar_prompt = {
            "context": context,
            "objective": "Assess document quality and readability. Return quality_score 0-1, readability level, word count, and any issues found.",
            "style": "Technical assessment",
            "tone": "Professional and objective",
            "audience": "Document processing system",
            "response_format": "JSON with keys: quality_score (float 0-1), readability (str), word_count (int), issues (list), recommendation (str)",
        }
    
    return handler.invoke_with_costar(
        agent_name="intake",
        document_text=document_text,
        **costar_prompt
    )


def invoke_gemini_classification_agent(
    document_text: str,
    context: str = "You are an expert document classifier.",
    costar_prompt: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Invoke Gemini for Classification Agent (document type detection).
    
    Args:
        document_text: Document to classify
        context: CoStar context
        costar_prompt: Full CoStar prompt dict
    
    Returns:
        Dict with classification results
    """
    handler = get_llm_handler()
    
    if not costar_prompt:
        costar_prompt = {
            "context": context,
            "objective": "Classify document type with high confidence. Choose from: passport, invoice, utility_bill, insurance_policy, contract, other.",
            "style": "Classification report",
            "tone": "Confident and definitive",
            "audience": "Document processing system",
            "response_format": "JSON with keys: document_type (str), confidence (float 0-1), matched_patterns (list), recommendation (str)",
        }
    
    return handler.invoke_with_costar(
        agent_name="classification",
        document_text=document_text,
        **costar_prompt
    )


def invoke_gemini_extraction_agent(
    document_text: str,
    context: str = "You are an expert information extractor.",
    costar_prompt: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Invoke Gemini for Extraction Agent (data extraction).
    
    Args:
        document_text: Document to extract from
        context: CoStar context
        costar_prompt: Full CoStar prompt dict
    
    Returns:
        Dict with extracted fields and confidence scores
    """
    handler = get_llm_handler()
    
    if not costar_prompt:
        costar_prompt = {
            "context": context,
            "objective": "Extract key information from document. Look for: email, phone, dates, amounts, names, account numbers.",
            "style": "Structured data extraction",
            "tone": "Precise and accurate",
            "audience": "Document processing system",
            "response_format": "JSON with keys: email (str), phone (str), date (str), amount (str), names (list), confidence_scores (dict)",
        }
    
    return handler.invoke_with_costar(
        agent_name="extraction",
        document_text=document_text,
        **costar_prompt
    )


def invoke_gemini_validation_agent(
    extracted_data: Dict[str, Any],
    compliance_rules: Optional[Dict[str, Any]] = None,
    context: str = "You are an expert compliance validator.",
    costar_prompt: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Invoke Gemini for Validation Agent (compliance check).
    
    Args:
        extracted_data: Data extracted by extraction agent
        compliance_rules: Rules to validate against
        context: CoStar context
        costar_prompt: Full CoStar prompt dict
    
    Returns:
        Dict with validation results
    """
    handler = get_llm_handler()
    
    if not costar_prompt:
        costar_prompt = {
            "context": context,
            "objective": "Validate extracted data against compliance rules. Check format, completeness, and validity.",
            "style": "Compliance assessment",
            "tone": "Rigorous and thorough",
            "audience": "Document processing system",
            "response_format": "JSON with keys: is_compliant (bool), compliance_score (float 0-1), issues (list), recommendations (list)",
        }
    
    # Convert extracted data to text for processing
    data_text = json.dumps(extracted_data, indent=2)
    if compliance_rules:
        data_text += f"\n\nCompliance Rules:\n{json.dumps(compliance_rules, indent=2)}"
    
    return handler.invoke_with_costar(
        agent_name="validation",
        document_text=data_text,
        **costar_prompt
    )


def invoke_gemini_decision_agent(
    all_results: Dict[str, Any],
    fraud_result: Optional[Dict[str, Any]] = None,
    ocr_result: Optional[Dict[str, Any]] = None,
    rule_result: Optional[Dict[str, Any]] = None,
    context: str = "You are an expert decision maker for document processing.",
    costar_prompt: Optional[Dict[str, str]] = None,
    apply_guardrails: bool = True
) -> Dict[str, Any]:
    """
    Invoke Gemini for Decision Agent (final decision making).
    
    NOTE: This is ADVISORY ONLY. The LLM recommendation is subject to guardrails.
    Fraud signals, compliance requirements, and OCR quality cannot be overridden
    by LLM confidence.
    
    Args:
        all_results: Results from all previous agents
        fraud_result: Fraud scoring results (for guardrails)
        ocr_result: OCR quality results (for guardrails)
        rule_result: Rule validation results (for guardrails)
        context: CoStar context
        costar_prompt: Full CoStar prompt dict
        apply_guardrails: Whether to apply guardrails to LLM decision (default True)
    
    Returns:
        Dict with final decision (LLM recommendation + guardrails)
    """
    handler = get_llm_handler()
    
    if not costar_prompt:
        costar_prompt = {
            "context": context,
            "objective": "Provide advisory recommendation on document: approve, review, or reject. Consider all agent results. Explain any inconsistencies.",
            "style": "Decision advisory",
            "tone": "Professional and balanced",
            "audience": "Document processing system with compliance oversight",
            "response_format": "JSON with keys: recommendation (str: 'approved'|'review'|'rejected'), explanation (str), confidence (float 0-1), inconsistencies (list)",
        }
    
    # Convert results to text
    results_text = json.dumps(all_results, indent=2)
    
    # Get LLM response
    llm_response = handler.invoke_with_costar(
        agent_name="decision",
        document_text=results_text,
        **costar_prompt
    )
    
    # Apply guardrails to ensure fraud signals are respected
    if apply_guardrails and fraud_result and ocr_result and rule_result:
        # Extract recommendation from LLM response
        llm_decision = llm_response.get('response', {})
        if isinstance(llm_decision, str):
            # Try to parse if JSON string
            try:
                llm_decision = json.loads(llm_decision)
            except json.JSONDecodeError:
                llm_decision = {'recommendation': 'review', 'explanation': llm_decision}
        
        # Apply guardrails
        guarded_response = handler.apply_decision_guardrails(
            llm_response=llm_decision,
            fraud_result=fraud_result,
            ocr_result=ocr_result,
            rule_result=rule_result
        )
        
        # Return guarded decision
        return {
            'success': True,
            'agent': 'decision_with_guardrails',
            'response': guarded_response,
            'model': handler.model_name,
            'status': 'completed',
            'guardrails_applied': True,
            'original_llm_response': llm_decision
        }
    
    return llm_response
