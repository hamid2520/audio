# 🎙️ Real-Time AI Voice Chat

Have a natural, spoken conversation with an AI! This project lets you chat with a Large Language Model (LLM) using just your voice, receiving spoken responses in near real-time. Think of it as your own digital conversation partner.

## ✨ Features

- **🎙️ Capture**: Your voice is captured by your browser
- **➡️ Stream**: Audio chunks are whisked away via WebSockets to a Python backend
- **✍️ Transcribe**: RealtimeSTT rapidly converts your speech to text
- **🤔 Think**: The text is sent to Google Gemini AI for processing
- **🗣️ Synthesize**: The AI's text response is turned back into speech using RealtimeTTS
- **⬅️ Return**: The generated audio is streamed back to your browser for playback
- **🔄 Interrupt**: Jump in anytime! The system handles interruptions gracefully

### Key Capabilities

- **Fluid Conversation**: Speak and listen, just like a real chat
- **Real-Time Feedback**: See partial transcriptions and AI responses as they happen
- **Low Latency Focus**: Optimized architecture using audio chunk streaming
- **Smart Turn-Taking**: Dynamic silence detection adapts to the conversation pace
- **Flexible AI Brains**: Pluggable LLM backends (Gemini via llm_module.py)
- **Customizable Voices**: Choose from different Text-to-Speech engines (Kokoro, Coqui, Orpheus via audio_module.py)
- **Web Interface**: Clean and simple UI using Vanilla JS and the Web Audio API
- **Dockerized Deployment**: Recommended setup using Docker Compose for easier dependency management

## 🛠️ Tech Stack

### Backend
- **Python < 3.13**: Core runtime
- **FastAPI**: Web framework with WebSocket support
- **RealtimeSTT**: Speech-to-Text processing
- **RealtimeTTS**: Text-to-Speech synthesis
- **Google Gemini**: Large Language Model for conversations
- **transformers**: Turn detection and tokenization
- **torch/torchaudio**: ML framework for audio processing

### Frontend
- **HTML/CSS/JavaScript**: Vanilla JS implementation
- **Web Audio API**: Real-time audio capture and playback
- **AudioWorklets**: Modern audio processing
- **WebSockets**: Real-time communication

### Infrastructure
- **Docker & Docker Compose**: Containerized deployment
- **Audio Processing**: numpy, scipy for signal processing

## 🚀 Quick Start

### Prerequisites

- Python 3.11 or 3.12 (avoid 3.13 due to some dependencies)
- Docker and Docker Compose (recommended)
- Google Gemini API key
- Microphone-enabled device
- Modern web browser with WebRTC support

### Option 1: Docker Setup (Recommended)

1. **Clone and setup**:
   ```bash
   git clone <your-repo-url>
   cd vocie2
   ```

2. **Configure environment**:
   ```bash
   cp env.example .env
   # Edit .env and add your Google API key
   nano .env
   ```

3. **Build and run**:
   ```bash
   docker-compose up --build
   ```

4. **Access the application**:
   Open http://localhost:8000 in your browser

### Option 2: Local Development Setup

1. **Clone repository**:
   ```bash
   git clone <your-repo-url>
   cd vocie2
   ```

2. **Create virtual environment**:
   ```bash
   python3.11 -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**:
   ```bash
   cp env.example .env
   # Edit .env and add your Google API key
   ```

5. **Run the application**:
   ```bash
   python main.py
   ```

6. **Access the application**:
   Open http://localhost:8000 in your browser

## 🔧 Configuration

### Environment Variables

Edit your `.env` file to customize the application:

```bash
# API Keys
GOOGLE_API_KEY=your_google_gemini_api_key_here

# Server Configuration
HOST=localhost
PORT=8000

# Audio Configuration
SAMPLE_RATE=16000
CHUNK_SIZE=1024
CHANNELS=1

# STT Configuration
STT_MODEL=openai/whisper-tiny
STT_LANGUAGE=en

# TTS Configuration
TTS_ENGINE=kokoro  # Options: kokoro, coqui, orpheus
TTS_VOICE=default

# Turn Detection
SILENCE_THRESHOLD=0.01
SILENCE_DURATION=1.0
DYNAMIC_THRESHOLD=true

# LLM Configuration
LLM_MODEL=gemini-pro
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=1000

