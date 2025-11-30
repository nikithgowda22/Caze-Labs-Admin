"""
ChromaDB Vector Store for Website Chatbot
Advanced vector database with built-in similarity search and metadata filtering.
"""

import json
import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple, Union
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime
import uuid

# ChromaDB
try:
    import chromadb
    from chromadb.config import Settings
    from chromadb.utils import embedding_functions
except ImportError:
    raise ImportError("ChromaDB not installed. Run: pip install chromadb")

from azure_embedder import EmbeddedChunk, EmbeddingResult

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ChromaSearchResult:
    """Result from ChromaDB search."""
    chunk: EmbeddedChunk
    similarity_score: float
    rank: int
    metadata: Dict[str, Any]

class ChromaVectorStore:
    """
    ChromaDB-based vector store for website content.
    Provides advanced similarity search, metadata filtering, and persistence.
    """
    
    def __init__(self, 
                 collection_name: str = "website_chunks",
                 persist_directory: str = "./chroma_db",
                 embedding_function: Optional[Any] = None):
        """
        Initialize ChromaDB vector store.
        
        Args:
            collection_name: Name of the ChromaDB collection
            persist_directory: Directory to persist the database
            embedding_function: Custom embedding function (optional)
        """
        self.collection_name = collection_name
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        
        # Initialize ChromaDB client with persistence
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Use custom embedding function or default
        if embedding_function is None:
            # Use a dummy embedding function since we'll provide embeddings directly
            self.embedding_function = embedding_functions.DefaultEmbeddingFunction()
        else:
            self.embedding_function = embedding_function
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(
                name=collection_name,
                embedding_function=self.embedding_function
            )
            logger.info(f"Loaded existing ChromaDB collection: {collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": "Website content chunks for RAG chatbot"}
            )
            logger.info(f"Created new ChromaDB collection: {collection_name}")
    
    def add_chunks(self, chunks: List[EmbeddedChunk]) -> bool:
        """
        Add chunks to ChromaDB collection.
        
        Args:
            chunks: List of embedded chunks to add
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Prepare data for ChromaDB
            ids = []
            embeddings = []
            documents = []
            metadatas = []
            
            for chunk in chunks:
                # Use chunk_id as unique identifier
                ids.append(chunk.chunk_id)
                
                # Add embedding
                embeddings.append(chunk.embedding)
                
                # Add document content (for full-text search)
                documents.append(chunk.content)
                
                # Prepare metadata
                metadata = {
                    "title": chunk.title,
                    "url": chunk.url,
                    "chunk_type": chunk.chunk_type,
                    "created_at": chunk.created_at,
                    "content_length": len(chunk.content),
                    "word_count": len(chunk.content.split()),
                }
                
                # Add original metadata if available
                if chunk.metadata:
                    for key, value in chunk.metadata.items():
                        # ChromaDB metadata values must be strings, numbers, or booleans
                        if isinstance(value, (str, int, float, bool)):
                            metadata[f"meta_{key}"] = value
                        else:
                            metadata[f"meta_{key}"] = str(value)
                
                # Add TF-IDF info if available
                if hasattr(chunk, 'tfidf_features') and chunk.tfidf_features:
                    metadata["has_tfidf"] = True
                    metadata["tfidf_feature_count"] = len(chunk.tfidf_features)
                else:
                    metadata["has_tfidf"] = False
                
                metadatas.append(metadata)
            
            # Add to collection
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            logger.info(f"Added {len(chunks)} chunks to ChromaDB collection")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add chunks to ChromaDB: {e}")
            return False
    
    def search(self, 
               query_embedding: Optional[List[float]] = None,
               query_text: Optional[str] = None,
               top_k: int = 5,
               where_filter: Optional[Dict[str, Any]] = None,
               where_document_filter: Optional[Dict[str, Any]] = None) -> List[ChromaSearchResult]:
        """
        Search for similar chunks in ChromaDB.
        
        Args:
            query_embedding: Vector embedding for similarity search
            query_text: Text query for full-text search
            top_k: Number of results to return
            where_filter: Metadata filter conditions
            where_document_filter: Document content filter conditions
            
        Returns:
            List of search results
        """
        try:
            # Perform search
            if query_embedding is not None:
                # Vector similarity search
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    where=where_filter,
                    where_document=where_document_filter,
                    include=["documents", "metadatas", "distances"]
                )
            elif query_text is not None:
                # Text-based search (uses ChromaDB's default embedding)
                results = self.collection.query(
                    query_texts=[query_text],
                    n_results=top_k,
                    where=where_filter,
                    where_document=where_document_filter,
                    include=["documents", "metadatas", "distances"]
                )
            else:
                raise ValueError("Either query_embedding or query_text must be provided")
            
            # Convert results to ChromaSearchResult objects
            search_results = []
            
            if results['ids'] and len(results['ids'][0]) > 0:
                for i in range(len(results['ids'][0])):
                    chunk_id = results['ids'][0][i]
                    document = results['documents'][0][i]
                    metadata = results['metadatas'][0][i]
                    distance = results['distances'][0][i]
                    
                    # Convert distance to similarity score (1 - distance for cosine)
                    similarity_score = 1.0 - distance
                    
                    # Reconstruct chunk object
                    chunk = EmbeddedChunk(
                        chunk_id=chunk_id,
                        content=document,
                        title=metadata.get("title", ""),
                        url=metadata.get("url", ""),
                        chunk_type=metadata.get("chunk_type", ""),
                        embedding=[],  # Not returned in search
                        metadata={k.replace("meta_", ""): v for k, v in metadata.items() if k.startswith("meta_")},
                        created_at=metadata.get("created_at", "")
                    )
                    
                    search_result = ChromaSearchResult(
                        chunk=chunk,
                        similarity_score=similarity_score,
                        rank=i + 1,
                        metadata=metadata
                    )
                    
                    search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    def get_chunk_by_id(self, chunk_id: str) -> Optional[EmbeddedChunk]:
        """Get a specific chunk by ID."""
        try:
            results = self.collection.get(
                ids=[chunk_id],
                include=["documents", "metadatas", "embeddings"]
            )
            
            if not results['ids'] or len(results['ids']) == 0:
                return None
            
            # Reconstruct chunk
            document = results['documents'][0]
            metadata = results['metadatas'][0]
            embedding = results['embeddings'][0] if results['embeddings'] else []
            
            chunk = EmbeddedChunk(
                chunk_id=chunk_id,
                content=document,
                title=metadata.get("title", ""),
                url=metadata.get("url", ""),
                chunk_type=metadata.get("chunk_type", ""),
                embedding=embedding,
                metadata={k.replace("meta_", ""): v for k, v in metadata.items() if k.startswith("meta_")},
                created_at=metadata.get("created_at", "")
            )
            
            return chunk
            
        except Exception as e:
            logger.error(f"Failed to get chunk {chunk_id}: {e}")
            return None
    
    def delete_chunk(self, chunk_id: str) -> bool:
        """Delete a chunk by ID."""
        try:
            self.collection.delete(ids=[chunk_id])
            return True
        except Exception as e:
            logger.error(f"Failed to delete chunk {chunk_id}: {e}")
            return False
    
    def update_chunk(self, chunk: EmbeddedChunk) -> bool:
        """Update an existing chunk."""
        try:
            # Delete old version
            self.delete_chunk(chunk.chunk_id)
            
            # Add new version
            return self.add_chunks([chunk])
            
        except Exception as e:
            logger.error(f"Failed to update chunk {chunk.chunk_id}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the ChromaDB collection."""
        try:
            # Get collection info
            collection_count = self.collection.count()
            
            # Get sample of metadata to analyze
            sample_results = self.collection.get(
                limit=min(100, collection_count),
                include=["metadatas"]
            )
            
            # Analyze chunk types
            chunk_types = {}
            urls = {}
            
            if sample_results['metadatas']:
                for metadata in sample_results['metadatas']:
                    chunk_type = metadata.get('chunk_type', 'unknown')
                    chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
                    
                    url = metadata.get('url', 'unknown')
                    urls[url] = urls.get(url, 0) + 1
            
            # Get database size
            db_size = sum(f.stat().st_size for f in self.persist_directory.rglob('*') if f.is_file())
            
            return {
                'total_chunks': collection_count,
                'collection_name': self.collection_name,
                'chunks_by_type': chunk_types,
                'top_urls': dict(sorted(urls.items(), key=lambda x: x[1], reverse=True)[:10]),
                'database_size_mb': db_size / (1024 * 1024),
                'persist_directory': str(self.persist_directory),
                'embedding_dimension': self._get_embedding_dimension()
            }
            
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {'error': str(e)}
    
    def _get_embedding_dimension(self) -> int:
        """Get the embedding dimension from a sample chunk."""
        try:
            sample = self.collection.get(limit=1, include=["embeddings"])
            if sample['embeddings'] and len(sample['embeddings']) > 0:
                return len(sample['embeddings'][0])
            return 0
        except:
            return 0
    
    def search_by_metadata(self, 
                          metadata_filter: Dict[str, Any], 
                          top_k: int = 10) -> List[ChromaSearchResult]:
        """
        Search chunks by metadata only.
        
        Args:
            metadata_filter: Filter conditions for metadata
            top_k: Maximum number of results
            
        Returns:
            List of matching chunks
        """
        try:
            results = self.collection.get(
                where=metadata_filter,
                limit=top_k,
                include=["documents", "metadatas"]
            )
            
            search_results = []
            
            if results['ids']:
                for i, chunk_id in enumerate(results['ids']):
                    document = results['documents'][i]
                    metadata = results['metadatas'][i]
                    
                    chunk = EmbeddedChunk(
                        chunk_id=chunk_id,
                        content=document,
                        title=metadata.get("title", ""),
                        url=metadata.get("url", ""),
                        chunk_type=metadata.get("chunk_type", ""),
                        embedding=[],
                        metadata={k.replace("meta_", ""): v for k, v in metadata.items() if k.startswith("meta_")},
                        created_at=metadata.get("created_at", "")
                    )
                    
                    search_result = ChromaSearchResult(
                        chunk=chunk,
                        similarity_score=1.0,  # Perfect match for metadata search
                        rank=i + 1,
                        metadata=metadata
                    )
                    
                    search_results.append(search_result)
            
            return search_results
            
        except Exception as e:
            logger.error(f"Metadata search failed: {e}")
            return []
    
    def export_collection(self, output_path: str) -> bool:
        """Export entire collection to JSON."""
        try:
            # Get all data
            all_data = self.collection.get(
                include=["documents", "metadatas", "embeddings"]
            )
            
            # Prepare export data
            export_data = {
                'collection_name': self.collection_name,
                'export_timestamp': datetime.now().isoformat(),
                'total_chunks': len(all_data['ids']),
                'chunks': []
            }
            
            for i, chunk_id in enumerate(all_data['ids']):
                chunk_data = {
                    'chunk_id': chunk_id,
                    'content': all_data['documents'][i],
                    'metadata': all_data['metadatas'][i],
                    'embedding_dimension': len(all_data['embeddings'][i]) if all_data['embeddings'] and len(all_data['embeddings']) > i and all_data['embeddings'][i] is not None else 0
                }
                export_data['chunks'].append(chunk_data)
            
            # Save to file
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Exported {len(all_data['ids'])} chunks to {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Export failed: {e}")
            return False
    
    def reset_collection(self) -> bool:
        """Reset (clear) the entire collection."""
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                embedding_function=self.embedding_function,
                metadata={"description": "Website content chunks for RAG chatbot"}
            )
            logger.info(f"Reset collection: {self.collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to reset collection: {e}")
            return False

