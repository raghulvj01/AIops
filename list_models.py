import requests
import json

base_url = "http://192.168.20.38:11434/v1/models"

try:
    response = requests.get(base_url, timeout=5)
    if response.status_code == 200:
        models = response.json()
        print(json.dumps(models, indent=2))
    else:
        print(f"Error: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Failed: {e}")
