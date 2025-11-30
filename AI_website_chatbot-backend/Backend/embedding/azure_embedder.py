"""
Azure OpenAI Embedding System for Website Chatbot
Optimized for Caze Labs website content with hybrid embedding strategy.
"""

import os
import json
import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import hashlib
import pickle
from datetime import datetime

# Azure OpenAI
from openai import AzureOpenAI

# Vector similarity
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class EmbeddedChunk:
    """Represents a chunk with its embeddings and metadata."""
    chunk_id: str
    content: str
    title: str
    url: str
    chunk_type: str
    embedding: List[float]
    tfidf_features: Optional[List[float]] = None
    metadata: Dict[str, Any] = None
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

@dataclass
class EmbeddingResult:
    """Result of the embedding process."""
    embedded_chunks: List[EmbeddedChunk]
    total_chunks: int
    embedding_model: str
    vector_dimension: int
    processing_time: float
    metadata: Dict[str, Any]

class AzureEmbedder:
    """
    Advanced embedding system using Azure OpenAI with hybrid approach.
    Combines dense embeddings with sparse TF-IDF for optimal retrieval.
    """
    
    def __init__(self,
                 api_key: str,
                 api_base: str,
                 api_version: str = "2024-02-15-preview",
                 embedding_model: str = "text-embedding-large-new",
                 use_hybrid: bool = True,
                 cache_embeddings: bool = True):
        """
        Initialize the Azure Embedder.
        
        Args:
            api_key: Azure OpenAI API key
            api_base: Azure OpenAI base URL
            api_version: API version
            embedding_model: Embedding model deployment name
            use_hybrid: Whether to use hybrid (dense + sparse) embeddings
            cache_embeddings: Whether to cache embeddings to disk
        """
        self.client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=api_base
        )
        
        self.embedding_model = embedding_model
        self.use_hybrid = use_hybrid
        self.cache_embeddings = cache_embeddings
        
        # Initialize TF-IDF vectorizer for hybrid approach
        if use_hybrid:
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2),
                max_df=0.8,
                min_df=2
            )
        
        # Cache setup
        self.cache_dir = Path("embedding_cache")
        if cache_embeddings:
            self.cache_dir.mkdir(exist_ok=True)
        
        logger.info(f"AzureEmbedder initialized with model: {embedding_model}")
        logger.info(f"Hybrid mode: {use_hybrid}, Caching: {cache_embeddings}")
    
    def _generate_cache_key(self, content: str) -> str:
        """Generate a cache key for content."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _load_from_cache(self, cache_key: str) -> Optional[List[float]]:
        """Load embedding from cache if it exists."""
        if not self.cache_embeddings:
            return None
        
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    return pickle.load(f)
            except Exception as e:
                logger.warning(f"Failed to load cache for {cache_key}: {e}")
        return None
    
    def _save_to_cache(self, cache_key: str, embedding: List[float]):
        """Save embedding to cache."""
        if not self.cache_embeddings:
            return
        
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(embedding, f)
        except Exception as e:
            logger.warning(f"Failed to save cache for {cache_key}: {e}")
    
    def _get_dense_embedding(self, text: str) -> List[float]:
        """Get dense embedding from Azure OpenAI."""
        cache_key = self._generate_cache_key(text)
        
        # Try cache first
        cached_embedding = self._load_from_cache(cache_key)
        if cached_embedding is not None:
            return cached_embedding
        
        try:
            # Clean and prepare text
            cleaned_text = text.replace('\n', ' ').strip()
            if not cleaned_text:
                logger.warning("Empty text provided for embedding")
                return [0.0] * 1536  # Default dimension for text-embedding-large
            
            # Get embedding from Azure OpenAI
            response = self.client.embeddings.create(
                input=cleaned_text,
                model=self.embedding_model
            )
            
            embedding = response.data[0].embedding
            
            # Cache the result
            self._save_to_cache(cache_key, embedding)
            
            return embedding
            
        except Exception as e:
            logger.error(f"Failed to get embedding: {e}")
            # Return zero vector as fallback
            return [0.0] * 1536
    
    def _prepare_content_for_embedding(self, chunk) -> str:
        """
        Prepare chunk content for optimal embedding.
        Combines title, content, and important metadata.
        """
        # Start with title for context
        prepared_text = f"Title: {chunk.title}\n"
        
        # Add URL context for website-specific info
        if hasattr(chunk, 'url') and chunk.url:
            url_parts = chunk.url.split('/')
            page_name = url_parts[-1] if url_parts[-1] else url_parts[-2]
            prepared_text += f"Page: {page_name}\n"
        
        # Add content type context
        if hasattr(chunk, 'chunk_type') and chunk.chunk_type:
            prepared_text += f"Type: {chunk.chunk_type}\n"
        
        # Add main content
        prepared_text += f"Content: {chunk.content}"
        
        return prepared_text
    
    def embed_chunks(self, chunks: List) -> EmbeddingResult:
        """
        Embed a list of chunks using hybrid approach.
        
        Args:
            chunks: List of chunk objects from markdown_chunker
            
        Returns:
            EmbeddingResult with embedded chunks
        """
        start_time = datetime.now()
        logger.info(f"Starting embedding process for {len(chunks)} chunks")
        
        embedded_chunks = []
        all_contents = []
        
        # Prepare all content for TF-IDF if using hybrid
        if self.use_hybrid:
            all_contents = [self._prepare_content_for_embedding(chunk) for chunk in chunks]
            
            # Fit TF-IDF vectorizer
            logger.info("Fitting TF-IDF vectorizer...")
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(all_contents)
        
        # Process each chunk
        for i, chunk in enumerate(chunks):
            try:
                # Prepare content for embedding
                prepared_content = self._prepare_content_for_embedding(chunk)
                
                # Generate unique chunk ID
                chunk_id = f"{chunk.url}#{chunk.title}#{i}".replace(' ', '_').replace('/', '_')
                chunk_id = hashlib.md5(chunk_id.encode()).hexdigest()[:12]
                
                # Get dense embedding
                dense_embedding = self._get_dense_embedding(prepared_content)
                
                # Get sparse TF-IDF features if using hybrid
                tfidf_features = None
                if self.use_hybrid:
                    tfidf_features = tfidf_matrix[i].toarray().flatten().tolist()
                
                # Create embedded chunk
                embedded_chunk = EmbeddedChunk(
                    chunk_id=chunk_id,
                    content=chunk.content,
                    title=chunk.title,
                    url=chunk.url,
                    chunk_type=chunk.chunk_type,
                    embedding=dense_embedding,
                    tfidf_features=tfidf_features,
                    metadata={
                        'original_metadata': chunk.metadata if hasattr(chunk, 'metadata') else {},
                        'prepared_content_length': len(prepared_content),
                        'embedding_dimension': len(dense_embedding),
                        'has_tfidf': tfidf_features is not None
                    }
                )
                
                embedded_chunks.append(embedded_chunk)
                
                if (i + 1) % 10 == 0:
                    logger.info(f"Embedded {i + 1}/{len(chunks)} chunks")
                    
            except Exception as e:
                logger.error(f"Failed to embed chunk {i}: {e}")
                continue
        
        # Calculate processing time
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Create result
        result = EmbeddingResult(
            embedded_chunks=embedded_chunks,
            total_chunks=len(embedded_chunks),
            embedding_model=self.embedding_model,
            vector_dimension=len(embedded_chunks[0].embedding) if embedded_chunks else 0,
            processing_time=processing_time,
            metadata={
                'hybrid_mode': self.use_hybrid,
                'tfidf_features': self.tfidf_vectorizer.get_feature_names_out().tolist() if self.use_hybrid else None,
                'cache_enabled': self.cache_embeddings,
                'chunks_processed': len(chunks),
                'chunks_embedded': len(embedded_chunks)
            }
        )
        
        logger.info(f"Embedding completed in {processing_time:.2f}s")
        logger.info(f"Successfully embedded {len(embedded_chunks)}/{len(chunks)} chunks")
        
        return result
    
    def save_embeddings(self, result: EmbeddingResult, output_path: str):
        """
        Save embeddings to disk in multiple formats.
        
        Args:
            result: EmbeddingResult to save
            output_path: Directory to save embeddings
        """
        output_dir = Path(output_path)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save as JSON (without embeddings for readability)
        metadata_file = output_dir / "embeddings_metadata.json"
        metadata = {
            'total_chunks': result.total_chunks,
            'embedding_model': result.embedding_model,
            'vector_dimension': result.vector_dimension,
            'processing_time': result.processing_time,
            'metadata': result.metadata,
            'chunks': [
                {
                    'chunk_id': chunk.chunk_id,
                    'title': chunk.title,
                    'url': chunk.url,
                    'chunk_type': chunk.chunk_type,
                    'content_preview': chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
                    'metadata': chunk.metadata,
                    'created_at': chunk.created_at
                }
                for chunk in result.embedded_chunks
            ]
        }
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        # Save embeddings as pickle for fast loading
        embeddings_file = output_dir / "embeddings.pkl"
        with open(embeddings_file, 'wb') as f:
            pickle.dump(result, f)
        
        # Save embeddings as numpy arrays for compatibility
        embeddings_array = np.array([chunk.embedding for chunk in result.embedded_chunks])
        np.save(output_dir / "embeddings.npy", embeddings_array)
        
        # Save TF-IDF features if available
        if result.embedded_chunks and result.embedded_chunks[0].tfidf_features:
            tfidf_array = np.array([chunk.tfidf_features for chunk in result.embedded_chunks])
            np.save(output_dir / "tfidf_features.npy", tfidf_array)
        
        logger.info(f"Embeddings saved to {output_dir}")
        logger.info(f"Files created: metadata.json, embeddings.pkl, embeddings.npy")
    
    def load_embeddings(self, input_path: str) -> EmbeddingResult:
        """
        Load embeddings from disk.
        
        Args:
            input_path: Directory containing saved embeddings
            
        Returns:
            EmbeddingResult loaded from disk
        """
        input_dir = Path(input_path)
        embeddings_file = input_dir / "embeddings.pkl"
        
        if not embeddings_file.exists():
            raise FileNotFoundError(f"Embeddings file not found: {embeddings_file}")
        
        with open(embeddings_file, 'rb') as f:
            result = pickle.load(f)
        
        logger.info(f"Loaded {result.total_chunks} embeddings from {input_dir}")
        return result
    
    def similarity_search(self, 
                         query: str, 
                         embedded_chunks: List[EmbeddedChunk], 
                         top_k: int = 5,
                         hybrid_weight: float = 0.7) -> List[Tuple[EmbeddedChunk, float]]:
        """
        Perform similarity search using hybrid approach.
        
        Args:
            query: Search query
            embedded_chunks: List of embedded chunks to search
            top_k: Number of top results to return
            hybrid_weight: Weight for dense embeddings (0.0-1.0)
            
        Returns:
            List of (chunk, similarity_score) tuples
        """
        if not embedded_chunks:
            return []
        
        # Get query embedding
        query_embedding = self._get_dense_embedding(query)
        query_embedding = np.array(query_embedding).reshape(1, -1)
        
        # Get all chunk embeddings
        chunk_embeddings = np.array([chunk.embedding for chunk in embedded_chunks])
        
        # Calculate dense similarity
        dense_similarities = cosine_similarity(query_embedding, chunk_embeddings)[0]
        
        final_similarities = dense_similarities
        
        # Add TF-IDF similarity if using hybrid
        if self.use_hybrid and embedded_chunks[0].tfidf_features:
            # Transform query with TF-IDF
            query_tfidf = self.tfidf_vectorizer.transform([query])
            
            # Get TF-IDF features for all chunks
            chunk_tfidf = np.array([chunk.tfidf_features for chunk in embedded_chunks])
            
            # Calculate sparse similarity
            sparse_similarities = cosine_similarity(query_tfidf, chunk_tfidf)[0]
            
            # Combine similarities
            final_similarities = (hybrid_weight * dense_similarities + 
                                (1 - hybrid_weight) * sparse_similarities)
        
        # Get top-k results
        top_indices = np.argsort(final_similarities)[::-1][:top_k]
        
        results = [
            (embedded_chunks[idx], float(final_similarities[idx]))
            for idx in top_indices
        ]
        
        return results


def main():
    """Example usage of AzureEmbedder."""
    print("🚀 Azure Embedder - Website Content Embedding\n")
    
    # Configuration
    from pathlib import Path
    import sys
    
    # Add chunking module to path
    sys.path.append(str(Path(__file__).parent.parent / "chunking"))
    
    try:
        from markdown_chunker import MarkdownChunker
        from config import DEFAULT_AZURE_CONFIG
        
        # Initialize chunker
        chunker = MarkdownChunker(
            max_chunk_size=2000,
            preserve_navigation=False,
            preserve_footer=False,
            min_section_size=200
        )
        
        # Initialize embedder
        embedder = AzureEmbedder(
            api_key=DEFAULT_AZURE_CONFIG.api_key,
            api_base=DEFAULT_AZURE_CONFIG.api_base,
            embedding_model=DEFAULT_AZURE_CONFIG.embedding_deployment_name,
            use_hybrid=True,
            cache_embeddings=True
        )
        
        # Process markdown file
        markdown_path = Path(__file__).parent.parent / "crawler" / "markdown.md"
        
        if markdown_path.exists():
            print("📄 Processing website content...")
            
            # Chunk the content
            chunk_result = chunker.chunk_markdown(markdown_path.read_text(encoding='utf-8'))
            print(f"✅ Created {chunk_result.total_chunks} chunks")
            
            # Embed the chunks
            print("🔄 Generating embeddings...")
            embedding_result = embedder.embed_chunks(chunk_result.chunks)
            
            print(f"✅ Generated embeddings for {embedding_result.total_chunks} chunks")
            print(f"📊 Vector dimension: {embedding_result.vector_dimension}")
            print(f"⏱️  Processing time: {embedding_result.processing_time:.2f}s")
            
            # Save embeddings
            output_dir = "website_embeddings"
            embedder.save_embeddings(embedding_result, output_dir)
            print(f"💾 Embeddings saved to: {output_dir}")
            
            # Test similarity search
            print("\n🔍 Testing similarity search...")
            test_queries = [
                "What products does Caze Labs offer?",
                "Tell me about RedTeamAI security features",
                "How does Cost Sense help with budget planning?",
                "Who are the founders of Caze Labs?"
            ]
            
            for query in test_queries:
                print(f"\n❓ Query: {query}")
                results = embedder.similarity_search(query, embedding_result.embedded_chunks, top_k=3)
                
                for i, (chunk, score) in enumerate(results):
                    print(f"  {i+1}. [{score:.3f}] {chunk.title}")
                    print(f"     URL: {chunk.url}")
                    print(f"     Preview: {chunk.content[:100]}...")
            
        else:
            print("❌ Markdown file not found. Run the crawler first.")
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure chunking module is available")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
