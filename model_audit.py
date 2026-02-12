from google import genai
import os
import json

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
with open(API_KEY_FILE, "r") as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

print("Listing all models and checking generation support...")
available_models = []
for m in client.models.list():
    try:
        # Check if we can actually use it for a simple prompt
        # We'll try a very small request
        client.models.generate_content(model=m.name, contents="hi", config={"max_output_tokens": 1})
        status = "✅ WORKS"
        available_models.append({"name": m.name, "status": "works"})
    except Exception as e:
        status = f"❌ ERROR: {str(e)[:100]}"
        available_models.append({"name": m.name, "status": "error", "error": str(e)})
    print(f"Model: {m.name} -> {status}")

with open("model_audit.json", "w") as f:
    json.dump(available_models, f, indent=2)
print("\nResults saved to model_audit.json")