class ChromaVectorStoreManager:
    """
    Manager class for ChromaDB vector store operations.
    Provides high-level interface for embedding and retrieval.
    """
    
    def __init__(self, 
                 chroma_store: ChromaVectorStore, 
                 embedder=None):
        """
        Initialize the ChromaDB vector store manager.
        
        Args:
            chroma_store: ChromaVectorStore instance
            embedder: Optional embedder for query processing
        """
        self.store = chroma_store
        self.embedder = embedder
        logger.info("ChromaVectorStoreManager initialized")
    
    def add_embedding_result(self, result: EmbeddingResult) -> bool:
        """Add an entire embedding result to the store."""
        return self.store.add_chunks(result.embedded_chunks)
    
    def semantic_search(self, 
                       query: str, 
                       top_k: int = 5,
                       chunk_type_filter: Optional[str] = None,
                       url_filter: Optional[str] = None) -> List[ChromaSearchResult]:
        """
        Perform semantic search with natural language query.
        
        Args:
            query: Natural language query
            top_k: Number of results to return
            chunk_type_filter: Filter by chunk type
            url_filter: Filter by URL pattern
            
        Returns:
            List of search results
        """
        if not self.embedder:
            raise ValueError("Embedder required for semantic search")
        
        # Get query embedding
        query_embedding = self.embedder._get_dense_embedding(query)
        
        # Build metadata filter
        where_filter = {}
        if chunk_type_filter:
            where_filter["chunk_type"] = chunk_type_filter
        
        # Perform search
        return self.store.search(
            query_embedding=query_embedding, 
            top_k=top_k,
            where_filter=where_filter if where_filter else None
        )
    
    def search_products(self, query: str, top_k: int = 5) -> List[ChromaSearchResult]:
        """Search specifically for product information."""
        return self.semantic_search(
            query, 
            top_k=top_k, 
            chunk_type_filter="product"
        )
    
    def search_company_info(self, query: str, top_k: int = 5) -> List[ChromaSearchResult]:
        """Search specifically for company information."""
        return self.semantic_search(
            query, 
            top_k=top_k, 
            chunk_type_filter="company"
        )
    
    def get_all_products(self) -> List[ChromaSearchResult]:
        """Get all product-related chunks."""
        return self.store.search_by_metadata(
            metadata_filter={"chunk_type": "product"},
            top_k=50
        )


