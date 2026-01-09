import json
from typing import Dict, List, Any
from .base_agent import BaseAgent
from .prompts import PROMPT_TEMPLATES

class GeneratorAgent(BaseAgent):
    """Agent that generates answers from relevant chunks."""
    
    def __init__(self, model: str = "openai/gpt-oss-120b"):
        super().__init__(model=model, temperature=0.3)  # Slightly higher for natural language
    
    def execute(self, query: str, chunks: List[Dict[str, Any]], language: str = 'de') -> Dict[str, Any]:
        """
        Generate answer from relevant chunks.
        
        Args:
            query: User's question
            chunks: Filtered relevant chunks
            language: Language code ('de' or 'en')
            
        Returns:
            Dict with generated answer and metadata
        """
        print(f"\n✍️  Generator Agent: Creating answer from {len(chunks)} chunks...")
        
        if not chunks:
            return {
                "answer": "I don't have enough information to answer this question based on the EU AI Act documents." if language == 'en' else "Ich habe nicht genügend Informationen, um diese Frage auf der Grundlage der Dokumente zum EU-AI-Act zu beantworten.",
                "citations": [],
                "confidence": "none"
            }
        
        # Format chunks
        chunks_formatted = self._format_chunks_with_ids(chunks)
        
        # Build prompt
        prompt_template = PROMPT_TEMPLATES.get(language, PROMPT_TEMPLATES['de'])['generator']
        prompt = prompt_template.format(
            query=query,
            chunks_formatted=chunks_formatted
        )
        
        # Generate answer
        answer = self.call_llm(prompt, response_format="text")
        
        if not answer:
            return {
                "answer": "Error generating answer.",
                "citations": [],
                "confidence": "error"
            }
        
        # Extract citations from answer
        citations = self._extract_citations(answer, chunks)
        
        print(f"✓ Generated answer with {len(citations)} citations")
        
        return {
            "answer": answer,
            "citations": citations,
            "source_chunks": chunks,
            "metadata": {
                "chunks_used": len(chunks),
                "generation_model": self.model
            }
        }
    
    def _format_chunks_with_ids(self, chunks: List[Dict[str, Any]]) -> str:
        """Format chunks with IDs for reference."""
        formatted = []
        for chunk in chunks:
            chunk_id = chunk.get('chunk_id', 'unknown')
            content = chunk.get('content', '')
            formatted.append(f"[Source: {chunk_id}]\n{content}\n")
        return "\n---\n".join(formatted)
    
    def _extract_citations(self, answer: str, chunks: List[Dict[str, Any]]) -> List[str]:
        """Extract citation references from answer."""
        import re
        # Find patterns like [Article 16], [Annex III], [Recital 32]
        citation_pattern = r'\[(Article|Annex|Recital)\s+[IVX\d]+[a-z]*\]'
        citations = re.findall(citation_pattern, answer)
        return list(set(citations))  # Unique citations
