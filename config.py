"""
Configuration management for Voice Chat AI
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # API Keys
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    
    # Server Configuration
    host: str = os.getenv("HOST", "localhost")
    port: int = int(os.getenv("PORT", "8000"))
    
    # Audio Configuration
    sample_rate: int = int(os.getenv("SAMPLE_RATE", "16000"))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "1024"))
    channels: int = int(os.getenv("CHANNELS", "1"))
    
    # STT Configuration
    stt_model: str = os.getenv("STT_MODEL", "openai/whisper-tiny")
    stt_language: str = os.getenv("STT_LANGUAGE", "en")
    
    # TTS Configuration
    tts_engine: str = os.getenv("TTS_ENGINE", "system")
    tts_voice: str = os.getenv("TTS_VOICE", "default")
    
    # Turn Detection
    silence_threshold: float = float(os.getenv("SILENCE_THRESHOLD", "0.01"))
    silence_duration: float = float(os.getenv("SILENCE_DURATION", "1.0"))
    dynamic_threshold: bool = os.getenv("DYNAMIC_THRESHOLD", "true").lower() == "true"
    
    # LLM Configuration
    llm_model: str = os.getenv("LLM_MODEL", "gemini-pro")
    llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "1000"))
    
    # Debug
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    class Config:
        env_file = ".env"

settings = Settings()
