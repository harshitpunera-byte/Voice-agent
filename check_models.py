from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"

try:
    with open(API_KEY_FILE, "r") as f:
        GEMINI_API_KEY = f.read().strip()
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    with open("models.txt", "w") as f:
        try:
            # The new SDK might use different methods, let's try the standard one or handle error
            models = client.models.list(config={"page_size": 100})
            for m in models:
                f.write(f"{m.name}\n")
                print(f"- {m.name}")
        except Exception as e:
            f.write(f"Error listing models: {e}\n")
            print(f"Error listing models: {e}")

except Exception as e:
    print(f"Setup error: {e}")
