"""
BM25 + Dense Hybrid Embedding System
Superior sparse retrieval using BM25 instead of TF-IDF for website content.
"""

import os
import json
import logging
import numpy as np
import math
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import hashlib
from datetime import datetime
from collections import Counter, defaultdict

# Azure OpenAI
from openai import AzureOpenAI

# Vector similarity (manual implementation to avoid sklearn dependency issues)
# from sklearn.metrics.pairwise import cosine_similarity

# Text processing
import re
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import PorterStemmer

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """
    Manual cosine similarity implementation to avoid sklearn dependency issues.
    
    Args:
        a: Query vector (1D or 2D array)
        b: Document vectors (2D array)
        
    Returns:
        Cosine similarity scores
    """
    if a.ndim == 1:
        a = a.reshape(1, -1)
    
    # Normalize vectors
    a_norm = np.linalg.norm(a, axis=1, keepdims=True)
    b_norm = np.linalg.norm(b, axis=1, keepdims=True)
    
    # Avoid division by zero
    a_norm = np.where(a_norm == 0, 1, a_norm)
    b_norm = np.where(b_norm == 0, 1, b_norm)
    
    # Calculate cosine similarity
    similarity = np.dot(a, b.T) / (a_norm * b_norm.T)
    
    return similarity

# Download NLTK data if needed
try:
    import nltk
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except:
    logger.warning("NLTK download failed, using basic tokenization")

@dataclass
class BM25EmbeddedChunk:
    """Represents a chunk with dense + BM25 embeddings."""
    chunk_id: str
    content: str
    title: str
    url: str
    chunk_type: str
    dense_embedding: List[float]
    bm25_tokens: List[str]  # Processed tokens for BM25
    metadata: Dict[str, Any] = None
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

class BM25Scorer:
    """
    BM25 scoring implementation optimized for website content.
    """
    
    def __init__(self, k1: float = 1.5, b: float = 0.75, use_stemming: bool = True):
        """
        Initialize BM25 scorer.
        
        Args:
            k1: Term frequency saturation parameter (1.2-2.0)
            b: Length normalization parameter (0.0-1.0)
            use_stemming: Whether to use word stemming
        """
        self.k1 = k1
        self.b = b
        self.use_stemming = use_stemming
        
        # Initialize text processing
        try:
            self.stop_words = set(stopwords.words('english'))
        except:
            self.stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        
        if use_stemming:
            try:
                self.stemmer = PorterStemmer()
            except:
                self.stemmer = None
        
        # Will be set during fit
        self.corpus_size = 0
        self.avgdl = 0.0
        self.doc_freqs = defaultdict(int)
        self.idf_cache = {}
        
        logger.info(f"BM25Scorer initialized: k1={k1}, b={b}, stemming={use_stemming}")
    
    def _preprocess_text(self, text: str) -> List[str]:
        """
        Preprocess text for BM25 scoring.
        
        Args:
            text: Input text
            
        Returns:
            List of processed tokens
        """
        # Convert to lowercase and remove special characters
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        
        # Tokenize
        try:
            tokens = word_tokenize(text)
        except:
            tokens = text.split()
        
        # Remove stop words and short tokens
        tokens = [token for token in tokens if token not in self.stop_words and len(token) > 2]
        
        # Apply stemming if enabled
        if self.use_stemming and self.stemmer:
            tokens = [self.stemmer.stem(token) for token in tokens]
        
        return tokens
    
    def fit(self, documents: List[str]):
        """
        Fit BM25 on a corpus of documents.
        
        Args:
            documents: List of document strings
        """
        self.corpus_size = len(documents)
        doc_lengths = []
        
        # Process all documents and build vocabulary
        processed_docs = []
        for doc in documents:
            tokens = self._preprocess_text(doc)
            processed_docs.append(tokens)
            doc_lengths.append(len(tokens))
            
            # Count document frequencies
            unique_tokens = set(tokens)
            for token in unique_tokens:
                self.doc_freqs[token] += 1
        
        # Calculate average document length
        self.avgdl = sum(doc_lengths) / len(doc_lengths) if doc_lengths else 0
        
        # Pre-calculate IDF values
        for token, df in self.doc_freqs.items():
            self.idf_cache[token] = math.log((self.corpus_size - df + 0.5) / (df + 0.5))
        
        logger.info(f"BM25 fitted on {self.corpus_size} documents")
        logger.info(f"Vocabulary size: {len(self.doc_freqs)}")
        logger.info(f"Average document length: {self.avgdl:.2f}")
        
        return processed_docs
    
    def get_scores(self, query: str, doc_tokens_list: List[List[str]]) -> List[float]:
        """
        Calculate BM25 scores for query against documents.
        
        Args:
            query: Search query
            doc_tokens_list: List of tokenized documents
            
        Returns:
            List of BM25 scores
        """
        query_tokens = self._preprocess_text(query)
        scores = []
        
        for doc_tokens in doc_tokens_list:
            score = 0.0
            doc_len = len(doc_tokens)
            
            # Count term frequencies in document
            term_freqs = Counter(doc_tokens)
            
            for query_token in query_tokens:
                if query_token in term_freqs:
                    tf = term_freqs[query_token]
                    idf = self.idf_cache.get(query_token, 0)
                    
                    # BM25 formula
                    numerator = tf * (self.k1 + 1)
                    denominator = tf + self.k1 * (1 - self.b + self.b * (doc_len / self.avgdl))
                    score += idf * (numerator / denominator)
            
            scores.append(score)
        
        return scores

