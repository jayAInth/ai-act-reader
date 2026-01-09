import json
from typing import Dict, List, Any
from .base_agent import BaseAgent
from .prompts import PROMPT_TEMPLATES

class FactCheckerAgent(BaseAgent):
    """Agent that verifies generated answers against source documents."""
    
    def __init__(self, model: str = "openai/gpt-oss-120b"):
        super().__init__(model=model, temperature=0.0)  # Zero temp for strict verification
    
    def execute(self, generated_answer: str, source_chunks: List[Dict[str, Any]], 
                query: str = None, language: str = 'de') -> Dict[str, Any]:
        """
        Fact-check generated answer against source chunks.
        
        Args:
            generated_answer: The answer to verify
            source_chunks: Original source documents
            query: Original user query (optional, for context)
            language: Language code ('de' or 'en')
            
        Returns:
            Dict with verification results and corrected answer
        """
        print(f"\n🔍 Fact-Checker Agent: Verifying answer against {len(source_chunks)} sources...")
        
        # Format sources
        chunks_formatted = self._format_chunks(source_chunks)
        
        # Build prompt
        prompt_template = PROMPT_TEMPLATES.get(language, PROMPT_TEMPLATES['de'])['fact_check']
        prompt = prompt_template.format(
            generated_answer=generated_answer,
            chunks_formatted=chunks_formatted
        )
        
        # Get verification
        response = self.call_llm(prompt, response_format="json_object")
        
        if not response:
            print("❌ Fact-checking failed")
            return {
                "verified_answer": generated_answer,
                "confidence": 50,
                "warning": "Fact-checking failed, using original answer"
            }
        
        try:
            result = json.loads(response)
            
            # Handle potential list output (e.g. just a list of claims)
            if isinstance(result, list):
                print("⚠️ Fact check output is a list, assuming it's claims.")
                result = {"claims": result, "overall_assessment": {}}
            
            assessment = result.get("overall_assessment", {})
            
            confidence = assessment.get("overall_confidence", 50)
            verified_claims = result.get("claims", [])
            
            # Helper to safely get counts
            verified_count = len([c for c in verified_claims if c.get("verified", False)])
            total_count = len(verified_claims)
            
            print(f"✓ Verification complete:")
            print(f"  - Claims verified: {verified_count}/{total_count}")
            print(f"  - Overall confidence: {confidence}%")
            
            return {
                "original_answer": generated_answer,
                "verified_answer": result.get("verified_answer", generated_answer),
                "confidence_score": confidence,
                "claims": verified_claims,
                "assessment": assessment,
                "removed_claims": result.get("removed_claims", []),
                "safe_to_present": confidence >= 70,
                "metadata": {
                    "verification_model": self.model,
                    "total_claims": total_count,
                    "verified_claims": verified_count,
                }
            }
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse verification: {e}")
            return {
                "verified_answer": generated_answer,
                "confidence_score": 50,
                "warning": "Verification parsing failed"
            }
    
    def _format_chunks(self, chunks: List[Dict[str, Any]]) -> str:
        """Format chunks as source documents."""
        formatted = []
        for chunk in chunks:
            chunk_id = chunk.get('chunk_id', 'unknown')
            content = chunk.get('content', '')
            formatted.append(f"[{chunk_id}]\n{content}\n")
        return "\n---\n".join(formatted)
