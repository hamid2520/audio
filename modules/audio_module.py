"""
Audio Processing Module
Handles Speech-to-Text (STT) and Text-to-Speech (TTS) operations
"""
import asyncio
import logging
import io
import wave
import numpy as np
from typing import AsyncGenerator, Optional
from RealtimeSTT import AudioToTextRecorder
from RealtimeTTS import TextToAudioStream, SystemEngine

# Try to import CoquiEngine, but don't fail if not available
try:
    from RealtimeTTS import CoquiEngine
    COQUI_AVAILABLE = True
except ImportError:
    COQUI_AVAILABLE = False
    CoquiEngine = None
import torch
import torchaudio

logger = logging.getLogger(__name__)

class AudioProcessor:
    """Handles all audio processing operations"""
    
    def __init__(self, settings):
        self.settings = settings
        self.stt_recorder = None
        self.tts_stream = None
        self.tts_engine = None
        self.playback_active = False
        
    async def initialize(self):
        """Initialize STT and TTS components"""
        try:
            logger.info("Initializing audio processor...")
            
            # Initialize STT
            await self._initialize_stt()
            
            # Initialize TTS
            await self._initialize_tts()
            
            logger.info("Audio processor initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize audio processor: {str(e)}")
            raise
    
    async def _initialize_stt(self):
        """Initialize Speech-to-Text"""
        try:
            logger.info("Initializing STT...")
            
            # Configure STT recorder
            self.stt_recorder = AudioToTextRecorder(
                model=self.settings.stt_model,
                language=self.settings.stt_language,
                spinner=False,
                use_microphone=False,  # We'll feed audio data manually
                level=logging.WARNING  # Reduce STT logging
            )
            
            logger.info("STT initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize STT: {str(e)}")
            raise
    
    async def _initialize_tts(self):
        """Initialize Text-to-Speech"""
        try:
            logger.info(f"Initializing TTS with engine: {self.settings.tts_engine}")
            
            # Choose TTS engine
            if self.settings.tts_engine.lower() == "coqui" and COQUI_AVAILABLE:
                self.tts_engine = CoquiEngine(
                    voice=self.settings.tts_voice,
                    speed=1.0,
                    level=logging.WARNING
                )
                logger.info("Using Coqui TTS engine")
            elif self.settings.tts_engine.lower() == "system":
                self.tts_engine = SystemEngine(
                    voice=self.settings.tts_voice,
                    rate=200,
                    level=logging.WARNING
                )
                logger.info("Using System TTS engine")
            else:
                # Default to system engine
                if self.settings.tts_engine.lower() == "coqui" and not COQUI_AVAILABLE:
                    logger.warning("Coqui TTS requested but not available, falling back to System TTS")
                self.tts_engine = SystemEngine(
                    voice=self.settings.tts_voice,
                    rate=200,
                    level=logging.WARNING
                )
                logger.info("Using System TTS engine (default/fallback)")
            
            # Initialize TTS stream
            self.tts_stream = TextToAudioStream(
                engine=self.tts_engine,
                level=logging.WARNING
            )
            
            logger.info("TTS initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS: {str(e)}")
            # Use a fallback engine
            logger.info("Falling back to system TTS engine...")
            try:
                self.tts_engine = SystemEngine(level=logging.WARNING)
                self.tts_stream = TextToAudioStream(
                    engine=self.tts_engine,
                    level=logging.WARNING
                )
                logger.info("Fallback TTS engine initialized")
            except Exception as fallback_error:
                logger.error(f"Fallback TTS engine also failed: {str(fallback_error)}")
                raise
    
    def _bytes_to_audio_array(self, audio_bytes: bytes) -> np.ndarray:
        """Convert bytes to numpy audio array"""
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
            
            # Convert to float32 and normalize
            audio_array = audio_array.astype(np.float32) / 32768.0
            
            return audio_array
            
        except Exception as e:
            logger.error(f"Error converting bytes to audio array: {str(e)}")
            return np.array([], dtype=np.float32)
    
    def _prepare_audio_for_stt(self, audio_bytes: bytes) -> bytes:
        """Prepare audio data for STT processing"""
        try:
            # Convert to proper format if needed
            audio_array = self._bytes_to_audio_array(audio_bytes)
            
            # Resample if necessary
            if len(audio_array) > 0:
                # Convert back to 16-bit PCM for STT
                audio_int16 = (audio_array * 32767).astype(np.int16)
                return audio_int16.tobytes()
            
            return audio_bytes
            
        except Exception as e:
            logger.error(f"Error preparing audio for STT: {str(e)}")
            return audio_bytes
    
    async def transcribe_partial(self, audio_bytes: bytes) -> Optional[str]:
        """Transcribe partial audio for real-time feedback"""
        try:
            if not self.stt_recorder or len(audio_bytes) < 1024:
                return None
            
            # Prepare audio data
            prepared_audio = self._prepare_audio_for_stt(audio_bytes)
            
            # Use STT for partial transcription (non-blocking)
            # Note: This is a simplified implementation
            # RealtimeSTT might need specific integration for partial results
            
            return None  # Placeholder - implement based on RealtimeSTT capabilities
            
        except Exception as e:
            logger.error(f"Error in partial transcription: {str(e)}")
            return None
    
    async def transcribe_complete(self, audio_bytes: bytes) -> Optional[str]:
        """Transcribe complete audio utterance"""
        try:
            if not self.stt_recorder or len(audio_bytes) < 1024:
                return None
            
            logger.debug(f"Transcribing audio chunk of {len(audio_bytes)} bytes")
            
            # Prepare audio data
            prepared_audio = self._prepare_audio_for_stt(audio_bytes)
            
            # Create a temporary WAV file in memory
            wav_buffer = io.BytesIO()
            with wave.open(wav_buffer, 'wb') as wav_file:
                wav_file.setnchannels(self.settings.channels)
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(self.settings.sample_rate)
                wav_file.writeframes(prepared_audio)
            
            wav_buffer.seek(0)
            
            # Use STT recorder
            # Note: This is a simplified approach - RealtimeSTT might need different integration
            try:
                # For now, return a placeholder
                # Implement actual STT integration based on RealtimeSTT documentation
                transcript = "Test transcription"  # Placeholder
                
                logger.debug(f"Transcription result: {transcript}")
                return transcript if transcript and transcript.strip() else None
                
            except Exception as stt_error:
                logger.error(f"STT processing error: {str(stt_error)}")
                return None
            
        except Exception as e:
            logger.error(f"Error in complete transcription: {str(e)}")
            return None
    
    async def text_to_speech_stream(self, text: str) -> AsyncGenerator[bytes, None]:
        """Convert text to speech and yield audio chunks"""
        try:
            if not self.tts_stream or not text.strip():
                return
            
            logger.debug(f"Converting text to speech: {text[:50]}...")
            
            self.playback_active = True
            
            try:
                # Feed text to TTS stream
                self.tts_stream.feed(text)
                
                # Stream audio chunks
                for chunk in self.tts_stream.play_async():
                    if not self.playback_active:
                        break
                    
                    # Convert chunk to bytes if necessary
                    if isinstance(chunk, np.ndarray):
                        # Convert float32 to int16
                        chunk_int16 = (chunk * 32767).astype(np.int16)
                        chunk_bytes = chunk_int16.tobytes()
                    else:
                        chunk_bytes = chunk
                    
                    yield chunk_bytes
                    
                    # Small delay to prevent overwhelming the client
                    await asyncio.sleep(0.01)
                
            except Exception as tts_error:
                logger.error(f"TTS streaming error: {str(tts_error)}")
            
            finally:
                self.playback_active = False
            
        except Exception as e:
            logger.error(f"Error in text to speech stream: {str(e)}")
            self.playback_active = False
    
    async def stop_playback(self):
        """Stop current audio playback"""
        try:
            self.playback_active = False
            if self.tts_stream:
                self.tts_stream.stop()
            logger.debug("Audio playback stopped")
        except Exception as e:
            logger.error(f"Error stopping playback: {str(e)}")
    
    async def cleanup(self):
        """Clean up audio processor resources"""
        try:
            logger.info("Cleaning up audio processor...")
            
            # Stop any active playback
            await self.stop_playback()
            
            # Clean up STT
            if self.stt_recorder:
                try:
                    self.stt_recorder.shutdown()
                except:
                    pass
            
            # Clean up TTS
            if self.tts_stream:
                try:
                    self.tts_stream.stop()
                except:
                    pass
            
            logger.info("Audio processor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during audio processor cleanup: {str(e)}")
    
    def is_playback_active(self) -> bool:
        """Check if audio playback is currently active"""
        return self.playback_active
