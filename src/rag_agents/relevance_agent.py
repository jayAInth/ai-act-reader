import json
from typing import Dict, List, Any
from .base_agent import BaseAgent
from .prompts import PROMPT_TEMPLATES

class RelevanceAgent(BaseAgent):
    """Agent that filters retrieved chunks for relevance."""
    
    def __init__(self, model: str = "openai/gpt-oss-120b"):
        super().__init__(model=model, temperature=0.1)  # Low temp for consistency
    
    def execute(self, query: str, chunks: List[Dict[str, Any]], language: str = 'de') -> Dict[str, Any]:
        """
        Filter chunks by relevance to query.
        
        Args:
            query: User's question
            chunks: Retrieved chunks from vector DB
            language: Language code ('de' or 'en')
            
        Returns:
            Dict with scored chunks and recommendations
        """
        print(f"\n🎯 Relevance Agent: Scoring {len(chunks)} chunks...")
        
        # Format chunks for prompt
        chunks_formatted = self._format_chunks(chunks)
        
        # Build prompt
        prompt_template = PROMPT_TEMPLATES.get(language, PROMPT_TEMPLATES['de'])['relevance']
        prompt = prompt_template.format(
            query=query,
            chunks_formatted=chunks_formatted
        )
        
        # Get LLM response
        response = self.call_llm(prompt, response_format="json_object")
        
        if not response:
            print("❌ Relevance scoring failed, using top chunks (deduplicated)")
            seen_ids = set()
            fallback_chunks = []
            for chunk in chunks[:10]:  # Check first 10
                chunk_id = chunk.get("chunk_id")
                if chunk_id not in seen_ids:
                    fallback_chunks.append(chunk)
                    seen_ids.add(chunk_id)
                    if len(fallback_chunks) >= 5:
                        break
            return {"recommended_chunks": fallback_chunks}
        
        try:
            result = json.loads(response)
            recommended_ids = result.get("recommended_chunks", [])
            
            # Get full chunk objects for recommended IDs and deduplicate by chunk_id
            seen_ids = set()
            recommended_chunks = []
            for chunk in chunks:
                chunk_id = chunk.get("chunk_id")
                if chunk_id in recommended_ids and chunk_id not in seen_ids:
                    recommended_chunks.append(chunk)
                    seen_ids.add(chunk_id)
            
            print(f"✓ Filtered {len(chunks)} → {len(recommended_chunks)} relevant chunks")
            
            return {
                "recommended_chunks": recommended_chunks,
                "scoring_details": result.get("scored_chunks", []),
                "metadata": {
                    "initial_count": len(chunks),
                    "filtered_count": len(recommended_chunks)
                }
            }
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse relevance scores: {e}")
            # Fallback with deduplication
            seen_ids = set()
            fallback_chunks = []
            for chunk in chunks[:10]:
                chunk_id = chunk.get("chunk_id")
                if chunk_id not in seen_ids:
                    fallback_chunks.append(chunk)
                    seen_ids.add(chunk_id)
                    if len(fallback_chunks) >= 5:
                        break
            return {"recommended_chunks": fallback_chunks}
    
    def _format_chunks(self, chunks: List[Dict[str, Any]]) -> str:
        """Format chunks for prompt."""
        formatted = []
        for i, chunk in enumerate(chunks, 1):
            formatted.append(
                f"Chunk {i} [ID: {chunk.get('chunk_id', 'unknown')}]:\n"
                f"{chunk.get('content', '')[:500]}...\n"
            )
        return "\n".join(formatted)
