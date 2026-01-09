import os
import json
from pathlib import Path
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
import chromadb

# Configuration
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
CHUNKS_DIR = DATA_DIR / "chunks"
VECTORS_DIR = DATA_DIR / "vectors"

# Ensure vectors directory exists
VECTORS_DIR.mkdir(exist_ok=True)

def load_chunks_from_file(file_path):
    """Load chunks from a JSON file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_documents_from_chunks(chunks, collection_name):
    """Convert chunks to LangChain Documents."""
    documents = []
    for chunk in chunks:
        # Create metadata dict
        metadata = chunk.get('metadata', {}).copy()
        metadata['chunk_id'] = chunk['chunk_id']
        metadata['chunk_type'] = chunk['chunk_type']
        metadata['collection'] = collection_name

        # Create document
        doc = Document(
            page_content=chunk['content'],
            metadata=metadata
        )
        documents.append(doc)

    return documents

def filter_metadata_for_chroma(metadata_dict):
    """Filter metadata to only include Chroma-compatible types."""
    filtered = {}
    for key, value in metadata_dict.items():
        if isinstance(value, (str, int, float, bool)) or value is None:
            filtered[key] = value
        elif isinstance(value, list):
            # Convert lists to comma-separated strings
            filtered[key] = ", ".join(str(item) for item in value)
        else:
            # Skip other complex types
            continue
    return filtered

def create_embeddings_and_store(collection_name, documents, model_name="sentence-transformers/all-MiniLM-L6-v2"):
    """Create embeddings and store in Chroma vector database."""
    print(f"Processing {len(documents)} documents for {collection_name}...")

    # Filter complex metadata to avoid Chroma compatibility issues
    filtered_documents = []
    for doc in documents:
        filtered_metadata = filter_metadata_for_chroma(doc.metadata)
        filtered_doc = Document(
            page_content=doc.page_content,
            metadata=filtered_metadata
        )
        filtered_documents.append(filtered_doc)

    # Initialize embeddings
    embeddings = HuggingFaceEmbeddings(model_name=model_name)

    # Create Chroma vector store
    persist_directory = str(VECTORS_DIR / collection_name)
    vectorstore = Chroma.from_documents(
        documents=filtered_documents,
        embedding=embeddings,
        persist_directory=persist_directory,
        collection_name=collection_name
    )

    print(f"Stored {len(filtered_documents)} embeddings in {collection_name}")
    return vectorstore

def process_language_files(language_suffix):
    """Process all chunk files for a given language."""
    print(f"\nProcessing {language_suffix.upper()} files...")

    # Define file mappings
    file_mappings = {
        'articles': f'articles_{language_suffix}.json',
        'recitals': f'recitals_{language_suffix}.json',
        'annexes': f'annexes_{language_suffix}.json'
    }

    for collection_name, filename in file_mappings.items():
        file_path = CHUNKS_DIR / filename
        if not file_path.exists():
            print(f"Warning: {filename} not found, skipping...")
            continue

        # Load chunks
        chunks = load_chunks_from_file(file_path)

        # Create documents
        full_collection_name = f"{collection_name}_{language_suffix}"
        documents = create_documents_from_chunks(chunks, full_collection_name)

        # Create embeddings and store
        vectorstore = create_embeddings_and_store(full_collection_name, documents)

        # Print some stats
        print(f"  Collection: {full_collection_name}")
        print(f"  Documents: {len(documents)}")
        print(f"  Vector store location: {VECTORS_DIR / full_collection_name}")

def main():
    """Main processing function."""
    print("Starting EU AI Act embeddings creation process...")

    # Check if chunks directory exists
    if not CHUNKS_DIR.exists():
        print(f"Error: Chunks directory not found at {CHUNKS_DIR}")
        return

    # Process both languages
    languages = ['en', 'de']
    for lang in languages:
        process_language_files(lang)

    print("\nEmbeddings creation completed!")
    print(f"Vector stores saved in: {VECTORS_DIR}")

    # Print summary
    print("\nSummary:")
    print("- English collections: articles_en, recitals_en, annexes_en")
    print("- German collections: articles_de, recitals_de, annexes_de")
    print("- Each collection contains embedded chunks with metadata")
    print("- Ready for RAG applications")

if __name__ == "__main__":
    main()
