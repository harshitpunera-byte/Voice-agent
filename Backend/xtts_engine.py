import os
import torch
import numpy as np
from TTS.api import TTS
import librosa
import io
import soundfile as sf

# --- FIX FOR TORCH SERIALIZATION ERROR ---
try:
    from TTS.tts.configs.xtts_config import XttsConfig
    from TTS.tts.models.xtts import XttsAudioConfig
    torch.serialization.add_safe_globals([XttsConfig, XttsAudioConfig])
    print("✓ Added XttsConfig and XttsAudioConfig to torch safe globals")
except ImportError:
    print("⚠ Could not import XttsConfig")
except Exception as e:
    print(f"⚠ Warning: Failed to add safe globals: {e}")


class XTTSEngine:
    """
    Coqui XTTS engine for real-time voice synthesis.
    Supports multilingual text-to-speech with voice cloning.
    """
    
    def __init__(
        self,
        speaker_wav_path: str,
        model_name: str = "tts_models/multilingual/multi-dataset/xtts_v2",
        device: str = "auto",
        target_sample_rate: int = 48000,
        temperature: float = 0.75,
        speed: float = 1.0
    ):
        """
        Initialize XTTS engine.
        
        Args:
            speaker_wav_path: Path to reference audio file for voice cloning
            model_name: XTTS model identifier
            device: "cuda", "cpu", or "auto"
            target_sample_rate: Output sample rate (48000 for WebRTC)
            temperature: Generation temperature (0.1-1.0, lower=stable, higher=expressive)
            speed: Speech speed multiplier
        """
        self.speaker_wav_path = speaker_wav_path
        self.target_sample_rate = target_sample_rate
        self.temperature = temperature
        self.speed = speed
        
        # Validate reference audio
        if not os.path.exists(speaker_wav_path):
            raise FileNotFoundError(f"Reference audio not found: {speaker_wav_path}")
        
        # Determine device
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        print(f"🎙️ Initializing XTTS on {self.device}...")
        
        # Load model
        try:
            self.tts = TTS(model_name).to(self.device)
            print(f"✓ XTTS model loaded successfully")
        except Exception as e:
            print(f"❌ Error loading XTTS model: {e}")
            raise
    
    def generate_audio(self, text: str, language: str = "en") -> np.ndarray:
        """
        Generate audio from text using XTTS.
        
        Args:
            text: Text to synthesize
            language: Language code (en, es, fr, de, it, pt, pl, tr, ru, nl, cs, ar, zh-cn, ja, hu, ko, hi)
        
        Returns:
            PCM audio as int16 numpy array at target_sample_rate
        """
        if not text.strip():
            # Return silence for empty text
            return np.zeros(int(0.1 * self.target_sample_rate), dtype=np.int16)
        
        try:
            # Generate audio to bytes buffer
            wav_buffer = io.BytesIO()
            
            # Use tts_to_file with BytesIO
            self.tts.tts_to_file(
                text=text,
                speaker_wav=self.speaker_wav_path,
                language=language,
                file_path=wav_buffer,
                temperature=self.temperature,
                speed=self.speed
            )
            
            # Read audio from buffer
            wav_buffer.seek(0)
            audio_data, sample_rate = sf.read(wav_buffer)
            
            # Convert to mono if stereo
            if len(audio_data.shape) > 1:
                audio_data = audio_data.mean(axis=1)
            
            # Resample to target sample rate if needed
            if sample_rate != self.target_sample_rate:
                audio_data = librosa.resample(
                    audio_data,
                    orig_sr=sample_rate,
                    target_sr=self.target_sample_rate
                )
            
            # Convert to int16 PCM
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            return audio_int16
            
        except Exception as e:
            print(f"❌ Error generating audio: {e}")
            # Return silence on error
            return np.zeros(int(0.5 * self.target_sample_rate), dtype=np.int16)
    
    def detect_language(self, text: str) -> str:
        """
        Simple language detection based on character sets.
        For production, consider using langdetect or similar library.
        
        Args:
            text: Input text
            
        Returns:
            Language code (defaults to 'en')
        """
        # Simple heuristic - can be improved with proper language detection
        if any('\u0900' <= c <= '\u097F' for c in text):  # Devanagari (Hindi)
            return 'hi'
        elif any('\u4e00' <= c <= '\u9fff' for c in text):  # Chinese
            return 'zh-cn'
        elif any('\u0600' <= c <= '\u06FF' for c in text):  # Arabic
            return 'ar'
        else:
            return 'en'  # Default to English
