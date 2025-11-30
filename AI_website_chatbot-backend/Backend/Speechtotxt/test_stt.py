"""
Test script for the FREE Speech-to-Text service
Run this to verify your STT setup is working correctly.
"""

import asyncio
import os
import sys
import logging
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from stt_service import create_stt_service_from_env, STTService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_stt_service():
    """Test the STT service with different configurations."""
    
    print("🎤 Testing FREE Speech-to-Text Service")
    print("=" * 50)
    
    # Create STT service
    try:
        stt_service = create_stt_service_from_env()
        print("✅ STT Service created successfully")
    except Exception as e:
        print(f"❌ Failed to create STT service: {e}")
        return
    
    # Check available services
    available_services = stt_service.get_available_services()
    print(f"\n📊 Available Services:")
    
    for service_name, is_available in available_services.items():
        status = "✅ Available" if is_available else "❌ Not Available"
        print(f"  - {service_name}: {status}")
    
    if not any(available_services.values()):
        print("\n⚠️  No STT services available!")
        print("Install dependencies:")
        print("  pip install openai-whisper SpeechRecognition pydub")
        return
    
    # Test with a sample audio file (if you have one)
    sample_audio_path = "sample_audio.wav"
    
    if os.path.exists(sample_audio_path):
        print(f"\n🎵 Testing with audio file: {sample_audio_path}")
        
        try:
            with open(sample_audio_path, 'rb') as f:
                audio_data = f.read()
            
            result = await stt_service.transcribe_audio_file(
                file_data=audio_data,
                filename=sample_audio_path
            )
            
            if result['success']:
                print(f"✅ Transcription successful!")
                print(f"   Service: {result.get('service', 'Unknown')}")
                print(f"   Text: '{result['transcription']}'")
                print(f"   Confidence: {result.get('confidence', 'N/A')}")
                print(f"   Processing time: {result.get('processing_time', 'N/A')}s")
            else:
                print(f"❌ Transcription failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"❌ Error testing audio file: {e}")
    else:
        print(f"\n💡 No sample audio file found at: {sample_audio_path}")
        print("   Create a short WAV file to test transcription")
    
    # Test service preferences
    print(f"\n🔄 Testing Service Preferences:")
    
    test_services = ['whisper', 'google', 'vosk']
    for preferred in test_services:
        if available_services.get(f'{preferred}_speech' if preferred == 'google' else 
                                 f'{preferred}_offline' if preferred == 'vosk' else 
                                 f'local_{preferred}', False):
            print(f"  ✅ {preferred.title()} service can be preferred")
        else:
            print(f"  ❌ {preferred.title()} service not available")
    
    print(f"\n📋 Configuration Tips:")
    print(f"  - Set WHISPER_MODEL=tiny for faster processing")
    print(f"  - Set WHISPER_MODEL=base for balanced quality (default)")
    print(f"  - Set WHISPER_MODEL=small for better accuracy")
    print(f"  - Download Vosk model for offline support")
    print(f"  - Google Speech requires internet connection")
    
    print(f"\n🎉 STT Service Test Complete!")

def test_individual_services():
    """Test individual STT services."""
    
    print("\n🔍 Testing Individual Services:")
    print("-" * 30)
    
    # Test Local Whisper
    try:
        from stt_service import LocalWhisperSTT, WHISPER_LOCAL_AVAILABLE
        
        if WHISPER_LOCAL_AVAILABLE:
            print("🤖 Testing Local Whisper...")
            whisper_stt = LocalWhisperSTT("tiny")  # Use tiny model for faster testing
            
            if whisper_stt.is_available():
                print("  ✅ Local Whisper initialized successfully")
                print(f"  📦 Model: {whisper_stt.model_name}")
            else:
                print("  ❌ Local Whisper failed to initialize")
        else:
            print("  ❌ Local Whisper not available - install: pip install openai-whisper")
            
    except Exception as e:
        print(f"  ❌ Local Whisper error: {e}")
    
    # Test Google Speech
    try:
        from stt_service import GoogleSpeechSTT, SPEECH_RECOGNITION_AVAILABLE
        
        if SPEECH_RECOGNITION_AVAILABLE:
            print("\n🌐 Testing Google Speech...")
            google_stt = GoogleSpeechSTT()
            
            if google_stt.is_available():
                print("  ✅ Google Speech initialized successfully")
            else:
                print("  ❌ Google Speech failed to initialize")
        else:
            print("  ❌ Google Speech not available - install: pip install SpeechRecognition")
            
    except Exception as e:
        print(f"  ❌ Google Speech error: {e}")
    
    # Test Vosk
    try:
        from stt_service import VoskSTT, VOSK_AVAILABLE
        
        if VOSK_AVAILABLE:
            print("\n🔇 Testing Vosk (Offline)...")
            vosk_stt = VoskSTT()
            
            if vosk_stt.is_available():
                print("  ✅ Vosk initialized successfully")
                print(f"  📦 Model path: {vosk_stt.model_path}")
            else:
                print("  ❌ Vosk model not found")
                print("  💡 Download from: https://alphacephei.com/vosk/models")
        else:
            print("  ❌ Vosk not available - install: pip install vosk")
            
    except Exception as e:
        print(f"  ❌ Vosk error: {e}")

if __name__ == "__main__":
    print("🚀 Starting STT Service Tests...")
    
    # Test individual services first
    test_individual_services()
    
    # Test integrated service
    asyncio.run(test_stt_service())
    
    print("\n" + "=" * 50)
    print("📖 For more information, see: Backend/Speechtotxt/README.md")
    print("🌐 API Documentation: http://localhost:8000/docs (when server is running)")