# Debug
DEBUG=false
LOG_LEVEL=INFO
```

### Getting Google Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create a new API key
3. Copy the key to your `.env` file

## 📖 Usage

### Starting a Conversation

1. **Open the web interface** at http://localhost:8000
2. **Grant microphone permissions** when prompted
3. **Click "Start Conversation"** to begin
4. **Speak naturally** - the system will detect when you start and stop talking
5. **Listen to the AI response** - audio will play automatically

### Controls

- **Start Conversation**: Begin voice chat session
- **Stop**: End the current session
- **Interrupt AI**: Cut off AI speech and take control
- **Clear History**: Reset conversation context

### Keyboard Shortcuts

- **Ctrl/Cmd + Space**: Interrupt AI or start conversation
- **Ctrl/Cmd + Enter**: Stop/start conversation

### Settings

Adjust the following in the web interface:

- **Voice Sensitivity**: How sensitive the system is to your voice
- **Silence Duration**: How long to wait before processing your speech
- **Auto-scroll**: Whether to automatically scroll the transcript

## 🏗️ Architecture

### High-Level Flow

```
Browser Microphone → Web Audio API → WebSocket → FastAPI Backend
                                                       ↓
Audio Processing ← RealtimeTTS ← Google Gemini ← RealtimeSTT
       ↓
WebSocket → Browser → Audio Playback
```

### Core Components

1. **`main.py`**: FastAPI server with WebSocket endpoints
2. **`modules/audio_module.py`**: STT/TTS processing
3. **`modules/llm_module.py`**: Google Gemini integration
4. **`modules/turndetect.py`**: Speech detection and turn management
5. **`modules/connection_manager.py`**: WebSocket connection handling
6. **`static/`**: Frontend web application

### Audio Pipeline

1. **Capture**: Browser captures microphone audio
2. **Stream**: Audio chunks sent via WebSocket
3. **Detect**: Turn detection determines speech boundaries
4. **Transcribe**: RealtimeSTT converts speech to text
5. **Process**: Google Gemini generates response
6. **Synthesize**: RealtimeTTS converts text to speech
7. **Stream back**: Audio chunks returned to browser
8. **Play**: Browser plays synthesized speech

## 🔍 Troubleshooting

### Common Issues

**Microphone not working**:
- Grant microphone permissions in browser
- Check if microphone is working in other applications
- Try refreshing the page

**WebSocket connection fails**:
- Check if the server is running
- Verify firewall settings
- Try accessing via http://localhost:8000/health

**Audio quality issues**:
- Adjust voice sensitivity in settings
- Check microphone quality
- Ensure stable internet connection

**API errors**:
- Verify Google API key is correct
- Check API quotas and billing
- Review server logs for detailed errors

### Development Debugging

1. **Enable debug mode**:
   ```bash
   DEBUG=true
   LOG_LEVEL=DEBUG
   ```

2. **Check server logs**:
   ```bash
   docker-compose logs -f vocie2-backend
   ```

3. **Browser console**: Open developer tools to see client-side logs

## 🚧 Development

### Project Structure

```
vocie2/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration management
├── requirements.txt        # Python dependencies
├── Dockerfile             # Container definition
├── docker-compose.yml     # Multi-container setup
├── env.example            # Environment variables template
├── modules/               # Core processing modules
│   ├── __init__.py
│   ├── audio_module.py    # STT/TTS processing
│   ├── llm_module.py      # LLM integration
│   ├── turndetect.py      # Speech detection
│   └── connection_manager.py  # WebSocket management
└── static/                # Frontend web application
    ├── index.html         # Main web interface
    ├── style.css          # UI styling
    ├── app.js             # Main application logic
    ├── audio-processor.js # Audio handling
    └── audio-worklet.js   # AudioWorklet processor
```

### Adding New Features

1. **New TTS engines**: Extend `audio_module.py`
2. **Different LLMs**: Modify `llm_module.py`
3. **UI improvements**: Update files in `static/`
4. **New audio processing**: Enhance `turndetect.py`

### Testing

```bash
# Run health check
curl http://localhost:8000/health

# Test WebSocket connection
# Use browser developer tools or WebSocket testing tools
```

## 📋 Requirements

### System Requirements

- **Memory**: Minimum 2GB RAM, 4GB recommended
- **CPU**: Multi-core processor recommended
- **Storage**: 500MB for Docker images and dependencies
- **Network**: Stable internet for API calls

### Browser Compatibility

- **Chrome/Chromium**: Full support
- **Firefox**: Full support
- **Safari**: Limited support (WebRTC issues)
- **Edge**: Full support

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is open source. See LICENSE file for details.

## 🙏 Acknowledgments

- **RealtimeSTT**: Real-time speech recognition
- **RealtimeTTS**: Real-time text-to-speech
- **Google Gemini**: Conversational AI
- **FastAPI**: Modern web framework
- **Web Audio API**: Browser audio processing

## 📞 Support

For issues and questions:

1. Check the troubleshooting section
2. Search existing GitHub issues
3. Create a new issue with detailed information
4. Include logs and system information

---

**Enjoy your AI voice conversations! 🎙️✨**
