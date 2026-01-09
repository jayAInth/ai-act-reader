
import sys
import os
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from rag_pipeline import RAGPipeline

def test_bilingual():
    print("initializing pipeline...")
    pipeline = RAGPipeline()
    
    print("\n-------------------------------------------")
    print("TEST GERMAN (DEFAULT)")
    print("-------------------------------------------")
    query_de = "Was sind verbotene KI-Praktiken?"
    result_de = pipeline.query(query_de, top_k=5, language='de')
    print(f"Query: {result_de['query']}")
    print(f"Answer: {result_de['steps']['generation']['answer'][:100]}...")
    
    print("\n-------------------------------------------")
    print("TEST ENGLISH")
    print("-------------------------------------------")
    query_en = "What are prohibited AI practices?"
    result_en = pipeline.query(query_en, top_k=5, language='en')
    print(f"Query: {result_en['query']}")
    print(f"Answer: {result_en['steps']['generation']['answer'][:100]}...")
    
    # Simple assertions
    assert result_de['steps']['generation']['answer'], "German answer should not be empty"
    assert result_en['steps']['generation']['answer'], "English answer should not be empty"
    
    print("\n✅ Verification Successful!")

if __name__ == "__main__":
    test_bilingual()