def main():
    """Example usage of ChromaDB Vector Store."""
    print("🗄️  ChromaDB Vector Store - Advanced Website Content Storage\n")
    
    try:
        # Initialize ChromaDB vector store
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory="C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        )
        
        # Load existing embeddings if available
        from azure_embedder import AzureEmbedder
        from pathlib import Path
        
        # Use absolute path to embeddings in root directory
        embeddings_path = Path(__file__).parent.parent.parent / "website_embeddings" / "embeddings.pkl"
        
        if embeddings_path.exists():
            print("📂 Loading existing embeddings...")
            
            # Initialize embedder for search
            import sys
            import os
            sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents'))
            from config import AzureOpenAIConfig
            
            embedder = AzureEmbedder(
                api_key=AzureOpenAIConfig.get_api_key(),
                api_base=AzureOpenAIConfig.get_base_url(),
                embedding_model=AzureOpenAIConfig.get_embedding_deployment()
            )
            
            # Load embeddings
            embeddings_dir = str(embeddings_path.parent)
            result = embedder.load_embeddings(embeddings_dir)
            
            # Add to ChromaDB
            print("💾 Adding embeddings to ChromaDB...")
            chroma_store.add_chunks(result.embedded_chunks)
            
            # Initialize manager
            manager = ChromaVectorStoreManager(chroma_store, embedder)
            
            # Show statistics
            stats = chroma_store.get_stats()
            print(f"📊 ChromaDB Stats:")
            print(f"   Total chunks: {stats['total_chunks']}")
            print(f"   Database size: {stats['database_size_mb']:.2f} MB")
            print(f"   Embedding dimension: {stats['embedding_dimension']}")
            print(f"   Chunks by type: {stats['chunks_by_type']}")
            
            # Test semantic search
            print("\n🔍 Testing ChromaDB semantic search...")
            test_queries = [
                "What is RedTeamAI?",
                "Cost optimization features",
                "Caze Labs team members",
                "AI security solutions"
            ]
            
            for query in test_queries:
                print(f"\n❓ Query: {query}")
                results = manager.semantic_search(query, top_k=3)
                
                for result in results:
                    print(f"  [{result.similarity_score:.3f}] {result.chunk.title}")
                    print(f"    Type: {result.chunk.chunk_type} | URL: {result.chunk.url}")
                    print(f"    Preview: {result.chunk.content[:100]}...")
            
            # Test metadata filtering
            print("\n🏷️  Testing metadata filtering...")
            product_chunks = manager.get_all_products()
            print(f"Found {len(product_chunks)} product-related chunks")
            
            # Export collection
            print("\n📤 Exporting ChromaDB collection...")
            chroma_store.export_collection("chroma_export.json")
            
        else:
            print("❌ No embeddings found. Run azure_embedder.py first.")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

