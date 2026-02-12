from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
with open(API_KEY_FILE, "r") as f:
    key = f.read().strip()

client = genai.Client(api_key=key)
chat = client.chats.create(model="gemini-3-flash-preview")
# Send a test message
chat.send_message("Hello")
history = chat.get_history()
print("\nOutput of chat.get_history() after 1 message:")
for i, content in enumerate(history):
    print(f"Item {i}: role={content.role}")
    for p in content.parts:
        if hasattr(p, 'text'):
            print(f"  Part text: {p.text}")
        else:
            print(f"  Part keys: {dir(p)}")
