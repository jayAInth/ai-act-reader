import os
from pathlib import Path
from typing import List, Dict, Any
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

# Configuration
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
VECTORS_DIR = DATA_DIR / "vectors"

class VectorDatabase:
    """Encapsulates interaction with the Vector Database (Chroma)."""

    def __init__(self, embedding_model=None):
        """
        Initialize the Vector Database.
        
        Args:
            embedding_model: Optional pre-initialized embedding model. 
                             If None, it should be passed during search or initialized internally (not optimal for performance if reloading).
                             For this architecture, we assume the pipeline passes it or we initialize a default one if needed, 
                             but the `RAGPipeline` initializes `EmbeddingGenerator`. 
                             However, `Chroma` needs an embedding function function to run `similarity_search_with_score` if we pass text.
                             Alternatively, we can pass embeddings directly.
        """
        # We will reuse the embedding model from the pipeline to avoid loading it twice
        # But for separation of concerns, VectorDatabase should handle its own connection.
        # In the user's snippet, `self.vector_db = VectorDatabase()` is called without args.
        # So we should probably initialize a lightweight connection or lazy load.
        
        # NOTE: Chroma needs the embedding function to embed the query string.
        # If we want `VectorDatabase` to be standalone, it needs access to embeddings.
        # User's `rag_pipeline.py` does: 
        #   query_embedding = self.embedding_gen.embed_text(user_query)
        #   retrieved_results = self.vector_db.search(query_embedding, limit=top_k)
        # This implies `search` takes an EMBEDDING (list of floats), not text.
        
        # So `VectorDatabase` doesn't strictly need the embedding model if we only search by vector.
        # However, to initialize `Chroma` client, we might need to specify the embedding function 
        # if we want to retrieve by text later, but for `search(embedding)` it's fine.
        
        self.vector_stores = {}
        self.collection_names = ["articles_en", "recitals_en", "annexes_en"]
        
        # We need a dummy embedding function or real one to initialize Chroma objects effectively if we want to use them heavily.
        # But if we search by vector, `embedding_function` can be None in some versions, but safer to have it.
        # Let's defer loading until we need it or just load the model. 
        # Actually, in the user's design `EmbeddingGenerator` is separate. 
        # We will initialize Chroma WITHOUT an embedding function if we only search by embeddings, or use a dummy.
        pass

    def _get_store(self, collection_name: str) -> Chroma:
        """Lazy load Chroma collection."""
        if collection_name not in self.vector_stores:
            persist_dir = str(VECTORS_DIR / collection_name)
            if os.path.exists(persist_dir):
                # We initialize without an embedding function because we will search by embedding vectors
                self.vector_stores[collection_name] = Chroma(
                    persist_directory=persist_dir,
                    collection_name=collection_name,
                    embedding_function=None # We will provide embeddings explicitly
                )
            else:
                print(f"Warning: Vector store {collection_name} not found at {persist_dir}")
                return None
        return self.vector_stores.get(collection_name)

    def search(self, query_embedding: List[float], limit: int = 10, language: str = 'de') -> List[Any]:
        """
        Search for similar chunks using a query embedding.
        
        Args:
            query_embedding: The vector representation of the query.
            limit: Maximum number of results to return.
            language: Language code ('de' or 'en') to select collections.
            
        Returns:
            List of result objects (simulating Qdrant-like payload structure as per request).
        """
        all_results = []
        
        # Select collections based on language
        current_collections = [f"articles_{language}", f"recitals_{language}", f"annexes_{language}"]
        
        # We distribute the limit across collections for now, or search all and sort.
        # To match the "Top-K" total behavior, we should probably get K from each and then sort.
        k_per_collection = limit 
        
        for name in current_collections:
            store = self._get_store(name)
            if store:
                try:
                    # Use raw Chroma collection query for direct access to distances and metadata
                    # results is a dict: {'ids': [...], 'distances': [...], 'documents': [...], 'metadatas': [...]}
                    results = store._collection.query(
                        query_embeddings=[query_embedding],
                        n_results=k_per_collection,
                        include=["documents", "metadatas", "distances"]
                    )
                    
                    # Unpack results (lists of lists)
                    ids = results.get('ids', [[]])[0]
                    distances = results.get('distances', [[]])[0]
                    documents = results.get('documents', [[]])[0]
                    metadatas = results.get('metadatas', [[]])[0]
                    
                    for i in range(len(ids)):
                        # Create a Result object compatible with the pipeline
                        class Result:
                            def __init__(self, content, metadata, score):
                                self.payload = {
                                    "chunk_id": metadata.get("chunk_id", "unknown"),
                                    "chunk_type": metadata.get("chunk_type", "unknown"),
                                    "content": content,
                                    "metadata": metadata,
                                }
                                self.score = score
                        
                        # Chroma returns distance (lower = better/closer)
                        # We convert to similarity for the pipeline (higher = better)
                        # Simple inversion: 1 - distance (assuming cosine/l2 normalized to 0-1 range roughly)
                        # Or just pass distance if pipeline handles it, but pipeline expects similarity_score behavior typically
                        # Let's use 1 / (1 + distance) for safety if L2, or 1 - distance if cosine.
                        # Assuming default L2 in Chroma.
                        dist = distances[i]
                        similarity = 1 / (1 + dist) 
                        
                        all_results.append(Result(documents[i], metadatas[i], similarity))
                        
                except Exception as e:
                    print(f"Error searching {name}: {e}")
        
        # Sort by score (descending) and take top K
        all_results.sort(key=lambda x: x.score, reverse=True)
        return all_results[:limit]
