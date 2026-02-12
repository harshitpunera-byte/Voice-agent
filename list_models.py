from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
with open(API_KEY_FILE, "r") as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)
print("--- MODEL CAPABILITIES ---")
try:
    for m in client.models.list():
        # Check if generateContent is in supported_methods
        # In the new SDK, m.supported_methods is a list of methods
        print(f"NAME: {m.name}")
        print(f"METHODS: {m.supported_methods}")
except Exception as e:
    print(f"Error: {e}")
print("--- END ---")
