from google import genai
import os

API_KEY_FILE = r"c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt"
with open(API_KEY_FILE, "r") as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

test_models = [
    "gemini-1.5-flash",
    "gemini-1.5-flash-latest",
    "gemini-2.0-flash-exp",
    "gemini-1.5-flash-8b",
]

for m_name in test_models:
    try:
        print(f"Testing {m_name}...")
        client.models.generate_content(model=m_name, contents="hi")
        print(f"SUCCESS: {m_name}")
    except Exception as e:
        err_str = str(e)
        if "404" in err_str:
            print(f"FAIL: {m_name} (404)")
        elif "429" in err_str:
            print(f"QUOTA: {m_name} (429)")
        else:
            print(f"ERROR: {m_name} -> {err_str[:100]}")
