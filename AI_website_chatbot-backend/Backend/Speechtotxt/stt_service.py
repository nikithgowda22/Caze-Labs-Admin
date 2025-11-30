"""
Speech-to-Text Service for Caze Labs AI Chatbot
Handles audio file processing and transcription using FREE and OPEN SOURCE models:
- Local Whisper (OpenAI's open-source model)
- Google Speech Recognition (free tier)
- Vosk (offline speech recognition)
"""

import os
import io
import logging
import tempfile
from typing import Optional, Dict, Any, Union
from pathlib import Path
import asyncio
from datetime import datetime

# Audio processing (optional dependencies)
try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logging.warning("librosa not available. Install with: pip install librosa soundfile")

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    logging.warning("numpy not available. Install with: pip install numpy")

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False
    logging.warning("pydub not available. Install with: pip install pydub")

# Local Whisper (Free & Open Source)
try:
    import whisper
    WHISPER_LOCAL_AVAILABLE = True
except ImportError:
    WHISPER_LOCAL_AVAILABLE = False
    logging.warning("Local Whisper not available. Install with: pip install openai-whisper")

# SpeechRecognition with Google (Free tier)
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False
    logging.warning("SpeechRecognition not available. Install with: pip install SpeechRecognition")

# Vosk (Offline speech recognition)
try:
    import vosk
    import json
    VOSK_AVAILABLE = True
except ImportError:
    VOSK_AVAILABLE = False
    logging.warning("Vosk not available. Install with: pip install vosk")

logger = logging.getLogger(__name__)

class AudioProcessor:
    """Handles audio file processing and format conversion."""
    
    SUPPORTED_FORMATS = ['.wav', '.mp3', '.m4a', '.ogg', '.flac', '.webm']
    MAX_FILE_SIZE = 25 * 1024 * 1024  # 25MB limit
    TARGET_SAMPLE_RATE = 16000  # 16kHz for speech recognition
    
    @staticmethod
    def validate_audio_file(file_data: bytes, filename: str) -> Dict[str, Any]:
        """Validate audio file size and format."""
        try:
            file_size = len(file_data)
            file_extension = Path(filename).suffix.lower()
            
            validation_result = {
                'valid': True,
                'file_size': file_size,
                'file_extension': file_extension,
                'errors': []
            }
            
            # Check file size
            if file_size > AudioProcessor.MAX_FILE_SIZE:
                validation_result['valid'] = False
                validation_result['errors'].append(f"File size ({file_size / (1024*1024):.1f}MB) exceeds limit ({AudioProcessor.MAX_FILE_SIZE / (1024*1024)}MB)")
            
            # Check file format
            if file_extension not in AudioProcessor.SUPPORTED_FORMATS:
                validation_result['valid'] = False
                validation_result['errors'].append(f"Unsupported format: {file_extension}. Supported: {', '.join(AudioProcessor.SUPPORTED_FORMATS)}")
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Audio validation error: {e}")
            return {
                'valid': False,
                'errors': [f"Validation error: {str(e)}"]
            }
    
    @staticmethod
    def process_audio(file_data: bytes, filename: str) -> Optional[bytes]:
        """Process audio file to optimal format for speech recognition."""
        try:
            # Check if audio processing libraries are available
            if not LIBROSA_AVAILABLE and not PYDUB_AVAILABLE:
                logger.error("No audio processing libraries available. Install librosa or pydub.")
                return None
            
            # Handle WebM files specially
            file_ext = Path(filename).suffix.lower()
            
            if file_ext == '.webm' and PYDUB_AVAILABLE:
                # For WebM files, try pydub first (better WebM support)
                try:
                    
                    # Create temporary file
                    with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as temp_file:
                        temp_file.write(file_data)
                        temp_path = temp_file.name
                    
                    try:
                        # Load with pydub (handles WebM better)
                        audio = AudioSegment.from_file(temp_path, format="webm")
                        
                        # Convert to WAV with target sample rate
                        audio = audio.set_frame_rate(AudioProcessor.TARGET_SAMPLE_RATE)
                        audio = audio.set_channels(1)  # Mono
                        
                        # Export to bytes
                        output_buffer = io.BytesIO()
                        audio.export(output_buffer, format="wav")
                        output_buffer.seek(0)
                        
                        logger.info(f"WebM audio processed successfully: {len(output_buffer.getvalue())} bytes")
                        return output_buffer.getvalue()
                        
                    finally:
                        # Clean up temp file
                        try:
                            os.unlink(temp_path)
                        except:
                            pass
                            
                except Exception as e:
                    logger.warning(f"Pydub WebM processing failed: {e}, trying librosa...")
            
            # Fallback to librosa for other formats or if pydub fails
            if LIBROSA_AVAILABLE:
                with tempfile.NamedTemporaryFile(suffix=file_ext, delete=False) as temp_file:
                    temp_file.write(file_data)
                    temp_path = temp_file.name
                
                try:
                    # Load audio with librosa
                    audio_data, sample_rate = librosa.load(temp_path, sr=AudioProcessor.TARGET_SAMPLE_RATE)
                    
                    # Normalize audio
                    audio_data = librosa.util.normalize(audio_data)
                    
                    # Convert to WAV format in memory
                    output_buffer = io.BytesIO()
                    sf.write(output_buffer, audio_data, AudioProcessor.TARGET_SAMPLE_RATE, format='WAV')
                    output_buffer.seek(0)
                    logger.info(f"Audio processed with librosa: {len(output_buffer.getvalue())} bytes")
                    return output_buffer.getvalue()
                    
                except Exception as e:
                    logger.error(f"Audio processing error with librosa: {e}")
                    
                    # Last resort: try to return original data if it's already WAV-like
                    if file_ext in ['.wav', '.wave']:
                        logger.info("Returning original WAV data as fallback")
                        return file_data
                        
                    return None
                finally:
                    # Clean up temporary file
                    try:
                        os.unlink(temp_path)
                    except:
                        pass
            else:
                logger.error("librosa not available for audio processing")
                return None
                    
        except Exception as e:
            logger.error(f"Audio processing failed: {e}")
            return None

