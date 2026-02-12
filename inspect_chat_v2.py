from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"

try:
    with open(API_KEY_FILE, "r") as f:
        GEMINI_API_KEY = f.read().strip()
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    chat = client.chats.create(model="gemini-1.5-flash")
    
    # Try common attribute names
    for name in ["history", "_history", "get_history", "curated_history", "_curated_history"]:
        try:
            val = getattr(chat, name)
            print(f"Attribute '{name}' exists and is a {type(val)}")
        except AttributeError:
            print(f"Attribute '{name}' does not exist")
            
except Exception as e:
    print(f"Error: {e}")
