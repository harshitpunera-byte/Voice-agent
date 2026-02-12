import os
import asyncio
import io
import wave
import numpy as np
import torch
import soundfile as sf
import websockets
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google import genai
import whisper
import sys


# Add current directory (Backend) to path to import edge_tts_engine
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import edge_tts_engine

import json
import re

# --- Configuration ---
API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
SPEAKER_WAV = r"c:\Users\DELL\Desktop\testing.py\Backend\modi1.wav" # Keep just in case, though inactive
HISTORY_FILE = "chat_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading chat history: {e}")
            return []
    return []

def save_history(history):
    if history is None:
        return
    try:
        # Convert Pydantic models to dicts for JSON serialization
        # The new Google GenAI SDK uses Pydantic objects for History
        serialized_history = []
        for content in history:
            serialized_history.append({
                "role": content.role,
                "parts": [{"text": p.text} for p in content.parts if p.text]
            })
        
        with open(HISTORY_FILE, "w") as f:
            json.dump(serialized_history, f, indent=2)
    except Exception as e:
        print(f"Error saving chat history: {e}")


# Read API Key
try:
    with open(API_KEY_FILE, "r") as f:
        GEMINI_API_KEY = f.read().strip()
except FileNotFoundError:
    print(f"Error: API key file not found at {API_KEY_FILE}")
    GEMINI_API_KEY = None

# Initialize FastAPI
app = FastAPI()

from fastapi.responses import HTMLResponse

@app.get("/")
async def get():
    # Assuming the command is run from the project root
    with open("frontend/index.html", "r") as f:
        html_content = f.read()
    return HTMLResponse(content=html_content, status_code=200)

# --- Initialize Models ---

# 1. Gemini (LLM)
client = None
if GEMINI_API_KEY:
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        print("✓ Gemini Client Initialized")
    except Exception as e:
        print(f"Error initializing Gemini: {e}")
else:
    print("Warning: Gemini API Key missing.")

# 2. Whisper (STT)
try:
    print("Loading Whisper model (base.en)...")
    stt_model = whisper.load_model("base.en")
    print("✓ Whisper model loaded")
except Exception as e:
    print(f"Error loading Whisper: {e}")
    stt_model = None

# 3. Chatterbox (TTS)
# The model is lazy-loaded in chatterbox_engine.py when first used

