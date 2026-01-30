import requests
import json

base_url = "http://192.168.20.38:11434"

print("Checking /api/tags (Ollama native)...")
try:
    r = requests.get(f"{base_url}/api/tags", timeout=5)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        for model in data.get('models', []):
            print(f" - {model.get('name')}")
except Exception as e:
    print(f"Error: {e}")

print("\nChecking /v1/models (OpenAI compatible)...")
try:
    r = requests.get(f"{base_url}/v1/models", timeout=5)
    print(f"Status: {r.status_code}")
    if r.status_code == 200:
        data = r.json()
        for model in data.get('data', []):
            print(f" - {model.get('id')}")
except Exception as e:
    print(f"Error: {e}")
