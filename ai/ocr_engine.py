"""
OCR Engine for extracting text from PDF and image files.
Supports PDF, PNG, JPG, and other image formats.
Integrates with document workflow for agent processing.
"""

import os
import io
from typing import Dict, Any, Optional, Tuple, TYPE_CHECKING
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from PIL import Image

try:
    import pdf2image
    from PIL import Image
    import pytesseract
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logger.warning("PDF/OCR libraries not installed. Install: pip install pdf2image pillow pytesseract")


class OCREngine:
    """Handle OCR extraction from PDF and image files"""
    
    # Supported file extensions
    SUPPORTED_FORMATS = {
        'pdf': 'application/pdf',
        'png': 'image/png',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'bmp': 'image/bmp',
        'tiff': 'image/tiff',
    }
    
    # OCR confidence thresholds
    HIGH_CONFIDENCE = 0.85
    MEDIUM_CONFIDENCE = 0.70
    LOW_CONFIDENCE = 0.50
    
    def __init__(self):
        self.ocr_available = PDF_AVAILABLE
        if not self.ocr_available:
            logger.warning("OCR functionality disabled - required libraries not installed")
    
    def extract_text_from_file(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF or image file.
        
        Args:
            file_path: Path to the file (PDF or image)
        
        Returns:
            {
                'success': bool,
                'text': str (extracted text),
                'confidence': float (0-1),
                'page_count': int,
                'format': str (pdf/image),
                'errors': list,
                'warnings': list,
            }
        """
        if not self.ocr_available:
            return self._get_error_response("OCR libraries not available")
        
        try:
            file_ext = Path(file_path).suffix.lower().lstrip('.')
            
            if file_ext == 'pdf':
                return self._extract_from_pdf(file_path)
            elif file_ext in ['png', 'jpg', 'jpeg', 'bmp', 'tiff']:
                return self._extract_from_image(file_path)
            else:
                return self._get_error_response(f"Unsupported file format: {file_ext}")
        
        except Exception as e:
            logger.error(f"OCR extraction failed: {str(e)}")
            return self._get_error_response(f"Extraction failed: {str(e)}")
    
    def _extract_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract text from PDF file"""
        try:
            # Convert PDF to images
            images = pdf2image.convert_from_path(file_path)
            
            all_text = []
            all_confidence = []
            errors = []
            
            for page_num, image in enumerate(images, 1):
                try:
                    # Extract text from image using Tesseract
                    text = pytesseract.image_to_string(image)
                    confidence = self._estimate_confidence(text)
                    
                    all_text.append(f"--- Page {page_num} ---\n{text}")
                    all_confidence.append(confidence)
                    
                except Exception as e:
                    errors.append(f"Error on page {page_num}: {str(e)}")
                    logger.warning(f"Failed to extract page {page_num}: {str(e)}")
            
            if not all_text:
                return self._get_error_response("No text extracted from PDF")
            
            avg_confidence = sum(all_confidence) / len(all_confidence) if all_confidence else 0.0
            
            return {
                'success': True,
                'text': '\n'.join(all_text),
                'confidence': round(avg_confidence, 3),
                'page_count': len(images),
                'format': 'pdf',
                'errors': errors,
                'warnings': self._get_warnings(avg_confidence),
            }
        
        except Exception as e:
            logger.error(f"PDF extraction failed: {str(e)}")
            return self._get_error_response(f"PDF extraction failed: {str(e)}")
    
    def _extract_from_image(self, file_path: str) -> Dict[str, Any]:
        """Extract text from image file"""
        try:
            image = Image.open(file_path)
            
            # Preprocess image for better OCR (optional)
            # image = self._preprocess_image(image)
            
            text = pytesseract.image_to_string(image)
            confidence = self._estimate_confidence(text)
            
            if not text.strip():
                return self._get_error_response("No text detected in image")
            
            return {
                'success': True,
                'text': text,
                'confidence': round(confidence, 3),
                'page_count': 1,
                'format': 'image',
                'errors': [],
                'warnings': self._get_warnings(confidence),
            }
        
        except Exception as e:
            logger.error(f"Image extraction failed: {str(e)}")
            return self._get_error_response(f"Image extraction failed: {str(e)}")
    
    def _estimate_confidence(self, text: str) -> float:
        """
        Estimate OCR confidence based on text quality.
        Higher scores indicate better OCR quality.
        """
        if not text or len(text.strip()) < 10:
            return 0.3
        
        score = 1.0
        
        # Check for common OCR errors
        ocr_error_patterns = {
            '|': -0.02,  # Vertical line OCR error
            'rn': -0.01,  # rn instead of m
            '[]': -0.02,  # Brackets instead of text
            '()': -0.01,  # Parentheses issues
        }
        
        for pattern, penalty in ocr_error_patterns.items():
            if pattern in text:
                score += penalty
        
        # Check for reasonable word count (suggests good extraction)
        words = len(text.split())
        if words > 100:
            score += 0.1  # Good extraction
        elif words < 10:
            score -= 0.2  # Poor extraction
        
        # Check for mixed case (better OCR usually)
        has_upper = any(c.isupper() for c in text)
        has_lower = any(c.islower() for c in text)
        if has_upper and has_lower:
            score += 0.05
        
        return max(0.0, min(1.0, score))
    
    def _get_warnings(self, confidence: float) -> list:
        """Generate warnings based on confidence level"""
        warnings = []
        
        if confidence < self.HIGH_CONFIDENCE:
            warnings.append(f"Medium OCR quality detected (confidence: {confidence:.0%})")
        
        if confidence < self.MEDIUM_CONFIDENCE:
            warnings.append("Low OCR quality - results may need manual verification")
        
        if confidence < self.LOW_CONFIDENCE:
            warnings.append("Very low OCR quality - manual review strongly recommended")
        
        return warnings
    
    def _get_error_response(self, error_message: str) -> Dict[str, Any]:
        """Return standardized error response"""
        return {
            'success': False,
            'text': '',
            'confidence': 0.0,
            'page_count': 0,
            'format': 'unknown',
            'errors': [error_message],
            'warnings': [],
        }
    
    def _split_into_chunks(self, text: str, num_chunks: int = 3) -> list:
        """
        Split document text into equal chunks for granular analysis.
        
        Args:
            text: Document text
            num_chunks: Number of chunks to split into (default: 3)
        
        Returns:
            List of text chunks with metadata
        """
        if not text:
            return []
        
        lines = text.split('\n')
        lines_per_chunk = max(1, len(lines) // num_chunks)
        
        chunks = []
        for i in range(num_chunks):
            start_idx = i * lines_per_chunk
            if i == num_chunks - 1:  # Last chunk gets remaining lines
                end_idx = len(lines)
            else:
                end_idx = start_idx + lines_per_chunk
            
            chunk_text = '\n'.join(lines[start_idx:end_idx])
            chunks.append({
                'index': i + 1,
                'text': chunk_text,
                'lines': lines[start_idx:end_idx],
                'line_count': len(lines[start_idx:end_idx]),
                'fraud_score': 0,
                'findings': []
            })
        
        return chunks
    
    def _analyze_chunk(self, chunk: Dict, chunk_index: int) -> Dict:
        """
        Analyze a single document chunk for fraud.
        
        Args:
            chunk: Chunk dictionary with text
            chunk_index: Chunk number (1, 2, 3)
        
        Returns:
            Analysis results for the chunk
        """
        import re
        from datetime import datetime, timedelta
        
        analysis = {
            'chunk_number': chunk_index,
            'findings': [],
            'score': 0,
            'has_fraud_signals': False
        }
        
        text = chunk['text']
        text_lower = text.lower()
        
        # Check for date inconsistencies in this chunk
        dates_found = re.findall(r'\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}', text)
        if len(dates_found) > len(set(dates_found)) and len(dates_found) > 2:
            # Multiple different dates in same chunk
            analysis['findings'].append({
                'type': 'Date Inconsistency',
                'severity': 'medium',
                'details': f'Found {len(dates_found)} dates with {len(set(dates_found))} unique values'
            })
            analysis['score'] += 15
            analysis['has_fraud_signals'] = True
        
        # Check for data contradictions (common fraud pattern)
        contradiction_patterns = [
            (r'(?:approved|compliant)\s+.*(?:rejected|denied)', 'Document Status Contradiction'),
            (r'(?:valid|active)\s+.*(?:expired|invalid)', 'Policy Status Contradiction'),
            (r'(?:confirmed|verified)\s+.*(?:unconfirmed|unverified)', 'Verification Contradiction'),
        ]
        
        for pattern, contradiction_type in contradiction_patterns:
            if re.search(pattern, text_lower):
                analysis['findings'].append({
                    'type': 'Data Contradiction',
                    'severity': 'high',
                    'details': contradiction_type
                })
                analysis['score'] += 20
                analysis['has_fraud_signals'] = True
        
        # Check for incomplete information (missing data patterns)
        missing_patterns = [
            (r'(?:amount|value|total)\s*[:=]?\s*(?:\?|n/a|unknown|—|-)', 'Missing Amount'),
            (r'(?:name|holder|insured)\s*[:=]?\s*(?:\?|n/a|unknown|—|-)', 'Missing Name'),
            (r'(?:date|period|term)\s*[:=]?\s*(?:\?|n/a|unknown|—|-)', 'Missing Date'),
        ]
        
        missing_count = 0
        for pattern, missing_type in missing_patterns:
            if re.search(pattern, text_lower):
                missing_count += 1
        
        if missing_count >= 2:
            analysis['findings'].append({
                'type': 'Missing Critical Information',
                'severity': 'high',
                'details': f'{missing_count} critical fields missing or unknown'
            })
            analysis['score'] += 25
            analysis['has_fraud_signals'] = True
        
        # Check for document footer/signature anomalies
        if 'signature' in text_lower or 'signed' in text_lower:
            # Check if signature appears too early (forgery pattern)
            if chunk_index == 1 and ('signature' in text_lower or 'signed' in text_lower):
                analysis['findings'].append({
                    'type': 'Signature Anomaly',
                    'severity': 'medium',
                    'details': 'Signature appears in header/first section (unusual location)'
                })
                analysis['score'] += 10
                analysis['has_fraud_signals'] = True
        
        return analysis

    def detect_fraud_and_dangers(self, text: str) -> Dict[str, Any]:
        """
        Detect potential fraud, document tampering, and dangerous content.
        Uses chunk-based analysis for granular detection.
        
        Returns:
            {
                'is_suspicious': bool,
                'risk_level': 'safe' | 'medium' | 'high',
                'fraud_indicators': list,
                'danger_flags': list,
                'manipulation_score': int (0-100),
                'recommendations': list,
                'chunk_analysis': list,
            }
        """
        result = {
            'is_suspicious': False,
            'risk_level': 'safe',
            'fraud_indicators': [],
            'danger_flags': [],
            'manipulation_score': 0,
            'recommendations': [],
            'analysis': {},
            'chunk_analysis': []
        }
        
        if not text or len(text) < 10:
            return result
        
        text_lower = text.lower()
        
        # 1. Check for obvious dangerous keywords FIRST (highest priority)
        dangerous_keywords = {
            'fraud': 'fraudulent_content',
            'forgery': 'document_tampering',
            'counterfeit': 'fake_document',
            'threat': 'threatening_content',
            'violence': 'violent_content',
            'terrorism': 'terrorism_content',
            'bomb': 'explosive_mention',
            'extort': 'extortion_attempt',
            'blackmail': 'blackmail_attempt',
        }
        
        found_dangerous = []
        for keyword, category in dangerous_keywords.items():
            if keyword in text_lower:
                # Get context around the keyword
                idx = text_lower.find(keyword)
                context = text[max(0, idx-40):idx+80]
                
                found_dangerous.append({
                    'keyword': keyword,
                    'category': category,
                    'severity': 'high',
                    'context': context.replace('\n', ' ')[:100]
                })
                result['manipulation_score'] += 25
        
        result['danger_flags'] = found_dangerous
        
        # CHUNK-BASED ANALYSIS: Split document into 3 parts for granular fraud detection
        chunks = self._split_into_chunks(text, num_chunks=3)
        chunk_scores = []
        
        for chunk in chunks:
            chunk_analysis = self._analyze_chunk(chunk, chunk['index'])
            result['chunk_analysis'].append(chunk_analysis)
            chunk_scores.append(chunk_analysis['score'])
            
            # Add findings from chunks to main results
            if chunk_analysis['has_fraud_signals']:
                result['is_suspicious'] = True
                result['manipulation_score'] += chunk_analysis['score']
                
                # Add chunk findings to fraud indicators
                for finding in chunk_analysis['findings']:
                    result['fraud_indicators'].append({
                        'type': finding['type'],
                        'severity': finding['severity'],
                        'details': f"[Chunk {chunk['index']}] {finding['details']}",
                        'action': 'Manual review recommended'
                    })
        
        # Determine if any chunk has high fraud signals (automatic block)
        if any(score >= 20 for score in chunk_scores):
            result['risk_level'] = 'high'
            result['is_suspicious'] = True
        elif any(score >= 15 for score in chunk_scores):
            result['risk_level'] = 'medium'
            result['is_suspicious'] = True
        
        # 2. Check for expired policy patterns
        # Look for common date formats and expiry indicators
        import re
        from datetime import datetime, timedelta
        
        # More flexible expiry patterns
        expiry_patterns = [
            r'expiry\s*(?:date|d)?\s*[:=]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
            r'expir(?:y|ed)\s*(?:date|d)?\s*[:=]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
            r'exp(?:iry)?\s*date?\s*[:=]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
            r'(?:until|expires?|valid until)\s*[:=]?\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4})',
        ]
        
        found_expiry = False
        for pattern in expiry_patterns:
            matches = re.finditer(pattern, text_lower)
            for match in matches:
                try:
                    date_str = match.group(1)
                    # Try to parse as MM/DD/YYYY or DD-MM-YYYY
                    for date_format in ['%m/%d/%Y', '%d/%m/%Y', '%m-%d-%Y', '%d-%m-%Y', '%Y-%m-%d']:
                        try:
                            expiry = datetime.strptime(date_str, date_format)
                            today = datetime.now()
                            
                            # If policy expired more than 6 months ago
                            if expiry < today - timedelta(days=180):
                                if not found_expiry:  # Only add once
                                    result['fraud_indicators'].append({
                                        'type': 'Document Validity',
                                        'severity': 'medium',
                                        'details': f'Policy expired on {date_str} (more than 6 months ago)',
                                        'action': 'Requires manual review'
                                    })
                                    result['is_suspicious'] = True
                                    result['risk_level'] = 'medium'
                                    result['manipulation_score'] += 20
                                    found_expiry = True
                                break
                        except:
                            pass
                except:
                    pass
        
        # 3. Check for excessive repetition (document duplication fraud)
        lines = text.split('\n')
        line_counts = {}
        
        for line in lines:
            clean_line = line.strip()
            if len(clean_line) > 15:  # Only substantial lines
                line_counts[clean_line] = line_counts.get(clean_line, 0) + 1
        
        repeated_lines = {line: count for line, count in line_counts.items() if count > 2}
        
        if repeated_lines:
            result['fraud_indicators'].append({
                'type': 'excessive_repetition',
                'severity': 'high' if len(repeated_lines) >= 5 else 'medium',
                'details': f'{len(repeated_lines)} lines repeated 3+ times',
                'action': 'Manual review recommended'
            })
            result['manipulation_score'] += 20
        
        # 4. Check for document structure anomalies
        word_count = len(text.split())
        
        # Suspiciously short document
        if word_count < 15:
            result['fraud_indicators'].append({
                'type': 'suspiciously_short',
                'severity': 'medium',
                'details': f'Document only {word_count} words',
                'action': 'Verify document completeness'
            })
            result['manipulation_score'] += 10
        
        # 5. Check for unusual character patterns (OCR manipulation)
        special_chars = sum(1 for c in text if not c.isalnum() and not c.isspace())
        special_ratio = special_chars / len(text) if text else 0
        
        if special_ratio > 0.20:  # More than 20% special characters
            result['fraud_indicators'].append({
                'type': 'unusual_characters',
                'severity': 'medium',
                'details': f'{special_ratio:.1%} special characters (expected <15%)',
                'action': 'Check for OCR errors or document damage'
            })
            result['manipulation_score'] += 10
        
        # 5. Check for suspicious number patterns (altered amounts, dates)
        import re
        
        # Look for suspicious large numbers
        large_numbers = re.findall(r'\b\d{6,}\b', text)
        if len(large_numbers) > 10:
            result['fraud_indicators'].append({
                'type': 'suspicious_numbers',
                'severity': 'low',
                'details': f'Found {len(large_numbers)} large numbers',
                'action': 'Verify financial amounts and dates'
            })
            result['manipulation_score'] += 5
        
        # 6. Check for blank/zero values in financial documents
        if any(pattern in text_lower for pattern in ['amount: 0', 'value: 0', 'total: 0']):
            result['fraud_indicators'].append({
                'type': 'zero_amounts',
                'severity': 'medium',
                'details': 'Zero values found where amounts expected',
                'action': 'Verify document authenticity'
            })
            result['manipulation_score'] += 15
        
        # Store analysis details
        result['analysis'] = {
            'word_count': word_count,
            'line_count': len(lines),
            'unique_lines': len(line_counts),
            'special_char_ratio': round(special_ratio, 3),
            'large_numbers_found': len(large_numbers),
        }
        
        # Determine final risk level based on all signals
        # If already determined by specific checks (e.g., expiry), don't override
        if result['risk_level'] == 'safe':  # Only update if still at default
            if result['manipulation_score'] >= 50 or len(result['danger_flags']) > 0:
                result['risk_level'] = 'high'
                result['is_suspicious'] = True
                result['recommendations'].append('🚨 ALERT: High-risk document - Escalate to compliance officer')
                result['recommendations'].append('- Verify document source and chain of custody')
                result['recommendations'].append('- Request original physical document')
            elif result['manipulation_score'] >= 25:
                result['risk_level'] = 'medium'
                result['is_suspicious'] = True
                result['recommendations'].append('⚠️ Caution: Document has potential issues - Manual review recommended')
                result['recommendations'].append('- Inspect problematic areas manually')
            else:
                result['risk_level'] = 'safe'
                result['recommendations'].append('✓ Document appears safe - Proceed with normal workflow')
        else:
            # Risk level was set by specific check, add appropriate recommendations
            if result['risk_level'] == 'medium':
                result['recommendations'].append('⚠️ Caution: Document has been flagged - Manual review recommended')
            elif result['risk_level'] == 'high':
                result['recommendations'].append('🚨 ALERT: High-risk document - Escalate to compliance officer')
        
        return result
    
    def _preprocess_image(self, image: "Image.Image") -> "Image.Image":
        """
        Preprocess image for better OCR results.
        Applies grayscale, contrast enhancement, etc.
        """
        try:
            from PIL import ImageEnhance
            
            # Convert to grayscale
            if image.mode != 'L':
                image = image.convert('L')
            
            # Enhance contrast
            enhancer = ImageEnhance.Contrast(image)
            image = enhancer.enhance(1.5)
            
            # Enhance sharpness
            enhancer = ImageEnhance.Sharpness(image)
            image = enhancer.enhance(1.5)
            
            return image
        except Exception as e:
            logger.warning(f"Image preprocessing failed: {str(e)}")
            return image
    
    def extract_client_name(self, text: str) -> str:
        """
        Extract client/policyholder name from document.
        Looks for common patterns in insurance documents.
        
        Returns: Client name or empty string if not found
        """
        if not text:
            return ""
        
        import re
        
        # List of words to filter out (placeholders and non-names)
        filter_words = {
            'date', 'type', 'number', 'address', 'email', 'phone', 'details',
            'information', 'name', 'policy', 'client', 'policyholder', 'full',
            'national', 'cin', 'id', 'matricule', 'vehicle', 'brand', 'model',
            'year', 'registration', 'chassis', 'premium', 'amount', 'coverage',
            'status', 'active', 'issued', 'authorized', 'signature', 'company',
            'stamp', 'morocco', 'insurance', 'provider', 'issuing', 'by', 'of'
        }
        
        # More specific patterns to match names
        patterns = [
            # Pattern 1: "Full Name: FIRSTNAME LASTNAME" (captured part)
            r'(?:Full Name|Policyholder|Client Name|Full name|FULL NAME|Nom Complet|Titulaire|Name)\s*:\s*([A-Z][A-Za-z\s\-]+?)(?:\s{2,}|,|\n|$)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.MULTILINE)
            for match in matches:
                name = match.group(1).strip()
                
                # Clean up the name
                name = re.sub(r'\s+', ' ', name)  # Remove extra spaces
                name = name.split('\n')[0]  # Take only first line
                name = name.split(',')[0].strip()  # Take before comma if present
                
                # Remove trailing field labels
                name = re.sub(r'\s+(National|ID|CIN|Matricule|Date|Address|Email|Phone|National ID).*$', '', name, flags=re.IGNORECASE)
                name = name.strip()
                
                # Check if name should be filtered
                words_lower = [w.lower() for w in name.split()]
                
                # Filter out if all words are in filter list or if name is too short
                if all(w in filter_words for w in words_lower) or len(name) < 5:
                    continue
                
                # Check length and format
                if 3 < len(name) < 60:
                    # Must have at least 2 parts (first name + last name)
                    parts = name.split()
                    if len(parts) >= 2 and all(len(p) > 1 for p in parts):
                        return name
        
        return ""


class DocumentExtractor:
    """
    High-level interface for extracting structured data from documents.
    Combines OCR with text processing for agent workflow.
    """
    
    def __init__(self):
        self.ocr_engine = OCREngine()
    
    def extract_document_data(self, file_path: str, document_id: int) -> Dict[str, Any]:
        """
        Extract all data from document for agent processing.
        
        Args:
            file_path: Path to document file
            document_id: Database ID of document
        
        Returns:
            {
                'document_id': int,
                'raw_text': str,
                'metadata': {
                    'confidence': float,
                    'page_count': int,
                    'format': str,
                    'extraction_time': float,
                    'errors': list,
                    'warnings': list,
                },
                'is_valid': bool,
                'ready_for_processing': bool,
                'fraud_detection': {
                    'is_suspicious': bool,
                    'risk_level': str,
                    'fraud_indicators': list,
                    'danger_flags': list,
                }
            }
        """
        import time
        
        start_time = time.time()
        
        # Extract text using OCR
        ocr_result = self.ocr_engine.extract_text_from_file(file_path)
        extraction_time = time.time() - start_time
        
        # Check if extraction was successful
        is_valid = ocr_result.get('success', False)
        raw_text = ocr_result.get('text', '')
        
        # Run fraud and danger detection
        fraud_detection = self.ocr_engine.detect_fraud_and_dangers(raw_text)
        
        # Extract client name from document
        client_name = self.ocr_engine.extract_client_name(raw_text)
        
        # Determine if ready for processing
        # Don't block processing for fraud detection, but flag it
        ready_for_processing = (
            is_valid and 
            len(raw_text.strip()) >= 50 and  # Minimum text length
            ocr_result.get('confidence', 0) >= OCREngine.MEDIUM_CONFIDENCE
        )
        
        return {
            'document_id': document_id,
            'raw_text': raw_text,
            'client_name': client_name,
            'metadata': {
                'confidence': ocr_result.get('confidence', 0.0),
                'page_count': ocr_result.get('page_count', 0),
                'format': ocr_result.get('format', 'unknown'),
                'extraction_time': round(extraction_time, 3),
                'errors': ocr_result.get('errors', []),
                'warnings': ocr_result.get('warnings', []),
            },
            'is_valid': is_valid,
            'ready_for_processing': ready_for_processing,
            'fraud_detection': {
                'is_suspicious': fraud_detection.get('is_suspicious', False),
                'risk_level': fraud_detection.get('risk_level', 'safe'),
                'manipulation_score': fraud_detection.get('manipulation_score', 0),
                'fraud_indicators': fraud_detection.get('fraud_indicators', []),
                'danger_flags': fraud_detection.get('danger_flags', []),
                'recommendations': fraud_detection.get('recommendations', []),
            }
        }
    
    def batch_extract(self, file_paths: list) -> list:
        """Extract data from multiple documents"""
        results = []
        for idx, file_path in enumerate(file_paths, 1):
            result = self.extract_document_data(file_path, idx)
            results.append(result)
        return results
