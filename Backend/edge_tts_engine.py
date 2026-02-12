import edge_tts
import io
import asyncio
import numpy as np

# Valid voices: en-US-ChristopherNeural, en-IN-PrabhatNeural, en-GB-RyanNeural, etc.
VOICE = "en-US-ChristopherNeural" 

async def text_to_speech_stream(text: str):
    """
    Generates speech using Edge TTS and yields audio bytes in real-time.
    """
    communicate = edge_tts.Communicate(text, VOICE)
    
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            yield chunk["data"]
