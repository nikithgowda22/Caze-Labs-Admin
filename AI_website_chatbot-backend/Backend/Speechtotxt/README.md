# Free Speech-to-Text (STT) Service

This module provides **FREE and OPEN SOURCE** speech-to-text capabilities for the Caze Labs AI Chatbot, replacing paid services with free alternatives.

## 🎯 Available Services

### 1. **Local Whisper** (Primary - Best Quality)
- **What**: OpenAI's open-source Whisper model running locally
- **Cost**: Completely FREE
- **Quality**: Excellent accuracy
- **Internet**: Not required after model download
- **Models**: 
  - `tiny` (~39MB) - Fastest, basic accuracy
  - `base` (~74MB) - **DEFAULT** - Good balance
  - `small` (~244MB) - Better accuracy
  - `medium` (~769MB) - High accuracy
  - `large` (~1550MB) - Highest accuracy

### 2. **Google Speech Recognition** (Secondary - Free Tier)
- **What**: Google's free speech recognition API
- **Cost**: FREE (with usage limits)
- **Quality**: Good accuracy
- **Internet**: Required
- **Limits**: ~50 requests per day (generous for most use cases)

### 3. **Vosk** (Tertiary - Fully Offline)
- **What**: Offline speech recognition
- **Cost**: Completely FREE
- **Quality**: Good accuracy
- **Internet**: Not required after model download
- **Models**: Download from https://alphacephei.com/vosk/models

## 🚀 Quick Setup

### 1. Install Dependencies
```bash
pip install openai-whisper SpeechRecognition pydub librosa soundfile torch torchaudio
```

### 2. Optional: Install Vosk (for offline support)
```bash
pip install vosk
# Download a model (example):
wget https://alphacephei.com/vosk/models/vosk-model-en-us-0.22.zip
unzip vosk-model-en-us-0.22.zip
```

### 3. Configuration (Optional)
Set environment variables to customize behavior:

```bash
# Whisper model size (tiny, base, small, medium, large)
export WHISPER_MODEL=base

# Vosk model path (if you downloaded one)
export VOSK_MODEL_PATH=/path/to/vosk-model-en-us-0.22

# Enable/disable Google Speech Recognition
export ENABLE_GOOGLE_SPEECH=true
```

## 📡 API Endpoints

### 1. **Check STT Status**
```http
GET /api/stt/status
```

**Response:**
```json
{
  "local_whisper_available": true,
  "google_speech_available": true,
  "vosk_offline_available": false,
  "supported_formats": [".wav", ".mp3", ".m4a", ".ogg", ".flac", ".webm"],
  "max_file_size_mb": 25.0,
  "target_sample_rate": 16000,
  "whisper_model": "base"
}
```

### 2. **Transcribe Audio File**
```http
POST /api/stt/transcribe
Content-Type: multipart/form-data

audio_file: [audio file]
preferred_service: "whisper" | "google" | "vosk" (optional)
```

**Response:**
```json
{
  "success": true,
  "transcription": "Hello, this is a test message.",
  "confidence": 0.85,
  "processing_time": 2.3,
  "service_used": "local_whisper_base",
  "language": "en",
  "file_info": {
    "original_filename": "test.wav",
    "file_size": 156789,
    "processed_size": 128000,
    "format": ".wav"
  }
}
```

### 3. **Voice Chat (STT + Chat)**
```http
POST /api/stt/chat
Content-Type: multipart/form-data

audio_file: [audio file]
session_id: "optional_session_id" (optional)
user_id: "optional_user_id" (optional)
preferred_stt_service: "whisper" | "google" | "vosk" (optional)
```

**Response:**
```json
{
  "success": true,
  "transcription": "What are your services?",
  "chat_response": "We offer AI development, web development, and consulting services...",
  "session_id": "stt_session_20231108_143022",
  "conversation_type": "company_info",
  "confidence": 0.85,
  "sources": {...},
  "suggested_actions": [...],
  "stt_processing_time": 1.2,
  "chat_processing_time": 0.8,
  "total_processing_time": 2.0,
  "service_used": "local_whisper_base"
}
```

## 🎵 Supported Audio Formats

- **WAV** (recommended for best quality)
- **MP3** 
- **M4A**
- **OGG**
- **FLAC**
- **WebM**

**Maximum file size**: 25MB

## 🔧 Service Priority & Fallback

The system automatically tries services in this order:

1. **Preferred service** (if specified and available)
2. **Local Whisper** (best quality, no internet needed)
3. **Google Speech** (good quality, requires internet)
4. **Vosk** (offline backup, requires model download)

## 💡 Usage Examples

### Python Client Example
```python
import requests

# Transcribe audio file
with open('audio.wav', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/stt/transcribe',
        files={'audio_file': f},
        data={'preferred_service': 'whisper'}
    )
    
result = response.json()
print(f"Transcription: {result['transcription']}")

# Voice chat
with open('voice_message.wav', 'rb') as f:
    response = requests.post(
        'http://localhost:8000/api/stt/chat',
        files={'audio_file': f},
        data={'session_id': 'my_session_123'}
    )
    
result = response.json()
print(f"You said: {result['transcription']}")
print(f"AI replied: {result['chat_response']}")
```

### JavaScript/Frontend Example
```javascript
// Record and transcribe audio
const formData = new FormData();
formData.append('audio_file', audioBlob, 'recording.wav');
formData.append('preferred_service', 'whisper');

fetch('/api/stt/transcribe', {
    method: 'POST',
    body: formData
})
.then(response => response.json())
.then(data => {
    console.log('Transcription:', data.transcription);
});
```

## 🔍 Troubleshooting

### Common Issues

1. **"No STT services available"**
   - Install dependencies: `pip install openai-whisper SpeechRecognition`
   - Wait for Whisper model to download on first use

2. **Slow transcription**
   - Use smaller Whisper model: `export WHISPER_MODEL=tiny`
   - Ensure you have sufficient RAM/CPU

3. **Google Speech errors**
   - Check internet connection
   - You may have hit the free tier limit (try again tomorrow)

4. **Audio format issues**
   - Convert to WAV format for best compatibility
   - Ensure file is under 25MB

### Performance Tips

- **Fastest**: Use `tiny` Whisper model
- **Best Quality**: Use `base` or `small` Whisper model  
- **Offline Only**: Use Whisper + Vosk (disable Google)
- **Lowest Resource**: Use Google Speech only

## 🆓 Cost Comparison

| Service | Cost | Quality | Internet | Setup |
|---------|------|---------|----------|-------|
| **Local Whisper** | FREE | ⭐⭐⭐⭐⭐ | No* | Easy |
| **Google Speech** | FREE† | ⭐⭐⭐⭐ | Yes | Easy |
| **Vosk** | FREE | ⭐⭐⭐ | No* | Medium |
| Azure Speech | $1/hour | ⭐⭐⭐⭐⭐ | Yes | Hard |
| OpenAI Whisper API | $0.006/min | ⭐⭐⭐⭐⭐ | Yes | Hard |

*No internet needed after initial model download  
†Free tier with daily limits

## 🎉 Benefits

✅ **Completely FREE** - No API keys or subscriptions needed  
✅ **High Quality** - Whisper provides excellent accuracy  
✅ **Privacy Friendly** - Audio processed locally (Whisper/Vosk)  
✅ **Offline Capable** - Works without internet (Whisper/Vosk)  
✅ **Easy Setup** - Just install Python packages  
✅ **Multiple Fallbacks** - Automatic service switching  
✅ **Production Ready** - Handles errors gracefully  

This free STT solution provides enterprise-quality speech recognition without any costs or external dependencies!
