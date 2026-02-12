from google import genai
import os

with open(r'c:\Users\DELL\Desktop\testing.py\keys\gemini_api_key.txt', 'r') as f:
    api_key = f.read().strip()

client = genai.Client(api_key=api_key)

test_models = [
    'gemini-1.5-flash',
    'gemini-1.5-flash-latest',
    'gemini-flash-latest',
    'gemini-2.0-flash-exp',
    'gemini-2.5-flash',
    'gemini-1.5-flash-8b',
    'gemini-1.5-flash-8b-latest'
]

results_file = "audit_results.txt"
with open(results_file, "w") as out:
    out.write("Starting Model Audit...\n")
    for m_name in test_models:
        try:
            m = client.models.get(model=m_name)
            out.write(f"FOUND: {m_name} (DisplayName: {m.display_name})\n")
            try:
                client.models.generate_content(model=m_name, contents="hi")
                out.write(f"  - SUCCESS: Model is functional and has quota.\n")
            except Exception as e:
                out.write(f"  - ERROR: {e}\n")
        except:
            pass
    out.write("Audit Complete.\n")

print(f"Audit saved to {results_file}")
