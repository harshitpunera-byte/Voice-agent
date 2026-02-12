from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"

try:
    with open(API_KEY_FILE, "r") as f:
        GEMINI_API_KEY = f.read().strip()
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    chat = client.chats.create(model="gemini-1.5-flash")
    chat.send_message("Hello")
    
    history = chat._history
    print(f"History type: {type(history)}")
    if len(history) > 0:
        first = history[0]
        print(f"First element type: {type(first)}")
        print(f"Has role: {hasattr(first, 'role')}")
        print(f"Has parts: {hasattr(first, 'parts')}")
            
except Exception as e:
    print(f"Error: {e}")