class LocalWhisperSTT:
    
    def __init__(self, model_name: str = "base"):
        """
        Initialize local Whisper model.
        
        Available models: tiny, base, small, medium, large
        - tiny: fastest, least accurate (~39MB)
        - base: good balance (~74MB) - DEFAULT
        - small: better accuracy (~244MB)
        - medium: high accuracy (~769MB)
        - large: highest accuracy (~1550MB)
        """
        self.model_name = model_name
        self.model = None
        
        if WHISPER_LOCAL_AVAILABLE:
            try:
                logger.info(f"Loading Whisper model '{model_name}'...")
                self.model = whisper.load_model(model_name)
                logger.info(f"Local Whisper model '{model_name}' loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                self.model = None
    
    def is_available(self) -> bool:
        """Check if local Whisper is available."""
        return WHISPER_LOCAL_AVAILABLE and self.model is not None
    
    async def transcribe_audio(self, audio_data: bytes, filename: str = "audio.wav") -> Dict[str, Any]:
        """Transcribe audio using local Whisper model."""
        if not self.is_available():
            raise Exception("Local Whisper not available")
        
        try:
            # Create temporary file for Whisper
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_path = temp_file.name
            
            try:
                start_time = datetime.now()
                
                # Transcribe using local Whisper
                result = await asyncio.get_event_loop().run_in_executor(
                    None, 
                    lambda: self.model.transcribe(temp_path, language="en")
                )
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                text = result.get("text", "").strip()
                
                if text:
                    return {
                        'success': True,
                        'transcription': text,
                        'confidence': 0.85,  # Whisper doesn't provide confidence scores
                        'processing_time': processing_time,
                        'service': f'local_whisper_{self.model_name}',
                        'language': result.get('language', 'en')
                    }
                else:
                    return {
                        'success': False,
                        'error': 'No speech detected in audio',
                        'processing_time': processing_time,
                        'service': f'local_whisper_{self.model_name}'
                    }
                    
            finally:
                # Clean up temporary file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    
        except Exception as e:
            logger.error(f"Local Whisper transcription error: {e}")
            return {
                'success': False,
                'error': f'Local Whisper transcription failed: {str(e)}',
                'service': f'local_whisper_{self.model_name}'
            }

class GoogleSpeechSTT:
    """Google Speech Recognition implementation (Free tier)."""
    
    def __init__(self):
        self.recognizer = None
        
        if SPEECH_RECOGNITION_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                # Adjust for ambient noise
                self.recognizer.energy_threshold = 300
                self.recognizer.dynamic_energy_threshold = True
                logger.info("Google Speech Recognition initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Google Speech Recognition: {e}")
                self.recognizer = None
    
    def is_available(self) -> bool:
        """Check if Google Speech Recognition is available."""
        return SPEECH_RECOGNITION_AVAILABLE and self.recognizer is not None
    
    async def transcribe_audio(self, audio_data: bytes, filename: str = "audio.wav") -> Dict[str, Any]:
        """Transcribe audio using Google Speech Recognition (free tier)."""
        if not self.is_available():
            raise Exception("Google Speech Recognition not available")
        
        try:
            # Create temporary WAV file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_path = temp_file.name
            
            try:
                start_time = datetime.now()
                
                # Load audio file
                with sr.AudioFile(temp_path) as source:
                    # Adjust for ambient noise
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    # Record the audio
                    audio = self.recognizer.record(source)
                
                # Transcribe using Google Speech Recognition
                text = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self.recognizer.recognize_google(audio, language="en-US")
                )
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                return {
                    'success': True,
                    'transcription': text,
                    'confidence': 0.8,  # Google doesn't provide confidence in free tier
                    'processing_time': processing_time,
                    'service': 'google_speech_free',
                    'language': 'en'
                }
                
            finally:
                # Clean up temporary file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    
        except sr.UnknownValueError:
            return {
                'success': False,
                'error': 'Google Speech Recognition could not understand the audio',
                'service': 'google_speech_free'
            }
        except sr.RequestError as e:
            logger.error(f"Google Speech Recognition request error: {e}")
            return {
                'success': False,
                'error': f'Google Speech Recognition service error: {str(e)}',
                'service': 'google_speech_free'
            }
        except Exception as e:
            logger.error(f"Google Speech transcription error: {e}")
            return {
                'success': False,
                'error': f'Google Speech transcription failed: {str(e)}',
                'service': 'google_speech_free'
            }

