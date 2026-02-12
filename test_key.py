from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
with open(API_KEY_FILE, "r") as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

print("--- DIAGNOSTIC START ---")
try:
    models = list(client.models.list())
    print(f"Total models found: {len(models)}")
    
    # Try one simple generation with the first likely model
    target = None
    for m in models:
        if "gemini-1.5-flash" in m.name:
            target = m.name
            break
    
    if target:
        print(f"Trying target: {target}")
        try:
            res = client.models.generate_content(model=target, contents="hi")
            print(f"SUCCESS with {target}")
        except Exception as e:
            print(f"ERROR with {target}: {e}")
    else:
        print("No gemini-1.5-flash found in list.")
        if models:
            print(f"First available model: {models[0].name}")

except Exception as e:
    print(f"CRITICAL ERROR: {e}")
print("--- DIAGNOSTIC END ---")
