"""
Pydantic models for Speech-to-Text API endpoints
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class STTUploadResponse(BaseModel):
    """Response model for STT audio upload."""
    success: bool
    transcription: Optional[str] = None
    confidence: Optional[float] = None
    processing_time: float
    service_used: Optional[str] = None
    language: Optional[str] = None
    file_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    validation_errors: Optional[List[str]] = None
    tried_services: Optional[List[str]] = None

class STTChatRequest(BaseModel):
    """Request model for STT + Chat combined endpoint."""
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    preferred_stt_service: Optional[str] = Field(None, description="Preferred STT service: 'azure' or 'whisper'")

class STTChatResponse(BaseModel):
    """Response model for STT + Chat combined endpoint."""
    success: bool
    transcription: Optional[str] = None
    chat_response: Optional[str] = None
    session_id: Optional[str] = None
    conversation_type: Optional[str] = None
    confidence: Optional[float] = None
    sources: Optional[Dict[str, List[str]]] = None
    suggested_actions: Optional[List[str]] = None
    stt_processing_time: float
    chat_processing_time: Optional[float] = None
    total_processing_time: float
    service_used: Optional[str] = None
    file_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    conversation_context: Optional[str] = None
    turn_number: Optional[int] = None

class STTServiceStatus(BaseModel):
    """Status model for FREE STT services."""
    local_whisper_available: bool
    google_speech_available: bool
    vosk_offline_available: bool
    supported_formats: List[str]
    max_file_size_mb: float
    target_sample_rate: int
    whisper_model: Optional[str] = None
    vosk_model_path: Optional[str] = None

class AudioValidationResult(BaseModel):
    """Model for audio file validation results."""
    valid: bool
    file_size: int
    file_extension: str
    errors: List[str] = []
