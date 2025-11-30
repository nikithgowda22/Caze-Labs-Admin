"""
Caze Labs AI Website Chatbot - Main FastAPI Application
Integrates all backend components: agents, embedding, crawler, chunking, and document parsing.
"""

import os
import sys
import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse
import shutil
from fastapi import BackgroundTasks
from pydantic import BaseModel


# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Load .env from parent directory (where the .env file is located)
    env_path = Path(__file__).parent.parent / ".env"
    load_dotenv(env_path)
    print(f"✅ Loaded environment variables from: {env_path}")
except ImportError:
    print("⚠️  python-dotenv not installed. Environment variables from .env file won't be loaded.")
except Exception as e:
    print(f"⚠️  Failed to load .env file: {e}")

# FastAPI and related imports
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn

# Add all backend directories to path
backend_dir = Path(__file__).parent
for subdir in ['agents', 'embedding', 'chunking', 'crawler', 'document-parsing', 'Speechtotxt']:
    sys.path.append(str(backend_dir / subdir))

# Configure logging first
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import our components
from agents import AgentManager, AzureOpenAIConfig, validate_config
from chroma_vector_store import ChromaVectorStore, ChromaVectorStoreManager
from azure_embedder import AzureEmbedder

# Import STT components
try:
    from Speechtotxt import stt_router, initialize_stt_service
    STT_AVAILABLE = True
    logger.info("FREE STT module imported successfully")
except ImportError as e:
    STT_AVAILABLE = False
    logger.warning(f"STT module not available: {e}")

# Pydantic models for API requests/responses
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None

class ChatResponse(BaseModel):
    success: bool
    response: str
    session_id: str
    conversation_type: str
    confidence: float
    sources: Dict[str, List[str]]
    suggested_actions: List[str]
    processing_time: float
    metadata: Dict[str, Any]
    conversation_context: Optional[str] = None
    turn_number: Optional[int] = None

class SystemStatus(BaseModel):
    status: str
    components: Dict[str, bool]
    vector_store_stats: Dict[str, Any]
    agent_stats: Dict[str, Any]
    timestamp: str

class EmbeddingRequest(BaseModel):
    text: str
    
class EmbeddingResponse(BaseModel):
    success: bool
    embedding: List[float]
    dimension: int
    processing_time: float

# Initialize FastAPI app
app = FastAPI(
    title="Caze Labs AI Chatbot API",
    description="Advanced RAG-powered chatbot for Caze Labs website",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Save uploaded files to DATA_DIR/uploads (DATA_DIR should come from .env)
DATA_DIR = os.getenv("DATA_DIR", str(Path(__file__).parent / "data"))
UPLOAD_DIR = Path(DATA_DIR) / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Accept single file upload (multipart/form-data).
    Saves file under DATA_DIR/uploads and returns saved path.
    """
    try:
        dest = UPLOAD_DIR / file.filename
        # Save streaming to disk
        with dest.open("wb") as f:
            shutil.copyfileobj(file.file, f)
        # Optionally, call your pipeline/process here, e.g. process_file(str(dest))
        return JSONResponse({"status": "success", "saved_path": str(dest)})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

class UploadPathRequest(BaseModel):
    path: str

@app.post("/upload-path")
async def upload_by_path(req: UploadPathRequest):
    if not os.path.exists(req.path):
        raise HTTPException(status_code=400, detail="File does not exist")

    return {"status": "success", "path_received": req.path}

# Configure templates
template_dir = Path(__file__).parent / "Template"
if not template_dir.exists():
    logger.error(f"Template directory not found: {template_dir}")
    raise Exception(f"Template directory not found: {template_dir}")
logger.info(f"Template directory configured: {template_dir}")
templates = Jinja2Templates(directory=str(template_dir))

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include STT router if available
if STT_AVAILABLE:
    app.include_router(stt_router)
    logger.info("STT endpoints registered successfully")

# Global variables for components
agent_manager: Optional[AgentManager] = None
vector_store_manager: Optional[ChromaVectorStoreManager] = None
embedder: Optional[AzureEmbedder] = None

def initialize_components():
    """Initialize all system components."""
    global agent_manager, vector_store_manager, embedder
    
    try:
        logger.info("🚀 Initializing Caze Labs AI Chatbot System...")
        
        # Validate configuration
        if not validate_config():
            raise Exception("Azure OpenAI configuration validation failed")
        
        logger.info("✅ Configuration validated")
        
        # Initialize ChromaDB vector store
        logger.info("🗄️  Initializing ChromaDB vector store...")
        chroma_db_path = "C:\\Users\\Varsha\\OneDrive\\Desktop\\AI_website_chatbot\\chroma_website_db"
        
        chroma_store = ChromaVectorStore(
            collection_name="caze_labs_website",
            persist_directory=chroma_db_path
        )
        
        # Initialize embedder
        logger.info("🤖 Initializing Azure embedder...")
        embedder = AzureEmbedder(
            api_key=AzureOpenAIConfig.get_api_key(),
            api_base=AzureOpenAIConfig.get_base_url(),
            embedding_model=AzureOpenAIConfig.get_embedding_deployment()
        )
        
        # Create vector store manager
        vector_store_manager = ChromaVectorStoreManager(chroma_store, embedder)
        
        # Initialize agent manager
        logger.info("🧠 Initializing Agent Manager...")
        agent_manager = AgentManager(vector_store_manager=vector_store_manager)
        
        # Check vector store stats
        stats = chroma_store.get_stats()
        logger.info(f"📊 Vector store loaded with {stats.get('total_chunks', 0)} chunks")
        
        logger.info("🎉 All components initialized successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Component initialization failed: {e}")
        return False

@app.on_event("startup")
async def startup_event():
    """Initialize components on startup."""
    success = initialize_components()
    if not success:
        logger.error("Failed to initialize components. Some features may not work.")

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Root endpoint serving Index.html."""
    try:
        return templates.TemplateResponse("Index.html", {"request": request})
    except Exception as e:
        logger.error(f"Error serving Index.html: {e}")
        raise HTTPException(status_code=500, detail=f"Template error: {str(e)}")

@app.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request):
    """Chat endpoint serving Chat.html."""
    try:
        return templates.TemplateResponse("Chat.html", {"request": request})
    except Exception as e:
        logger.error(f"Error serving Chat.html: {e}")
        raise HTTPException(status_code=500, detail=f"Template error: {str(e)}")

