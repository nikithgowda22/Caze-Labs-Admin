"""
STT API Endpoints for FastAPI integration
"""

import logging
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import JSONResponse

from .stt_service import STTService, create_stt_service_from_env
from .stt_models import (
    STTUploadResponse, 
    STTChatRequest, 
    STTChatResponse, 
    STTServiceStatus,
    AudioValidationResult
)

logger = logging.getLogger(__name__)

# Create router for STT endpoints
stt_router = APIRouter(prefix="/api/stt", tags=["Speech-to-Text"])

# Global STT service instance
_stt_service: Optional[STTService] = None

def get_stt_service() -> STTService:
    """Dependency to get STT service instance."""
    global _stt_service
    if _stt_service is None:
        _stt_service = create_stt_service_from_env()
    return _stt_service

@stt_router.get("/status", response_model=STTServiceStatus)
async def get_stt_status(stt_service: STTService = Depends(get_stt_service)):
    """Get STT service status and capabilities."""
    try:
        available_services = stt_service.get_available_services()
        
        return STTServiceStatus(
            local_whisper_available=available_services['local_whisper'],
            google_speech_available=available_services['google_speech'],
            vosk_offline_available=available_services['vosk_offline'],
            supported_formats=stt_service.audio_processor.SUPPORTED_FORMATS,
            max_file_size_mb=stt_service.audio_processor.MAX_FILE_SIZE / (1024 * 1024),
            target_sample_rate=stt_service.audio_processor.TARGET_SAMPLE_RATE,
            whisper_model=stt_service.local_whisper.model_name if stt_service.local_whisper else None,
            vosk_model_path=stt_service.vosk_stt.model_path if stt_service.vosk_stt else None
        )
    except Exception as e:
        logger.error(f"Failed to get STT status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get STT status: {str(e)}")

