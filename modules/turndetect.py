"""
Turn Detection Module
Handles speech detection and turn-taking in conversations
"""
import logging
import numpy as np
from typing import Optional, Tuple
import torch
import torchaudio
from collections import deque

logger = logging.getLogger(__name__)

class TurnDetector:
    """Detects when user is speaking and manages conversation turns"""
    
    def __init__(self, settings):
        self.settings = settings
        self.silence_threshold = settings.silence_threshold
        self.silence_duration = settings.silence_duration
        self.dynamic_threshold = settings.dynamic_threshold
        
        # Audio analysis parameters
        self.sample_rate = settings.sample_rate
        self.frame_size = 1024
        self.hop_size = 512
        
        # State tracking
        self.audio_buffer = deque(maxlen=100)  # Keep last 100 frames
        self.rms_history = deque(maxlen=50)    # RMS history for dynamic threshold
        self.speech_frames = 0
        self.silence_frames = 0
        self.is_speech_active = False
        
        # Dynamic threshold parameters
        self.base_threshold = self.silence_threshold
        self.adaptive_factor = 0.1
        self.min_threshold = 0.005
        self.max_threshold = 0.05
        
        logger.info("Turn detector initialized")
    
    def detect_speech(self, audio_data: bytes) -> bool:
        """
        Detect if speech is present in audio data
        Returns True if speech is detected, False otherwise
        """
        try:
            if len(audio_data) < 2:
                return False
            
            # Convert bytes to numpy array
            audio_array = self._bytes_to_array(audio_data)
            
            if len(audio_array) == 0:
                return False
            
            # Calculate audio features
            rms_energy = self._calculate_rms(audio_array)
            spectral_centroid = self._calculate_spectral_centroid(audio_array)
            zero_crossing_rate = self._calculate_zcr(audio_array)
            
            # Update RMS history for dynamic threshold
            self.rms_history.append(rms_energy)
            
            # Update dynamic threshold if enabled
            if self.dynamic_threshold:
                self._update_dynamic_threshold()
            
            # Speech detection logic
            is_speech = self._is_speech_frame(rms_energy, spectral_centroid, zero_crossing_rate)
            
            # Apply temporal smoothing
            is_speech_smoothed = self._apply_temporal_smoothing(is_speech)
            
            logger.debug(f"Speech detection - RMS: {rms_energy:.4f}, "
                        f"Threshold: {self.silence_threshold:.4f}, "
                        f"Speech: {is_speech_smoothed}")
            
            return is_speech_smoothed
            
        except Exception as e:
            logger.error(f"Error in speech detection: {str(e)}")
            return False
    
    def _bytes_to_array(self, audio_bytes: bytes) -> np.ndarray:
        """Convert audio bytes to numpy array"""
        try:
            # Assume 16-bit PCM audio
            audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
            
            # Convert to float32 and normalize
            audio_array = audio_array.astype(np.float32) / 32768.0
            
            return audio_array
            
        except Exception as e:
            logger.error(f"Error converting bytes to array: {str(e)}")
            return np.array([], dtype=np.float32)
    
    def _calculate_rms(self, audio_array: np.ndarray) -> float:
        """Calculate Root Mean Square (RMS) energy"""
        try:
            if len(audio_array) == 0:
                return 0.0
            
            # Calculate RMS
            rms = np.sqrt(np.mean(audio_array ** 2))
            return float(rms)
            
        except Exception as e:
            logger.error(f"Error calculating RMS: {str(e)}")
            return 0.0
    
    def _calculate_spectral_centroid(self, audio_array: np.ndarray) -> float:
        """Calculate spectral centroid"""
        try:
            if len(audio_array) < self.frame_size:
                return 0.0
            
            # Apply windowing
            windowed = audio_array[:self.frame_size] * np.hanning(self.frame_size)
            
            # Calculate FFT
            fft = np.fft.rfft(windowed)
            magnitude = np.abs(fft)
            
            # Calculate spectral centroid
            freqs = np.fft.rfftfreq(self.frame_size, 1.0 / self.sample_rate)
            
            if np.sum(magnitude) > 0:
                centroid = np.sum(freqs * magnitude) / np.sum(magnitude)
                return float(centroid)
            else:
                return 0.0
                
        except Exception as e:
            logger.error(f"Error calculating spectral centroid: {str(e)}")
            return 0.0
    
    def _calculate_zcr(self, audio_array: np.ndarray) -> float:
        """Calculate Zero Crossing Rate"""
        try:
            if len(audio_array) < 2:
                return 0.0
            
            # Calculate zero crossings
            zero_crossings = np.diff(np.signbit(audio_array))
            zcr = np.sum(zero_crossings) / len(audio_array)
            
            return float(zcr)
            
        except Exception as e:
            logger.error(f"Error calculating ZCR: {str(e)}")
            return 0.0
    
    def _is_speech_frame(self, rms_energy: float, spectral_centroid: float, zcr: float) -> bool:
        """Determine if current frame contains speech"""
        try:
            # Primary check: RMS energy above threshold
            energy_check = rms_energy > self.silence_threshold
            
            # Secondary checks for better accuracy
            # Speech typically has higher spectral centroid than silence
            spectral_check = spectral_centroid > 200  # Hz
            
            # Speech typically has moderate ZCR (not too low, not too high)
            zcr_check = 0.01 < zcr < 0.3
            
            # Combine checks (energy is primary, others are secondary)
            is_speech = energy_check and (spectral_check or zcr_check)
            
            return is_speech
            
        except Exception as e:
            logger.error(f"Error in speech frame detection: {str(e)}")
            return False
    
    def _apply_temporal_smoothing(self, is_speech: bool) -> bool:
        """Apply temporal smoothing to reduce false positives/negatives"""
        try:
            if is_speech:
                self.speech_frames += 1
                self.silence_frames = 0
            else:
                self.silence_frames += 1
                self.speech_frames = max(0, self.speech_frames - 1)
            
            # Hysteresis for state changes
            if not self.is_speech_active:
                # Need consecutive speech frames to start
                if self.speech_frames >= 3:
                    self.is_speech_active = True
                    return True
            else:
                # Need consecutive silence frames to stop
                silence_threshold_frames = int(self.silence_duration * self.sample_rate / self.frame_size)
                if self.silence_frames >= silence_threshold_frames:
                    self.is_speech_active = False
                    return False
                else:
                    return True
            
            return self.is_speech_active
            
        except Exception as e:
            logger.error(f"Error in temporal smoothing: {str(e)}")
            return is_speech
    
    def _update_dynamic_threshold(self):
        """Update threshold based on background noise level"""
        try:
            if len(self.rms_history) < 10:
                return
            
            # Calculate background noise level (lower percentile of RMS history)
            rms_array = np.array(self.rms_history)
            noise_floor = np.percentile(rms_array, 25)  # 25th percentile
            
            # Adaptive threshold: base threshold + noise floor
            new_threshold = self.base_threshold + (noise_floor * self.adaptive_factor)
            
            # Clamp to reasonable bounds
            new_threshold = max(self.min_threshold, min(self.max_threshold, new_threshold))
            
            # Smooth threshold changes
            alpha = 0.1  # Smoothing factor
            self.silence_threshold = (alpha * new_threshold + 
                                    (1 - alpha) * self.silence_threshold)
            
        except Exception as e:
            logger.error(f"Error updating dynamic threshold: {str(e)}")
    
    def reset_state(self):
        """Reset detector state"""
        try:
            self.speech_frames = 0
            self.silence_frames = 0
            self.is_speech_active = False
            self.audio_buffer.clear()
            self.rms_history.clear()
            
            logger.debug("Turn detector state reset")
            
        except Exception as e:
            logger.error(f"Error resetting turn detector state: {str(e)}")
    
    def get_current_state(self) -> dict:
        """Get current detector state for debugging"""
        return {
            "is_speech_active": self.is_speech_active,
            "speech_frames": self.speech_frames,
            "silence_frames": self.silence_frames,
            "current_threshold": self.silence_threshold,
            "base_threshold": self.base_threshold,
            "rms_history_size": len(self.rms_history)
        }
    
    def set_threshold(self, threshold: float):
        """Manually set silence threshold"""
        try:
            self.silence_threshold = max(self.min_threshold, 
                                       min(self.max_threshold, threshold))
            self.base_threshold = self.silence_threshold
            
            logger.info(f"Silence threshold set to: {self.silence_threshold}")
            
        except Exception as e:
            logger.error(f"Error setting threshold: {str(e)}")
    
    def set_silence_duration(self, duration: float):
        """Set silence duration for turn detection"""
        try:
            self.silence_duration = max(0.1, min(5.0, duration))
            logger.info(f"Silence duration set to: {self.silence_duration}s")
            
        except Exception as e:
            logger.error(f"Error setting silence duration: {str(e)}")