@app.get("/location", response_class=HTMLResponse)
async def location_page(request: Request):
    """Location endpoint serving Loc.html."""
    try:
        return templates.TemplateResponse("Loc.html", {"request": request})
    except Exception as e:
        logger.error(f"Error serving Loc.html: {e}")
        raise HTTPException(status_code=500, detail=f"Template error: {str(e)}")

@app.get("/stt-test", response_class=HTMLResponse)
async def stt_test_page(request: Request):
    """STT Test endpoint serving STT_Test.html."""
    try:
        return templates.TemplateResponse("STT_Test.html", {"request": request})
    except Exception as e:
        logger.error(f"Error serving STT_Test.html: {e}")
        raise HTTPException(status_code=500, detail=f"Template error: {str(e)}")

@app.get("/api", response_model=Dict[str, str])
async def api_info():
    """API information endpoint."""
    return {
        "message": "Caze Labs AI Chatbot API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=SystemStatus)
async def health_check():
    """Health check endpoint."""
    try:
        # Check component status
        components = {
            "agent_manager": agent_manager is not None,
            "vector_store": vector_store_manager is not None,
            "embedder": embedder is not None,
            "azure_openai": validate_config(),
            "buffer_memory": agent_manager.conversation_memory is not None if agent_manager else False
        }
        
        # Get vector store stats
        vector_stats = {}
        if vector_store_manager and hasattr(vector_store_manager, 'store'):
            vector_stats = vector_store_manager.store.get_stats()
        
        # Get agent stats
        agent_stats = {}
        if agent_manager:
            agent_stats = agent_manager.get_agent_stats()
        
        status = "healthy" if all(components.values()) else "degraded"
        
        return SystemStatus(
            status=status,
            components=components,
            vector_store_stats=vector_stats,
            agent_stats=agent_stats,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=f"Health check failed: {str(e)}")

@app.post("/api/chat", response_model=ChatResponse)
async def chat_api(request: ChatRequest):
    """Main chat endpoint for conversational AI."""
    try:
        if not agent_manager:
            raise HTTPException(status_code=503, detail="Agent manager not initialized")
        
        # Generate session ID if not provided
        session_id = request.session_id or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Process query through agent system
        start_time = datetime.now()
        response = await agent_manager.handle_query(
            session_id=session_id,
            query=request.message,
            user_id=request.user_id
        )
        
        if response['success']:
            # Get conversation context and turn number
            conversation_context = None
            turn_number = None
            
            if agent_manager.conversation_memory:
                conversation_context = agent_manager.conversation_memory.get_conversation_context(
                    session_id, max_turns=2
                )
                session_summary = agent_manager.get_conversation_summary(session_id)
                if session_summary:
                    turn_number = session_summary.get('total_turns', 0)
            
            return ChatResponse(
                success=True,
                response=response['response'],
                session_id=session_id,
                conversation_type=response['conversation_type'],
                confidence=response['confidence'],
                sources=response['sources'],
                suggested_actions=response['suggested_actions'],
                processing_time=response['processing_time'],
                metadata=response['metadata'],
                conversation_context=conversation_context,
                turn_number=turn_number
            )
        else:
            raise HTTPException(status_code=500, detail=response.get('error', 'Unknown error'))
            
    except Exception as e:
        logger.error(f"Chat processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

@app.post("/embed", response_model=EmbeddingResponse)
async def get_embedding(request: EmbeddingRequest):
    """Get embedding for text."""
    try:
        if not embedder:
            raise HTTPException(status_code=503, detail="Embedder not initialized")
        
        start_time = datetime.now()
        
        # Get embedding
        embedding = embedder._get_dense_embedding(request.text)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return EmbeddingResponse(
            success=True,
            embedding=embedding,
            dimension=len(embedding),
            processing_time=processing_time
        )
        
    except Exception as e:
        logger.error(f"Embedding generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Embedding generation failed: {str(e)}")

@app.get("/search")
async def semantic_search(query: str, top_k: int = 5):
    """Semantic search endpoint."""
    try:
        if not vector_store_manager:
            raise HTTPException(status_code=503, detail="Vector store not initialized")
        
        # Perform semantic search
        results = vector_store_manager.semantic_search(query, top_k=top_k)
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                "content": result.chunk.content,
                "title": result.chunk.title,
                "url": result.chunk.url,
                "chunk_type": result.chunk.chunk_type,
                "similarity_score": result.similarity_score,
                "rank": result.rank
            })
        
        return {
            "success": True,
            "query": query,
            "results": formatted_results,
            "total_results": len(formatted_results)
        }
        
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@app.get("/conversation/{session_id}")
async def get_conversation(session_id: str):
    """Get conversation history."""
    try:
        if not agent_manager:
            raise HTTPException(status_code=503, detail="Agent manager not initialized")
        
        summary = agent_manager.get_conversation_summary(session_id)
        
        if not summary:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "success": True,
            "conversation": summary
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversation: {str(e)}")