@stt_router.post("/transcribe", response_model=STTUploadResponse)
async def transcribe_audio(
    audio_file: UploadFile = File(..., description="Audio file to transcribe"),
    preferred_service: Optional[str] = Form(None, description="Preferred STT service: 'whisper', 'google', or 'vosk'"),
    stt_service: STTService = Depends(get_stt_service)
):
    """
    Transcribe uploaded audio file to text.
    
    Supports multiple audio formats: WAV, MP3, M4A, OGG, FLAC, WebM
    Maximum file size: 25MB
    """
    try:
        # Check if any STT service is available
        available_services = stt_service.get_available_services()
        if not any(available_services.values()):
            raise HTTPException(
                status_code=503, 
                detail="No STT services available. Install dependencies: pip install openai-whisper SpeechRecognition"
            )
        
        # Read audio file
        audio_data = await audio_file.read()
        
        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")
        
        # Transcribe audio
        start_time = datetime.now()
        result = await stt_service.transcribe_audio_file(
            file_data=audio_data,
            filename=audio_file.filename or "audio.wav",
            preferred_service=preferred_service
        )
        
        total_time = (datetime.now() - start_time).total_seconds()
        
        if result['success']:
            return STTUploadResponse(
                success=True,
                transcription=result['transcription'],
                confidence=result.get('confidence'),
                processing_time=result.get('processing_time', total_time),
                service_used=result.get('service'),
                language=result.get('language'),
                file_info=result.get('file_info')
            )
        else:
            return STTUploadResponse(
                success=False,
                processing_time=total_time,
                error=result.get('error'),
                validation_errors=result.get('validation_errors'),
                tried_services=result.get('tried_services')
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"STT transcription failed: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

@stt_router.post("/chat", response_model=STTChatResponse)
async def stt_chat(
    audio_file: UploadFile = File(..., description="Audio file containing voice message"),
    session_id: Optional[str] = Form(None, description="Chat session ID"),
    user_id: Optional[str] = Form(None, description="User ID"),
    preferred_stt_service: Optional[str] = Form(None, description="Preferred STT service: 'whisper', 'google', or 'vosk'"),
    stt_service: STTService = Depends(get_stt_service)
):
    """
    Combined STT + Chat endpoint: transcribe audio and process through chat system.
    
    This endpoint:
    1. Transcribes the uploaded audio file to text
    2. Sends the transcribed text to the chat system
    3. Returns both transcription and chat response
    """
    try:
        # Import here to avoid circular imports
        from ..app import agent_manager, ChatRequest
        
        if not agent_manager:
            raise HTTPException(status_code=503, detail="Chat system not initialized")
        
        # Check STT service availability
        available_services = stt_service.get_available_services()
        if not any(available_services.values()):
            raise HTTPException(
                status_code=503, 
                detail="No STT services available. Install dependencies: pip install openai-whisper SpeechRecognition"
            )
        
        # Read and transcribe audio
        audio_data = await audio_file.read()
        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")
        
        stt_start_time = datetime.now()
        transcription_result = await stt_service.transcribe_audio_file(
            file_data=audio_data,
            filename=audio_file.filename or "audio.wav",
            preferred_service=preferred_stt_service
        )
        stt_processing_time = (datetime.now() - stt_start_time).total_seconds()
        
        if not transcription_result['success']:
            return STTChatResponse(
                success=False,
                stt_processing_time=stt_processing_time,
                total_processing_time=stt_processing_time,
                error=f"Transcription failed: {transcription_result.get('error')}",
                file_info=transcription_result.get('file_info')
            )
        
        transcription = transcription_result['transcription']
        if not transcription or not transcription.strip():
            return STTChatResponse(
                success=False,
                transcription=transcription,
                stt_processing_time=stt_processing_time,
                total_processing_time=stt_processing_time,
                error="No speech detected in audio file",
                service_used=transcription_result.get('service'),
                file_info=transcription_result.get('file_info')
            )
        
        # Generate session ID if not provided
        if not session_id:
            session_id = f"stt_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Process through chat system
        chat_start_time = datetime.now()
        chat_response = await agent_manager.handle_query(
            session_id=session_id,
            query=transcription,
            user_id=user_id
        )
        chat_processing_time = (datetime.now() - chat_start_time).total_seconds()
        
        total_processing_time = stt_processing_time + chat_processing_time
        
        if chat_response['success']:
            # Get conversation context if available
            conversation_context = None
            turn_number = None
            
            if agent_manager.conversation_memory:
                conversation_context = agent_manager.conversation_memory.get_conversation_context(
                    session_id, max_turns=2
                )
                session_summary = agent_manager.get_conversation_summary(session_id)
                if session_summary:
                    turn_number = session_summary.get('total_turns', 0)
            
            return STTChatResponse(
                success=True,
                transcription=transcription,
                chat_response=chat_response['response'],
                session_id=session_id,
                conversation_type=chat_response['conversation_type'],
                confidence=transcription_result.get('confidence'),
                sources=chat_response['sources'],
                suggested_actions=chat_response['suggested_actions'],
                stt_processing_time=stt_processing_time,
                chat_processing_time=chat_processing_time,
                total_processing_time=total_processing_time,
                service_used=transcription_result.get('service'),
                file_info=transcription_result.get('file_info'),
                metadata=chat_response['metadata'],
                conversation_context=conversation_context,
                turn_number=turn_number
            )
        else:
            return STTChatResponse(
                success=False,
                transcription=transcription,
                session_id=session_id,
                stt_processing_time=stt_processing_time,
                chat_processing_time=chat_processing_time,
                total_processing_time=total_processing_time,
                service_used=transcription_result.get('service'),
                file_info=transcription_result.get('file_info'),
                error=f"Chat processing failed: {chat_response.get('error')}"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"STT Chat processing failed: {e}")
        raise HTTPException(status_code=500, detail=f"STT Chat processing failed: {str(e)}")

@stt_router.post("/validate")
async def validate_audio_file(
    audio_file: UploadFile = File(..., description="Audio file to validate"),
    stt_service: STTService = Depends(get_stt_service)
):
    """Validate audio file without transcribing."""
    try:
        # Read file for validation
        audio_data = await audio_file.read()
        
        if not audio_data:
            raise HTTPException(status_code=400, detail="Empty audio file")
        
        # Validate audio file
        validation = stt_service.audio_processor.validate_audio_file(
            audio_data, 
            audio_file.filename or "audio.wav"
        )
        
        return AudioValidationResult(**validation)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio validation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Audio validation failed: {str(e)}")

# Initialize STT service on module import
def initialize_stt_service():
    """Initialize the global STT service."""
    global _stt_service
    try:
        _stt_service = create_stt_service_from_env()
        logger.info("STT service initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize STT service: {e}")
        _stt_service = None

# Initialize on import
initialize_stt_service()
