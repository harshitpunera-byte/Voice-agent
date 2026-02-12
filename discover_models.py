from google import genai
import os
import json

with open(r'c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt', 'r') as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

try:
    models = []
    for m in client.models.list():
        if 'flash' in m.name.lower():
            models.append({
                'name': m.name,
                'displayName': m.display_name,
                'supportedMethods': m.supported_methods
            })
    
    with open('discovered_models.json', 'w', encoding='utf-8') as f:
        json.dump(models, f, indent=2)
    print("Models saved to discovered_models.json")
except Exception as e:
    print(f"Error: {e}")