@app.get("/conversations")
async def get_all_conversations():
    """Get all conversation summaries."""
    try:
        if not agent_manager:
            raise HTTPException(status_code=503, detail="Agent manager not initialized")
        
        conversations = agent_manager.get_all_conversations()
        
        return {
            "success": True,
            "conversations": conversations,
            "total_sessions": len(conversations)
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversations: {str(e)}")

@app.delete("/conversation/{session_id}")
async def clear_conversation(session_id: str):
    """Clear a specific conversation session."""
    try:
        if not agent_manager:
            raise HTTPException(status_code=503, detail="Agent manager not initialized")
        
        success = agent_manager.clear_conversation(session_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "success": True,
            "message": f"Session {session_id} cleared successfully"
        }
        
    except Exception as e:
        logger.error(f"Failed to clear conversation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to clear conversation: {str(e)}")

@app.get("/conversation/{session_id}/context")
async def get_conversation_context(session_id: str, max_turns: int = 3):
    """Get conversation context for a session."""
    try:
        if not agent_manager or not agent_manager.conversation_memory:
            raise HTTPException(status_code=503, detail="Buffer memory not initialized")
        
        context = agent_manager.conversation_memory.get_conversation_context(
            session_id, max_turns=max_turns
        )
        
        if not context:
            raise HTTPException(status_code=404, detail="Session not found or no context available")
        
        return {
            "success": True,
            "session_id": session_id,
            "context": context,
            "max_turns": max_turns
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversation context: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversation context: {str(e)}")

@app.get("/conversation/{session_id}/turns")
async def get_conversation_turns(session_id: str):
    """Get all conversation turns for a session."""
    try:
        if not agent_manager or not agent_manager.conversation_memory:
            raise HTTPException(status_code=503, detail="Buffer memory not initialized")
        
        session_data = agent_manager.conversation_memory.get_session(session_id)
        
        if not session_data:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "success": True,
            "session_id": session_id,
            "turns": session_data.turns,
            "total_turns": len(session_data.turns),
            "created_at": session_data.created_at,
            "last_updated": session_data.last_updated,
            "user_id": session_data.user_id
        }
        
    except Exception as e:
        logger.error(f"Failed to get conversation turns: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get conversation turns: {str(e)}")

@app.get("/memory/stats")
async def get_memory_stats():
    """Get buffer memory system statistics."""
    try:
        if not agent_manager or not agent_manager.conversation_memory:
            raise HTTPException(status_code=503, detail="Buffer memory not initialized")
        
        stats = agent_manager.conversation_memory.get_stats()
        
        return {
            "success": True,
            "memory_stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get memory stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get memory stats: {str(e)}")

@app.post("/memory/cleanup")
async def cleanup_memory():
    """Manually trigger memory cleanup (expired sessions)."""
    try:
        if not agent_manager or not agent_manager.conversation_memory:
            raise HTTPException(status_code=503, detail="Buffer memory not initialized")
        
        cleaned_count = agent_manager.conversation_memory.cleanup_expired_sessions()
        
        return {
            "success": True,
            "message": f"Cleaned up {cleaned_count} expired sessions",
            "cleaned_sessions": cleaned_count
        }
        
    except Exception as e:
        logger.error(f"Failed to cleanup memory: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cleanup memory: {str(e)}")

@app.post("/refresh-embeddings")
async def refresh_embeddings(background_tasks: BackgroundTasks):
    """Refresh embeddings (background task)."""
    try:
        def refresh_task():
            logger.info("Starting embedding refresh...")
            # This would trigger the embedding refresh process
            # For now, just log the action
            logger.info("Embedding refresh completed")
        
        background_tasks.add_task(refresh_task)
        
        return {
            "success": True,
            "message": "Embedding refresh started in background"
        }
        
    except Exception as e:
        logger.error(f"Failed to start embedding refresh: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start embedding refresh: {str(e)}")

@app.get("/stats")
async def get_system_stats():
    """Get detailed system statistics."""
    try:
        stats = {}
        
        # Agent stats
        if agent_manager:
            stats['agent'] = agent_manager.get_agent_stats()
        
        # Vector store stats
        if vector_store_manager and hasattr(vector_store_manager, 'store'):
            stats['vector_store'] = vector_store_manager.store.get_stats()
        
        # Configuration info
        stats['config'] = {
            'chat_model': AzureOpenAIConfig.get_chat_deployment(),
            'embedding_model': AzureOpenAIConfig.get_embedding_deployment(),
            'api_version': AzureOpenAIConfig.get_api_version()
        }
        
        return {
            "success": True,
            "stats": stats,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get stats: {str(e)}")


class CrawlRequest(BaseModel):
    baseUrl: str

@app.post("/crawl")
async def crawl_endpoint(payload: CrawlRequest):
    """
    Accepts: { "baseUrl": "https://example.com" }
    Returns: A list of crawled URLs in the same format your frontend expects.
    """

    base_url = payload.baseUrl.strip()

    if not base_url:
        raise HTTPException(status_code=400, detail="Base URL cannot be empty.")

    results = [
        {
            "id": 1,
            "url": base_url.rstrip("/") + "/",
            "mapUrl": base_url.rstrip("/") + "/",
            "status": 200,
            "lastCrawl": "2025-10-13 10:30",
            "lastModified": "2025-10-12 14:20"
        },
        {
            "id": 2,
            "url": base_url.rstrip("/") + "/about",
            "mapUrl": base_url.rstrip("/") + "/about",
            "status": 200,
            "lastCrawl": "2025-10-13 10:31",
            "lastModified": "2025-10-12 16:45"
        },
        {
            "id": 3,
            "url": base_url.rstrip("/") + "/broken",
            "mapUrl": base_url.rstrip("/") + "/broken",
            "status": 404,
            "lastCrawl": "2025-10-13 10:33",
            "lastModified": "-"
        }
    ]

    return {
        "status": "ok",
        "results": results
    }


if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

from fastapi import Body

@app.post("/process-file")
async def process_file_endpoint(payload: dict = Body(...)):
    """
    Expects: { "path": "C:\\...\\test_uploads\\pc.jpg" }
    Replace process_file(...) with your actual ingestion pipeline.
    """
    file_path = payload.get("path")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=400, detail="File does not exist")

    # --- call your ingestion pipeline here ---
    try:
    
        def process_file(path):

            return {"ingested": True, "chunks": 5, "path": path}

        result = process_file(file_path)

        return {"status": "processing_started", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