class VoskSTT:
    """Vosk offline speech recognition implementation (Free & Open Source)."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Vosk model.
        
        Args:
            model_path: Path to Vosk model directory. If None, will try to use default model.
        """
        self.model_path = model_path
        self.model = None
        
        if VOSK_AVAILABLE:
            try:
                if model_path and os.path.exists(model_path):
                    self.model = vosk.Model(model_path)
                    logger.info(f"Vosk model loaded from: {model_path}")
                else:
                    # Try to find a default model
                    default_paths = [
                        "vosk-model-en-us-0.22",
                        "vosk-model-small-en-us-0.15",
                        os.path.expanduser("~/vosk-models/vosk-model-en-us-0.22")
                    ]
                    
                    for path in default_paths:
                        if os.path.exists(path):
                            self.model = vosk.Model(path)
                            self.model_path = path
                            logger.info(f"Vosk model loaded from: {path}")
                            break
                    
                    if not self.model:
                        logger.warning("No Vosk model found. Download from: https://alphacephei.com/vosk/models")
                        
            except Exception as e:
                logger.error(f"Failed to initialize Vosk: {e}")
                self.model = None
    
    def is_available(self) -> bool:
        """Check if Vosk is available."""
        return VOSK_AVAILABLE and self.model is not None
    
    async def transcribe_audio(self, audio_data: bytes, filename: str = "audio.wav") -> Dict[str, Any]:
        """Transcribe audio using Vosk offline recognition."""
        if not self.is_available():
            raise Exception("Vosk not available or model not loaded")
        
        try:
            # Create temporary file and convert to proper format
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_path = temp_file.name
            
            try:
                start_time = datetime.now()
                
                # Load and resample audio for Vosk (requires 16kHz mono)
                audio, sr_orig = librosa.load(temp_path, sr=16000, mono=True)
                
                # Convert to bytes
                audio_bytes = (audio * 32767).astype(np.int16).tobytes()
                
                # Create recognizer
                rec = vosk.KaldiRecognizer(self.model, 16000)
                
                # Process audio in chunks
                chunk_size = 4000
                results = []
                
                for i in range(0, len(audio_bytes), chunk_size):
                    chunk = audio_bytes[i:i + chunk_size]
                    if rec.AcceptWaveform(chunk):
                        result = json.loads(rec.Result())
                        if result.get('text'):
                            results.append(result['text'])
                
                # Get final result
                final_result = json.loads(rec.FinalResult())
                if final_result.get('text'):
                    results.append(final_result['text'])
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                # Combine all text results
                full_text = ' '.join(results).strip()
                
                if full_text:
                    return {
                        'success': True,
                        'transcription': full_text,
                        'confidence': 0.75,  # Vosk doesn't provide confidence scores
                        'processing_time': processing_time,
                        'service': 'vosk_offline',
                        'language': 'en'
                    }
                else:
                    return {
                        'success': False,
                        'error': 'No speech detected in audio',
                        'processing_time': processing_time,
                        'service': 'vosk_offline'
                    }
                    
            finally:
                # Clean up temporary file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    
        except Exception as e:
            logger.error(f"Vosk transcription error: {e}")
            return {
                'success': False,
                'error': f'Vosk transcription failed: {str(e)}',
                'service': 'vosk_offline'
            }

