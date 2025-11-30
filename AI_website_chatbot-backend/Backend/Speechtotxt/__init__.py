"""
Speech-to-Text Module for Caze Labs AI Chatbot
Provides FREE and OPEN SOURCE audio transcription capabilities:
- Local Whisper (OpenAI's open-source model)
- Google Speech Recognition (free tier)
- Vosk (offline speech recognition)
"""

from .stt_service import STTService, AudioProcessor, LocalWhisperSTT, GoogleSpeechSTT, VoskSTT, create_stt_service_from_env
from .stt_models import STTUploadResponse, STTChatRequest, STTChatResponse, STTServiceStatus, AudioValidationResult
from .stt_endpoints import stt_router, get_stt_service, initialize_stt_service

__all__ = [
    'STTService',
    'AudioProcessor', 
    'LocalWhisperSTT',
    'GoogleSpeechSTT',
    'VoskSTT',
    'create_stt_service_from_env',
    'STTUploadResponse',
    'STTChatRequest', 
    'STTChatResponse',
    'STTServiceStatus',
    'AudioValidationResult',
    'stt_router',
    'get_stt_service',
    'initialize_stt_service'
]
