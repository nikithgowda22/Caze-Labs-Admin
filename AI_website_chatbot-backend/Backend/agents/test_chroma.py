#!/usr/bin/env python3
"""
Quick test to check ChromaDB contents
"""

import sys
import os

# Add embedding directory to path
embedding_dir = os.path.join(os.path.dirname(__file__), '..', 'embedding')
sys.path.append(embedding_dir)

try:
    import chromadb
    from chroma_vector_store import ChromaVectorStore
    
    print("🔍 Checking ChromaDB contents...")
    
    # Check with direct chromadb client
    chroma_path = os.path.abspath(os.path.join(embedding_dir, "chroma_website_db"))
    print(f"📁 Database path: {chroma_path}")
    
    client = chromadb.PersistentClient(path=chroma_path)
    collections = client.list_collections()
    
    print(f"\n📊 Available collections: {len(collections)}")
    for col in collections:
        print(f"   - {col.name}: {col.count()} items")
        
        # Get a sample
        if col.count() > 0:
            sample = col.get(limit=1, include=["documents", "metadatas"])
            if sample['documents']:
                print(f"     Sample: {sample['documents'][0][:100]}...")
    
    # Test with our wrapper
    print(f"\n🗄️  Testing ChromaVectorStore wrapper...")
    store = ChromaVectorStore(
        collection_name="caze_labs_website",
        persist_directory=chroma_path
    )
    
    stats = store.get_stats()
    print(f"   Wrapper stats: {stats}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
