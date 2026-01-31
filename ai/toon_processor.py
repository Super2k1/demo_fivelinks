"""
TOON (Token Oriented Object Notation) Processor

A lightweight format for representing document data to minimize LLM token usage.
TOON uses:
- Abbreviated keys to reduce tokens
- Hierarchical structure to group related data
- Token counts for cost estimation
- Entity references to avoid repetition
"""

import re
from typing import Dict, List, Any, Tuple
from collections import defaultdict


class TOONProcessor:
    """Convert raw text to TOON format and manage token counting"""
    
    # Token estimate: ~4 characters per token for English
    CHARS_PER_TOKEN = 4
    
    # Abbreviations to reduce token count
    ABBREVIATIONS = {
        'Context': 'ctx',
        'Confidence': 'conf',
        'Tokens': 'toks',
        'Entities': 'ents',
        'Structure': 'struct',
        'Classification': 'clf',
        'Document Type': 'dtype',
        'Quality Score': 'q_score',
        'Extracted Data': 'data',
        'Validation': 'val',
        'Compliant': 'compl',
        'Issues': 'iss',
        'Recommendation': 'rec',
        'Confidence Score': 'c_score',
    }
    
    def __init__(self, raw_text: str):
        self.raw_text = raw_text
        self.entities = {}
        self.tokens_list = []
        self.structure = {}
    
    def process(self) -> Dict[str, Any]:
        """Convert raw text to TOON format"""
        self._extract_entities()
        self._tokenize_and_compress()
        self._build_structure()
        
        return {
            'meta': {
                'fmt': 'TOON',
                'v': '1.0',
                'toks': self.count_tokens(),
            },
            'ents': self.entities,
            'toks': self.tokens_list,
            'struct': self.structure,
        }
    
    def _extract_entities(self) -> None:
        """Extract named entities and store references instead of full text"""
        # Email extraction
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', self.raw_text)
        if emails:
            self.entities['emails'] = list(set(emails))
        
        # Phone number extraction
        phones = re.findall(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', self.raw_text)
        if phones:
            self.entities['phones'] = list(set(phones))
        
        # Date extraction (MM/DD/YYYY, DD-MM-YYYY, etc.)
        dates = re.findall(r'\b\d{1,4}[-/]\d{1,2}[-/]\d{1,4}\b', self.raw_text)
        if dates:
            self.entities['dates'] = list(set(dates))
        
        # Amount extraction (currency)
        amounts = re.findall(r'\$[\d,]+\.?\d{0,2}|\b\d+(?:,\d{3})*(?:\.\d{2})?\b', self.raw_text)
        if amounts:
            self.entities['amounts'] = list(set(amounts))[:10]  # Limit to top 10
        
        # Names/Proper nouns (capitalized sequences)
        proper_nouns = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', self.raw_text)
        if proper_nouns:
            self.entities['names'] = list(set(proper_nouns))[:20]  # Limit to top 20
    
    def _tokenize_and_compress(self) -> None:
        """Break text into semantic tokens and compress"""
        # Split by sentences
        sentences = re.split(r'[.!?]+', self.raw_text)
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Extract key phrases (words of 4+ characters)
            words = sentence.split()
            key_words = [w for w in words if len(w) >= 4]
            
            if key_words:
                # Create token with context
                token = {
                    'txt': sentence[:100],  # First 100 chars of sentence
                    'kw': key_words[:5],     # Top 5 key words
                    'len': len(sentence),
                }
                self.tokens_list.append(token)
    
    def _build_structure(self) -> None:
        """Identify document structure"""
        lines = self.raw_text.split('\n')
        
        sections = defaultdict(list)
        current_section = 'general'
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect section headers (all caps, short lines)
            if len(line) < 50 and line.isupper() and len(line.split()) <= 4:
                current_section = line.lower()
            else:
                sections[current_section].append(line[:80])  # Store first 80 chars
        
        # Compress structure
        self.structure = {
            sec: len(lines) for sec, lines in sections.items()
        }
    
    def count_tokens(self) -> int:
        """Estimate token count for TOON data"""
        # Approximate: 1 token per 4 characters
        text_length = len(self.raw_text)
        return max(10, text_length // self.CHARS_PER_TOKEN)
    
    def get_toon_size(self, toon_data: Dict) -> int:
        """Calculate TOON data size in characters"""
        import json
        return len(json.dumps(toon_data))
    
    def estimate_cost(self, tokens: int, cost_per_1k=0.0005) -> float:
        """Estimate LLM cost based on tokens
        
        Default: GPT-3.5 input cost ~$0.0005 per 1K tokens
        """
        return (tokens / 1000) * cost_per_1k


class TOONTokenizer:
    """Specialized tokenizer for TOON format"""
    
    @staticmethod
    def compress_repeated_terms(toon_data: Dict[str, Any]) -> Dict[str, Any]:
        """Identify and compress repeated terms to save tokens"""
        if 'toks' not in toon_data:
            return toon_data
        
        # Count word frequencies
        word_freq = defaultdict(int)
        for token in toon_data['toks']:
            if 'txt' in token:
                words = token['txt'].lower().split()
                for word in words:
                    if len(word) > 5:  # Only count significant words
                        word_freq[word] += 1
        
        # Create substitution map for frequent terms
        substitutions = {}
        for word, freq in word_freq.items():
            if freq >= 3:  # Word appears 3+ times
                substitutions[word] = f"$#{len(substitutions)}"
        
        # Apply substitutions if beneficial
        if len(substitutions) > 2:  # Only use if 3+ substitutions
            toon_data['subs'] = substitutions
        
        return toon_data
    
    @staticmethod
    def merge_similar_tokens(toon_data: Dict[str, Any], similarity_threshold=0.7) -> Dict[str, Any]:
        """Merge similar consecutive tokens to reduce redundancy"""
        if 'toks' not in toon_data or len(toon_data['toks']) < 2:
            return toon_data
        
        merged = []
        i = 0
        
        while i < len(toon_data['toks']):
            current = toon_data['toks'][i]
            
            # Check if next token has similar keywords
            if i + 1 < len(toon_data['toks']):
                next_token = toon_data['toks'][i + 1]
                
                current_kw = set(current.get('kw', []))
                next_kw = set(next_token.get('kw', []))
                
                if current_kw and next_kw:
                    similarity = len(current_kw & next_kw) / len(current_kw | next_kw)
                    
                    if similarity >= similarity_threshold:
                        # Merge tokens
                        merged_token = {
                            'txt': f"{current['txt']} {next_token['txt']}"[:150],
                            'kw': list(current_kw | next_kw)[:8],
                            'merged': True,
                        }
                        merged.append(merged_token)
                        i += 2
                        continue
            
            merged.append(current)
            i += 1
        
        toon_data['toks'] = merged
        return toon_data


class TOONValidator:
    """Validate TOON format data"""
    
    @staticmethod
    def is_valid_toon(data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate TOON format structure"""
        errors = []
        
        if not isinstance(data, dict):
            errors.append("TOON data must be a dictionary")
            return False, errors
        
        if 'meta' not in data:
            errors.append("Missing 'meta' section")
        elif not isinstance(data['meta'], dict):
            errors.append("'meta' must be a dictionary")
        
        if 'ents' not in data:
            errors.append("Missing 'ents' (entities) section")
        elif not isinstance(data['ents'], dict):
            errors.append("'ents' must be a dictionary")
        
        if 'toks' not in data:
            errors.append("Missing 'toks' (tokens) section")
        elif not isinstance(data['toks'], list):
            errors.append("'toks' must be a list")
        
        return len(errors) == 0, errors
    
    @staticmethod
    def calculate_compression_ratio(raw_text: str, toon_json: str) -> float:
        """Calculate how much the TOON format reduces data size"""
        raw_size = len(raw_text)
        toon_size = len(toon_json)
        
        if raw_size == 0:
            return 0.0
        
        return (1 - toon_size / raw_size) * 100
