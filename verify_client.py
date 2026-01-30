from utils.llm_client import LLMClient

# Use the IP user clearly wants to use
client = LLMClient(base_url="http://192.168.20.38:11434", model="deepseek-r1:8b")

print("Contacting model...")
response = client.chat([{"role": "user", "content": "Hello, say 'Connection Successful' if you can hear me."}])
print(f"Response: {response}")
