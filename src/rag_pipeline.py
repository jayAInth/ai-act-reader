"""
RAG Pipeline Orchestrator
Coordinates all agents: Retrieval → Relevance → Generation → Fact-Checking
"""

from typing import Dict, Any, List
import time
from pathlib import Path

from vector_db import VectorDatabase
from embedding_generator import EmbeddingGenerator
from rag_agents import RelevanceAgent, GeneratorAgent, FactCheckerAgent

class RAGPipeline:
    """Self-correcting RAG pipeline with multi-agent architecture."""
    
    def __init__(self):
        """Initialize all components."""
        print("🔄 Initializing RAG Pipeline...")
        
        # Load vector database
        self.vector_db = VectorDatabase()
        print("  ✓ Vector database connected")
        
        # Load embedding model
        self.embedding_gen = EmbeddingGenerator()
        print("  ✓ Embedding model loaded")
        
        # Initialize agents
        self.relevance_agent = RelevanceAgent()
        print("  ✓ Relevance Agent initialized")
        
        self.generator_agent = GeneratorAgent()
        print("  ✓ Generator Agent initialized")
        
        self.fact_checker_agent = FactCheckerAgent()
        print("  ✓ Fact-Checker Agent initialized")
        
        print("✅ RAG Pipeline ready!\n")
    
    def query(self, user_query: str, top_k: int = 10, enable_fact_checking: bool = True, language: str = 'de') -> Dict[str, Any]:
        """
        Execute full RAG pipeline.
        
        Args:
            user_query: User's question
            top_k: Number of chunks to retrieve initially
            enable_fact_checking: Whether to run fact-checking agent
            language: Language code ('de' or 'en')
            
        Returns:
            Complete pipeline results with all intermediate steps
        """
        results = {
            "query": user_query,
            "timestamp": time.time(),
            "steps": {}
        }
        
        # STEP 1: RETRIEVAL
        print(f"\n{'='*60}")
        print(f"🔍 Processing Query ({language}): {user_query}")
        print(f"{'='*60}")
        
        retrieval_start = time.time()
        # Note: Added empty prefix default, user can adjust if using E5 models later
        query_embedding = self.embedding_gen.embed_text(user_query, prefix="")
        retrieved_results = self.vector_db.search(query_embedding, limit=top_k, language=language)
        
        # Convert results to dict format
        retrieved_chunks = []
        for result in retrieved_results:
            retrieved_chunks.append({
                "chunk_id": result.payload["chunk_id"],
                "chunk_type": result.payload["chunk_type"],
                "content": result.payload["content"],
                "metadata": result.payload["metadata"],
                "similarity_score": result.score
            })
        
        retrieval_time = time.time() - retrieval_start
        
        results["steps"]["retrieval"] = {
            "chunks": retrieved_chunks,
            "count": len(retrieved_chunks),
            "time_seconds": retrieval_time,
            "status": "completed"
        }
        
        print(f"\n📥 RETRIEVAL: Found {len(retrieved_chunks)} candidates ({retrieval_time:.2f}s)")
        
        # STEP 2: RELEVANCE FILTERING
        relevance_start = time.time()
        
        if retrieved_chunks:
            relevance_result = self.relevance_agent.execute(user_query, retrieved_chunks, language=language)
            relevant_chunks = relevance_result.get("recommended_chunks", [])
            # Fallback: if relevance agent filtered everything out, use top retrieved chunks
            if not relevant_chunks and retrieved_chunks:
                print("⚠️  Relevance agent filtered all chunks, falling back to top retrieved")
                seen_ids = set()
                relevant_chunks = []
                for chunk in retrieved_chunks:
                    chunk_id = chunk.get("chunk_id")
                    if chunk_id not in seen_ids:
                        relevant_chunks.append(chunk)
                        seen_ids.add(chunk_id)
                        if len(relevant_chunks) >= 5:
                            break
        else:
            relevance_result = {}
            relevant_chunks = []

        relevance_time = time.time() - relevance_start
        
        results["steps"]["relevance"] = {
            "filtered_chunks": relevant_chunks,
            "count": len(relevant_chunks),
            "scoring_details": relevance_result.get("scoring_details", []),
            "time_seconds": relevance_time,
            "status": "completed"
        }
        
        print(f"🎯 RELEVANCE: Filtered to {len(relevant_chunks)} relevant chunks ({relevance_time:.2f}s)")
        
        # STEP 3: ANSWER GENERATION
        generation_start = time.time()
        
        if relevant_chunks:
            generation_result = self.generator_agent.execute(user_query, relevant_chunks, language=language)
            generated_answer = generation_result.get("answer", "")
        else:
            generation_result = {}
            if language == 'de':
                generated_answer = "Ich konnte keine relevanten Informationen in der EU-KI-Verordnung finden, um Ihre Frage zu beantworten."
            else:
                generated_answer = "I couldn't find any relevant information in the EU AI Act to answer your question."
            
        generation_time = time.time() - generation_start
        
        results["steps"]["generation"] = {
            "answer": generated_answer,
            "citations": generation_result.get("citations", []),
            "source_chunks": relevant_chunks,
            "time_seconds": generation_time,
            "status": "completed"
        }
        
        print(f"✍️  GENERATION: Created answer ({generation_time:.2f}s)")
        
        # STEP 4: FACT-CHECKING (optional)
        final_answer = generated_answer
        confidence = None
        
        if enable_fact_checking and relevant_chunks:
            fact_check_start = time.time()
            fact_check_result = self.fact_checker_agent.execute(
                generated_answer, 
                relevant_chunks,
                user_query,
                language=language
            )
            fact_check_time = time.time() - fact_check_start
            
            results["steps"]["fact_checking"] = {
                "original_answer": generated_answer,
                "verified_answer": fact_check_result.get("verified_answer", generated_answer),
                "confidence_score": fact_check_result.get("confidence_score", 0),
                "claims": fact_check_result.get("claims", []),
                "removed_claims": fact_check_result.get("removed_claims", []),
                "safe_to_present": fact_check_result.get("safe_to_present", False),
                "assessment": fact_check_result.get("assessment", {}),
                "time_seconds": fact_check_time,
                "status": "completed"
            }
            
            final_answer = fact_check_result.get("verified_answer", generated_answer)
            confidence = fact_check_result.get("confidence_score", 0)
            
            print(f"🔍 FACT-CHECK: Verified answer (confidence: {confidence}%, {fact_check_time:.2f}s)")
        else:
            confidence = 0 if relevant_chunks else 0
            results["steps"]["fact_checking"] = {
                "status": "skipped"
            }
        
        # Final results
        total_time = time.time() - retrieval_start
        
        results["final_answer"] = final_answer
        results["confidence_score"] = confidence
        results["total_time_seconds"] = total_time
        results["fact_checking_enabled"] = enable_fact_checking
        
        print(f"\n{'='*60}")
        print(f"✅ Pipeline Complete: {total_time:.2f}s total")
        print(f"{'='*60}\n")
        
        return results
    
    def get_chunk_by_id(self, chunk_id: str) -> Dict[str, Any]:
        """Retrieve a specific chunk by ID (for provenance display)."""
        # Needed for provenance? 
        return None

if __name__ == "__main__":
    pipeline = RAGPipeline()
    pipeline.query("What is the AI Act?")
