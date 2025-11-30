#!/usr/bin/env python3
"""
Script to properly populate ChromaDB with embeddings for the agents system
"""

import sys
import os
from pathlib import Path

# Add embedding directory to path (absolute path)
embedding_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'embedding'))
sys.path.append(embedding_dir)

# Add agents directory to path for config (absolute path)
agents_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.append(agents_dir)

print(f"Added to path: {embedding_dir}")
print(f"Added to path: {agents_dir}")

from chroma_vector_store import ChromaVectorStore, ChromaVectorStoreManager
from azure_embedder import AzureEmbedder, EmbeddingResult, EmbeddedChunk
from config import AzureOpenAIConfig

def main():
    print("🔄 Populating ChromaDB for Agents System\n")
    
    try:
        # Use absolute paths
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        embeddings_path = Path(__file__).parent.parent.parent / "website_embeddings"
        
        print(f"📁 ChromaDB path: {chroma_db_path}")
        print(f"📁 Embeddings path: {embeddings_path}")
        
        # Check if embeddings exist
        if not (embeddings_path / "embeddings.pkl").exists():
            print("❌ No embeddings found. Please run azure_embedder.py first.")
            return
        
        # Initialize ChromaDB (reset if needed)
        print("🗄️  Initializing ChromaDB...")
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        # Reset collection to ensure clean state
        print("🔄 Resetting ChromaDB collection...")
        chroma_store.reset_collection()
        
        # Initialize embedder
        print("🤖 Initializing Azure embedder...")
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        # Load embeddings
        print("📂 Loading embeddings...")
        result = embedder.load_embeddings(str(embeddings_path))
        print(f"✅ Loaded {len(result.embedded_chunks)} chunks")
        
        # Add to ChromaDB
        print("💾 Adding chunks to ChromaDB...")
        success = chroma_store.add_chunks(result.embedded_chunks)
        
        if success:
            # Verify the data
            stats = chroma_store.get_stats()
            print(f"\n📊 ChromaDB Population Complete!")
            print(f"   Total chunks: {stats.get('total_chunks', 0)}")
            print(f"   Database size: {stats.get('database_size_mb', 0):.2f} MB")
            print(f"   Chunk types: {stats.get('chunks_by_type', {})}")
            
            # Test a quick search
            print(f"\n🔍 Testing search...")
            manager = ChromaVectorStoreManager(chroma_store, embedder)
            results = manager.semantic_search("What is RedTeamAI?", top_k=1)
            
            if results:
                result = results[0]
                print(f"✅ Search working! Found: {result.chunk.title}")
                print(f"   Similarity: {result.similarity_score:.3f}")
                print(f"   Preview: {result.chunk.content[:100]}...")
            else:
                print("⚠️  Search returned no results")
                
        else:
            print("❌ Failed to add chunks to ChromaDB")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