class BM25HybridEmbedder:
    """
    Advanced embedding system using Azure OpenAI + BM25 hybrid approach.
    Superior to TF-IDF for website content retrieval.
    """
    
    def __init__(self,
                 api_key: str,
                 api_base: str,
                 api_version: str = "2024-02-15-preview",
                 embedding_model: str = "text-embedding-large-new",
                 bm25_k1: float = 1.5,
                 bm25_b: float = 0.75,
                 cache_embeddings: bool = True):
        """
        Initialize the BM25 Hybrid Embedder.
        
        Args:
            api_key: Azure OpenAI API key
            api_base: Azure OpenAI base URL
            api_version: API version
            embedding_model: Embedding model deployment name
            bm25_k1: BM25 term frequency saturation parameter
            bm25_b: BM25 length normalization parameter
            cache_embeddings: Whether to cache embeddings to disk
        """
        self.client = AzureOpenAI(
            api_key=api_key,
            api_version=api_version,
            azure_endpoint=api_base
        )
        
        self.embedding_model = embedding_model
        self.cache_embeddings = cache_embeddings
        
        # Initialize BM25 scorer
        self.bm25_scorer = BM25Scorer(k1=bm25_k1, b=bm25_b, use_stemming=True)
        
        # Cache setup
        self.cache_dir = Path("embedding_cache")
        if cache_embeddings:
            self.cache_dir.mkdir(exist_ok=True)
        
        logger.info(f"BM25HybridEmbedder initialized with model: {embedding_model}")
        logger.info(f"BM25 parameters: k1={bm25_k1}, b={bm25_b}")
    
    def _generate_cache_key(self, content: str) -> str:
        """Generate a cache key for content."""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _load_from_cache(self, cache_key: str) -> Optional[List[float]]:
        """Load embedding from cache if it exists."""
        if not self.cache_embeddings:
            return None
        
        cache_file = self.cache_dir / f"{cache_key}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get('embedding', None)
            except Exception as e:
                logger.warning(f"Failed to load cache for {cache_key}: {e}")
        return None
    
    def _save_to_cache(self, cache_key: str, embedding: List[float]):
        """Save embedding to cache."""
        if not self.cache_embeddings:
            return
        
        cache_file = self.cache_dir / f"{cache_key}.json"
        try:
            cache_data = {
                'embedding': embedding,
                'timestamp': datetime.now().isoformat(),
                'dimension': len(embedding)
            }
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2)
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
                return [0.0] * 1536  # Default dimension
            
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
            return [0.0] * 1536
    
    def _prepare_content_for_embedding(self, chunk) -> str:
        """Prepare chunk content for optimal embedding."""
        # Enhanced preparation for website content
        prepared_text = f"Title: {chunk.title}\n"
        
        # Add URL context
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
    
    def embed_chunks(self, chunks: List) -> Dict[str, Any]:
        """
        Embed chunks using BM25 + Dense hybrid approach.
        
        Args:
            chunks: List of chunk objects
            
        Returns:
            Dictionary with embedded chunks and metadata
        """
        start_time = datetime.now()
        logger.info(f"Starting BM25 hybrid embedding for {len(chunks)} chunks")
        
        embedded_chunks = []
        all_contents = []
        
        # Prepare all content for BM25
        for chunk in chunks:
            prepared_content = self._prepare_content_for_embedding(chunk)
            all_contents.append(prepared_content)
        
        # Fit BM25 on all documents
        logger.info("Fitting BM25 scorer...")
        processed_docs = self.bm25_scorer.fit(all_contents)
        
        # Process each chunk
        for i, chunk in enumerate(chunks):
            try:
                prepared_content = all_contents[i]
                
                # Generate unique chunk ID
                chunk_id = f"{chunk.url}#{chunk.title}#{i}".replace(' ', '_').replace('/', '_')
                chunk_id = hashlib.md5(chunk_id.encode()).hexdigest()[:12]
                
                # Get dense embedding
                dense_embedding = self._get_dense_embedding(prepared_content)
                
                # Get BM25 tokens
                bm25_tokens = processed_docs[i]
                
                # Create embedded chunk
                embedded_chunk = BM25EmbeddedChunk(
                    chunk_id=chunk_id,
                    content=chunk.content,
                    title=chunk.title,
                    url=chunk.url,
                    chunk_type=chunk.chunk_type,
                    dense_embedding=dense_embedding,
                    bm25_tokens=bm25_tokens,
                    metadata={
                        'original_metadata': chunk.metadata if hasattr(chunk, 'metadata') else {},
                        'prepared_content_length': len(prepared_content),
                        'embedding_dimension': len(dense_embedding),
                        'bm25_token_count': len(bm25_tokens)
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
        
        result = {
            'embedded_chunks': embedded_chunks,
            'total_chunks': len(embedded_chunks),
            'embedding_model': self.embedding_model,
            'vector_dimension': len(embedded_chunks[0].dense_embedding) if embedded_chunks else 0,
            'processing_time': processing_time,
            'bm25_scorer': self.bm25_scorer,
            'metadata': {
                'bm25_parameters': {'k1': self.bm25_scorer.k1, 'b': self.bm25_scorer.b},
                'vocabulary_size': len(self.bm25_scorer.doc_freqs),
                'average_doc_length': self.bm25_scorer.avgdl,
                'chunks_processed': len(chunks),
                'chunks_embedded': len(embedded_chunks)
            }
        }
        
        logger.info(f"BM25 hybrid embedding completed in {processing_time:.2f}s")
        logger.info(f"Successfully embedded {len(embedded_chunks)}/{len(chunks)} chunks")
        
        return result
    
    def hybrid_search(self, 
                     query: str, 
                     embedded_chunks: List[BM25EmbeddedChunk],
                     bm25_scorer: BM25Scorer,
                     top_k: int = 5,
                     dense_weight: float = 0.6,
                     bm25_weight: float = 0.4) -> List[Tuple[BM25EmbeddedChunk, float]]:
        """
        Perform hybrid search using dense + BM25 scoring.
        
        Args:
            query: Search query
            embedded_chunks: List of embedded chunks
            bm25_scorer: Fitted BM25 scorer
            top_k: Number of results to return
            dense_weight: Weight for dense embeddings
            bm25_weight: Weight for BM25 scores
            
        Returns:
            List of (chunk, combined_score) tuples
        """
        if not embedded_chunks:
            return []
        
        # Get query embedding for dense search
        query_embedding = self._get_dense_embedding(query)
        query_embedding = np.array(query_embedding).reshape(1, -1)
        
        # Get all chunk embeddings
        chunk_embeddings = np.array([chunk.dense_embedding for chunk in embedded_chunks])
        
        # Calculate dense similarities
        dense_similarities = cosine_similarity(query_embedding, chunk_embeddings)[0]
        
        # Get BM25 scores
        doc_tokens_list = [chunk.bm25_tokens for chunk in embedded_chunks]
        bm25_scores = bm25_scorer.get_scores(query, doc_tokens_list)
        
        # Normalize scores to [0, 1]
        if max(dense_similarities) > 0:
            dense_similarities = dense_similarities / max(dense_similarities)
        
        if max(bm25_scores) > 0:
            bm25_scores = np.array(bm25_scores) / max(bm25_scores)
        else:
            bm25_scores = np.array(bm25_scores)
        
        # Combine scores
        combined_scores = (dense_weight * dense_similarities + 
                          bm25_weight * bm25_scores)
        
        # Get top-k results
        top_indices = np.argsort(combined_scores)[::-1][:top_k]
        
        results = [
            (embedded_chunks[idx], float(combined_scores[idx]))
            for idx in top_indices
        ]
        
        return results


def main():
    """Example usage of BM25HybridEmbedder."""
    print("🚀 BM25 Hybrid Embedder - Superior Website Content Embedding\n")
    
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
        
        # Initialize BM25 hybrid embedder
        embedder = BM25HybridEmbedder(
            api_key=DEFAULT_AZURE_CONFIG.api_key,
            api_base=DEFAULT_AZURE_CONFIG.api_base,
            embedding_model=DEFAULT_AZURE_CONFIG.embedding_deployment_name,
            bm25_k1=1.5,  # Optimized for website content
            bm25_b=0.75,  # Good length normalization
            cache_embeddings=True
        )
        
        # Process markdown file
        markdown_path = Path(__file__).parent.parent / "crawler" / "markdown.md"
        
        if markdown_path.exists():
            print("📄 Processing website content...")
            
            # Chunk the content
            chunk_result = chunker.chunk_markdown(markdown_path.read_text(encoding='utf-8'))
            print(f"✅ Created {chunk_result.total_chunks} chunks")
            
            # Embed with BM25 hybrid approach
            print("🔄 Generating BM25 + Dense embeddings...")
            embedding_result = embedder.embed_chunks(chunk_result.chunks)
            
            print(f"✅ Generated embeddings for {embedding_result['total_chunks']} chunks")
            print(f"📊 Vector dimension: {embedding_result['vector_dimension']}")
            print(f"📚 BM25 vocabulary: {embedding_result['metadata']['vocabulary_size']} terms")
            print(f"⏱️  Processing time: {embedding_result['processing_time']:.2f}s")
            
            # Test hybrid search with different query types
            print("\n🔍 Testing BM25 Hybrid Search...")
            test_queries = [
                "RedTeamAI security features",  # Product-specific
                "cost optimization AI",        # Feature-based
                "Caze Labs founders team",      # Company info
                "artificial intelligence solutions",  # General
                "BizConAI lead conversion"      # Specific product feature
            ]
            
            for query in test_queries:
                print(f"\n❓ Query: {query}")
                results = embedder.hybrid_search(
                    query, 
                    embedding_result['embedded_chunks'],
                    embedding_result['bm25_scorer'],
                    top_k=3,
                    dense_weight=0.6,  # Favor semantic understanding
                    bm25_weight=0.4    # But include keyword matching
                )
                
                for i, (chunk, score) in enumerate(results):
                    print(f"  {i+1}. [{score:.3f}] {chunk.title}")
                    print(f"     Type: {chunk.chunk_type} | URL: {chunk.url}")
                    print(f"     Preview: {chunk.content[:100]}...")
            
            # Save results to JSON
            output_file = "bm25_embeddings.json"
            
            # Prepare JSON-serializable data
            json_data = {
                'total_chunks': embedding_result['total_chunks'],
                'embedding_model': embedding_result['embedding_model'],
                'vector_dimension': embedding_result['vector_dimension'],
                'processing_time': embedding_result['processing_time'],
                'metadata': embedding_result['metadata'],
                'chunks': []
            }
            
            # Add chunk data (without embeddings to keep file size manageable)
            for chunk in embedding_result['embedded_chunks']:
                chunk_data = {
                    'chunk_id': chunk.chunk_id,
                    'title': chunk.title,
                    'content': chunk.content,
                    'url': chunk.url,
                    'chunk_type': chunk.chunk_type,
                    'bm25_tokens': chunk.bm25_tokens,
                    'metadata': chunk.metadata,
                    'created_at': chunk.created_at,
                    'embedding_dimension': len(chunk.dense_embedding)
                }
                json_data['chunks'].append(chunk_data)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            print(f"\n💾 BM25 embeddings metadata saved to: {output_file}")
            
            # Save embeddings separately as numpy array for efficiency
            embeddings_array = np.array([chunk.dense_embedding for chunk in embedding_result['embedded_chunks']])
            np.save("bm25_dense_embeddings.npy", embeddings_array)
            print(f"💾 Dense embeddings saved to: bm25_dense_embeddings.npy")
            
        else:
            print("❌ Markdown file not found. Run the crawler first.")
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure chunking module is available")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()
