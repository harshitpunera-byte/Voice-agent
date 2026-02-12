import torch
import torchaudio
import os
import numpy as np
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

# PyTorch 2.6 security & device fix: Monkey-patch torch.load
original_torch_load = torch.load
def patched_torch_load(*args, **kwargs):
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False
    if not torch.cuda.is_available() and 'map_location' not in kwargs:
        kwargs['map_location'] = 'cpu'
    return original_torch_load(*args, **kwargs)
torch.load = patched_torch_load

# Use GPU if available, else CPU
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# Singleton model instance
_model = None

def get_model():
    global _model
    if _model is None:
        print(f"Loading Multilingual Chatterbox model on {DEVICE}...")
        _model = ChatterboxMultilingualTTS.from_pretrained(DEVICE)
    return _model

def text_to_speech(
    text: str,
    speaker_wav: str,
    output_path: str = None,
    language: str = "en",
    exaggeration: float = 0.5,
    cfg_weight: float = 0.5,
    temperature: float = 0.8,
    return_audio: bool = False
):
    """
    Converts text to speech using Multilingual Chatterbox TTS with voice cloning.
    If return_audio is True, returns (wav, sample_rate).
    Otherwise, saves to output_path and returns path.
    """
    model = get_model()
    
    # Generate audio with language_id
    wav = model.generate(
        text=text,
        language_id=language,
        audio_prompt_path=speaker_wav,
        exaggeration=exaggeration,
        cfg_weight=cfg_weight,
        temperature=temperature
    )

    # wav is typically (1, sequence_length) or (sequence_length,)
    if wav.dim() == 1:
        wav = wav.unsqueeze(0)

    if return_audio:
        # Convert to numpy and return (samples,)
        return wav.squeeze().cpu().numpy(), model.sr

    if output_path is None:
        output_path = "output_audio/temp_response.wav"

    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Save the audio using torchaudio
    torchaudio.save(output_path, wav.cpu(), model.sr)


    return output_path

if __name__ == "__main__":
    text = "Hello, this is a test of the Chatterbox Text to Speech engine."
    # Use an absolute path or relative path to a known wav file
    # Assuming 'Backend/modi1.wav' exists based on previous list_dir
    speaker_wav = os.path.join(os.path.dirname(__file__), "Backend", "modi1.wav")
    
    if not os.path.exists(speaker_wav):
        print(f"Error: Reference audio file not found at {speaker_wav}")
    else:
        output = text_to_speech(text, speaker_wav=speaker_wav)
        print(f"Generated audio saved to: {output}")