# --- WebSocket Endpoint ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("WebSocket connected")
    
    # Start with a fresh history for each new session
    initial_history = [] 
    
    # Send empty history to client so UI resets on refresh
    await websocket.send_text(json.dumps({
        "type": "history", 
        "data": initial_history
    }))

    # Attempt to create chat session with the user's preferred model
    # Swapped: gemini-1.5-flash has a much higher quota (1,500 RPD) than the preview (20 RPD)
    primary_model = "gemini-1.5-flash"
    fallback_model = "gemini-3-flash-preview"
    
    try:
        chat_session = client.chats.create(
            model=fallback_model, 
            config={
                "system_instruction": "You are a helpful and very concise voice assistant. Always keep your responses short, brief, and to the point. Avoid long explanations."
            },
            history=initial_history
        )
        print(f"✓ Chat session started with {primary_model}")
    except Exception as e:
        print(f"Warning: Primary model {primary_model} failed ({e}). Falling back to {fallback_model}...")
        try:
            chat_session = client.chats.create(
                model=fallback_model,
                config={
                    "system_instruction": "You are a helpful and very concise voice assistant. Always keep your responses short, brief, and to the point. Avoid long explanations."
                },
                history=initial_history
            )
            print(f"✓ Fallback successful with {fallback_model}")
        except Exception as e2:
            print(f"Fatal: Fallback also failed: {e2}")
            await websocket.send_text(json.dumps({"type": "error", "message": "API Error: No working models found."}))
            return
    
    # Track active streaming tasks to allow interruption
    active_tasks = []

    try:
        while True:
            # Receive generic message to handle both Text and Bytes
            message = await websocket.receive()
            
            # --- Interruption Logic ---
            if "text" in message:
                try:
                    data = json.loads(message["text"])
                    if data.get("type") == "interrupt":
                        print("Interruption received. Stopping current AI tasks...")
                        for task in active_tasks:
                            if not task.done():
                                task.cancel()
                        active_tasks = []
                        continue
                except:
                    pass

            user_text = ""
            
            if "text" in message and message["text"]:
                user_text = message["text"]
                print(f"Received text: {user_text}")
            
            elif "bytes" in message and message["bytes"]:
                audio_bytes = message["bytes"]
                print(f"Received audio bytes: {len(audio_bytes)}")
                
                if not stt_model:
                    print("STT model not available.")
                    continue
 

                # Save/Process Audio for Whisper
                temp_filename = "temp_input.wav"
                with open(temp_filename, "wb") as f:
                    f.write(audio_bytes)

                try:
                    start_transcribe = asyncio.get_event_loop().time()
                    print("Transcribing...")
                    result = stt_model.transcribe(temp_filename)
                    user_text = result["text"].strip()
                    end_transcribe = asyncio.get_event_loop().time()
                    
                    print(f"User said: {user_text}")
                    print(f"Transcription duration: {end_transcribe - start_transcribe:.2f}s")
                    
                    # Send transcription back to UI for display
                    await websocket.send_text(json.dumps({"type": "transcription", "text": user_text}))
                except Exception as e:
                    print(f"Transcription error: {e}")
                finally:
                    if os.path.exists(temp_filename):
                        os.remove(temp_filename)
            
            if not user_text:
                print("STT Status: No speech detected (Audio too short or quiet).")
                continue

            # --- Ghost Response Filter ---
            # Whisper sometimes hallucinates common words for background noise/silence
            hallucinations = ["released.", "goodbye.", "thank you.", "subtitles by", "thanks for watching."]
            if user_text.lower() in hallucinations:
                print(f"STT Filter: Ignored possible hallucination: '{user_text}'")
                continue

            if not client:
                print("Gemini client not available.")
                continue


            # Cancel previous tasks if a new query comes in (implicit interruption)
            for task in active_tasks:
                if not task.done():
                    task.cancel()
            active_tasks = []

            # --- Streaming Pipeline (Greedy Buffering for Continuous Speech) ---
            print(f"User: {user_text}")
            start_time = asyncio.get_event_loop().time()
            first_chunk_sent = False
            
            # Queue to store sentences for TTS processing
            tts_queue = asyncio.Queue()
            
            async def gemini_producer():
                """Consumes Gemini stream and puts segments into the queue with high continuity."""
                buffer = ""
                try:
                    response_stream = chat_session.send_message_stream(user_text)
                    content_received = False
                    for chunk in response_stream:
                        if chunk.text:
                            buffer += chunk.text
                            content_received = True
                        
                        # GREEDY BUFFERING logic remains...
                        words_in_buffer = buffer.split()
                        if len(words_in_buffer) >= 15:
                            # Only split on significant punctuation to keep the flow natural.
                            segments = re.split(r'(?<=[.?!])\s+|(?<=\n)', buffer)
                            if len(segments) > 1:
                                for seg in segments[:-1]:
                                    seg = seg.strip()
                                    if seg:
                                        await tts_queue.put(seg)
                                buffer = segments[-1]
                        
                        # Max segment length (30 words) for long technical answers.
                        if len(words_in_buffer) > 30:
                            await tts_queue.put(" ".join(words_in_buffer[:-1]))
                            buffer = words_in_buffer[-1]

                    if not content_received:
                        print("Gemini Status: Empty response received (Potential safety filter block).")
                    
                    # Send whatever is left as the final chunk.
                    if buffer.strip():
                        await tts_queue.put(buffer.strip())
                except asyncio.CancelledError:
                    print("Gemini producer cancelled.")
                    raise
                except Exception as e:
                    error_msg = str(e)
                    print(f"Producer error: {error_msg}")
                    if "429" in error_msg:
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "message": "Quota exceeded. Please try again in 1 minute."
                        }))
                finally:
                    await tts_queue.put(None)

            async def tts_consumer():
                """Processes segments in real-time, streaming audio chunks to client."""
                nonlocal first_chunk_sent
                try:
                    while True:
                        segment = await tts_queue.get()
                        if segment is None: break
                        
                        # Send text caption
                        await websocket.send_text(json.dumps({"type": "caption", "text": segment}))
                        
                        # Stream audio chunks for this segment
                        chunk_count = 0
                        async for audio_chunk in edge_tts_engine.text_to_speech_stream(segment):
                            if not first_chunk_sent:
                                latency = asyncio.get_event_loop().time() - start_time
                                print(f"TTFA (Time to First Audio): {latency:.3f}s")
                                first_chunk_sent = True
                            await websocket.send_bytes(audio_chunk)
                            chunk_count += 1
                        
                        if chunk_count == 0:
                            print(f"TTS Status: No audio generated for segment: '{segment}'")
                        
                        tts_queue.task_done()
                except asyncio.CancelledError:
                    # Silent suppression of cancellation noise
                    raise
                except Exception as e:
                    print(f"Consumer error: {e}")
                finally:
                    # Clean up completed tasks from the list
                    active_tasks[:] = [t for t in active_tasks if not t.done()]
                    
                    # Accessing history safely
                    history_to_save = []
                    try:
                        # In the new Google GenAI SDK, history is accessed via the .history property
                        if hasattr(chat_session, "history") and chat_session.history:
                            history_to_save = chat_session.history
                        elif hasattr(chat_session, "_history") and chat_session._history:
                            history_to_save = chat_session._history
                    except Exception as he:
                        print(f"History access error: {he}")

                    if history_to_save:
                        save_history(history_to_save)
                        print("Session saved.")

            async def run_pipeline():
                try:
                    await asyncio.gather(gemini_producer(), tts_consumer())
                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"Pipeline error: {e}")
                finally:
                    # Clean up completed tasks from the list
                    active_tasks[:] = [t for t in active_tasks if not t.done()]

            # Start the new pipeline as a background task
            pipeline_task = asyncio.create_task(run_pipeline())
            active_tasks.append(pipeline_task)

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        # Final cleanup: cancel all pending tasks
        for task in active_tasks:
            if not task.done():
                task.cancel()
        active_tasks = []


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
