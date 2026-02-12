from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"

try:
    with open(API_KEY_FILE, "r") as f:
        GEMINI_API_KEY = f.read().strip()
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    chat = client.chats.create(model="gemini-1.5-flash")
    
    print("Attributes in chat object:")
    for attr in dir(chat):
        if not attr.startswith("__"):
            print(f"- {attr}")
            
except Exception as e:
    print(f"Error: {e}")
