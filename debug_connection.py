import requests

base_url = "http://192.168.20.38:11434"
endpoints = [
    "/",
    "/api/chat",
    "/api/generate",
    "/api/tags",
    "/v1/models",
    "/v1/chat/completions",
    "/docs"
]

print(f"Probing {base_url}...")

for ep in endpoints:
    url = f"{base_url}{ep}"
    try:
        # We use GET for some, POST for others might be needed but usually GET gives 405 Method Not Allowed if it exists, not 404.
        # But for documentation/root, GET is fine.
        response = requests.get(url, timeout=2)
        print(f"{ep}: {response.status_code}")
        if response.status_code == 200:
             print(f"   -> Content: {response.text[:100]}")
    except Exception as e:
        print(f"{ep}: Failed - {e}")