class STTService:
    """Main Speech-to-Text service with FREE and OPEN SOURCE models."""
    
    def __init__(self, 
                 whisper_model: str = "base",
                 vosk_model_path: Optional[str] = None,
                 enable_google_speech: bool = True):
        """
        Initialize STT service with free alternatives.
        
        Args:
            whisper_model: Whisper model size (tiny, base, small, medium, large)
            vosk_model_path: Path to Vosk model directory (optional)
            enable_google_speech: Whether to enable Google Speech Recognition
        """
        
        self.audio_processor = AudioProcessor()
        
        # Initialize FREE STT services
        self.local_whisper = None
        self.google_speech = None
        self.vosk_stt = None
        
        # Initialize Local Whisper (primary - best quality)
        if WHISPER_LOCAL_AVAILABLE:
            self.local_whisper = LocalWhisperSTT(whisper_model)
        
        # Initialize Google Speech Recognition (secondary - requires internet)
        if enable_google_speech and SPEECH_RECOGNITION_AVAILABLE:
            self.google_speech = GoogleSpeechSTT()
        
        # Initialize Vosk (tertiary - fully offline)
        if VOSK_AVAILABLE:
            self.vosk_stt = VoskSTT(vosk_model_path)
        
        # Log available services
        available_services = []
        if self.local_whisper and self.local_whisper.is_available():
            available_services.append(f"Local Whisper ({whisper_model})")
        if self.google_speech and self.google_speech.is_available():
            available_services.append("Google Speech (Free)")
        if self.vosk_stt and self.vosk_stt.is_available():
            available_services.append("Vosk (Offline)")
        
        if available_services:
            logger.info(f"FREE STT Services initialized: {', '.join(available_services)}")
        else:
            logger.warning("No STT services available! Install dependencies: pip install openai-whisper SpeechRecognition")
    
    def get_available_services(self) -> Dict[str, bool]:
        """Get status of available STT services."""
        return {
            'local_whisper': self.local_whisper.is_available() if self.local_whisper else False,
            'google_speech': self.google_speech.is_available() if self.google_speech else False,
            'vosk_offline': self.vosk_stt.is_available() if self.vosk_stt else False
        }
    
    async def transcribe_audio_file(self, 
                                  file_data: bytes, 
                                  filename: str,
                                  preferred_service: Optional[str] = None) -> Dict[str, Any]:
        """
        Transcribe audio file with automatic fallback between FREE services.
        
        Args:
            file_data: Raw audio file bytes
            filename: Original filename for format detection
            preferred_service: 'whisper', 'google', or 'vosk' to prefer specific service
        
        Returns:
            Dict containing transcription result and metadata
        """
        try:
            # Validate audio file
            validation = self.audio_processor.validate_audio_file(file_data, filename)
            if not validation['valid']:
                return {
                    'success': False,
                    'error': f"Audio validation failed: {'; '.join(validation['errors'])}",
                    'validation_errors': validation['errors']
                }
            
            # Process audio to optimal format
            processed_audio = self.audio_processor.process_audio(file_data, filename)
            if not processed_audio:
                return {
                    'success': False,
                    'error': 'Audio processing failed'
                }
            
            # Determine service order based on preference
            services_to_try = []
            
            if preferred_service == 'whisper' and self.local_whisper and self.local_whisper.is_available():
                services_to_try.append(('whisper', self.local_whisper))
                if self.google_speech and self.google_speech.is_available():
                    services_to_try.append(('google', self.google_speech))
                if self.vosk_stt and self.vosk_stt.is_available():
                    services_to_try.append(('vosk', self.vosk_stt))
            elif preferred_service == 'google' and self.google_speech and self.google_speech.is_available():
                services_to_try.append(('google', self.google_speech))
                if self.local_whisper and self.local_whisper.is_available():
                    services_to_try.append(('whisper', self.local_whisper))
                if self.vosk_stt and self.vosk_stt.is_available():
                    services_to_try.append(('vosk', self.vosk_stt))
            elif preferred_service == 'vosk' and self.vosk_stt and self.vosk_stt.is_available():
                services_to_try.append(('vosk', self.vosk_stt))
                if self.local_whisper and self.local_whisper.is_available():
                    services_to_try.append(('whisper', self.local_whisper))
                if self.google_speech and self.google_speech.is_available():
                    services_to_try.append(('google', self.google_speech))
            else:
                # Default order: Whisper first (best quality), then Google, then Vosk
                if self.local_whisper and self.local_whisper.is_available():
                    services_to_try.append(('whisper', self.local_whisper))
                if self.google_speech and self.google_speech.is_available():
                    services_to_try.append(('google', self.google_speech))
                if self.vosk_stt and self.vosk_stt.is_available():
                    services_to_try.append(('vosk', self.vosk_stt))
            
            if not services_to_try:
                return {
                    'success': False,
                    'error': 'No STT services available. Install: pip install openai-whisper SpeechRecognition'
                }
            
            # Try transcription with fallback
            last_error = None
            for service_name, service in services_to_try:
                try:
                    logger.info(f"Attempting transcription with {service_name}")
                    
                    result = await service.transcribe_audio(processed_audio, filename)
                    
                    if result['success']:
                        result['file_info'] = {
                            'original_filename': filename,
                            'file_size': len(file_data),
                            'processed_size': len(processed_audio),
                            'format': validation['file_extension']
                        }
                        logger.info(f"Transcription successful with {service_name}: {len(result.get('transcription', ''))} characters")
                        return result
                    else:
                        last_error = result.get('error', 'Unknown error')
                        logger.warning(f"Transcription failed with {service_name}: {last_error}")
                        
                except Exception as e:
                    last_error = str(e)
                    logger.error(f"Error with {service_name} service: {e}")
                    continue
            
            # All services failed
            return {
                'success': False,
                'error': f'All STT services failed. Last error: {last_error}',
                'tried_services': [name for name, _ in services_to_try]
            }
            
        except Exception as e:
            logger.error(f"STT service error: {e}")
            return {
                'success': False,
                'error': f'STT service error: {str(e)}'
            }

# Configuration helper
def create_stt_service_from_env() -> STTService:
    """Create FREE STT service from environment variables (optional configuration)."""
    return STTService(
        whisper_model=os.getenv('WHISPER_MODEL', 'base'),  # tiny, base, small, medium, large
        vosk_model_path=os.getenv('VOSK_MODEL_PATH'),      # Optional: path to Vosk model
        enable_google_speech=os.getenv('ENABLE_GOOGLE_SPEECH', 'true').lower() == 'true'
    )
