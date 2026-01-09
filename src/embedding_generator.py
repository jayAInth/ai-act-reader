from langchain_huggingface import HuggingFaceEmbeddings
from typing import List

class EmbeddingGenerator:
    """Handles text embedding generation."""
    
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        """Initialize the embedding model."""
        self.model = HuggingFaceEmbeddings(model_name=model_name)
    
    def embed_text(self, text: str, prefix: str = "") -> List[float]:
        """
        Generate embedding for a single text string.
        
        Args:
            text: Text to embed
            prefix: Optional prefix (e.g. "query: " for E5 models)
            
        Returns:
            List of floats representing the vector
        """
        input_text = f"{prefix}{text}" if prefix else text
        return self.model.embed_query(input_text)
