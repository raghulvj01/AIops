import requests
import json

class LLMClient:
    def __init__(self, base_url="http://192.168.20.38:11434", model="deepseek-r1:8b"):
        self.base_url = base_url.rstrip('/')
        self.model = model

    def chat(self, messages, temperature=0.7):
        """
        Sends a chat request. Tries Ollama native first, falls back to OpenAI-compatible /v1/chat/completions.
        """
        
        # 1. Try Ollama native endpoint
        ollama_url = f"{self.base_url}/api/chat"
        ollama_payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature
            }
        }
        
        try:
            # We use a short timeout for the first attempt if it's just a connection check, 
            # but here we actually want the response.
            response = requests.post(ollama_url, json=ollama_payload, timeout=120)
            
            # If 404, it might not be Ollama or api/chat is disabled.
            if response.status_code == 404:
                raise requests.exceptions.HTTPError("404 endpoint not found")
                
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "")
            
        except (requests.exceptions.RequestException, requests.exceptions.HTTPError) as e_ollama:
            # 2. If Ollama fails (esp 404), try OpenAI compatible endpoint
            openai_url = f"{self.base_url}/v1/chat/completions"
            openai_payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "temperature": temperature # OpenAI puts temperature at root
            }
            
            try:
                response = requests.post(openai_url, json=openai_payload, timeout=120)
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
            except Exception as e_openai:
                # If both fail, return a descriptive error
                return f"Error communicating with model.\n\nOllama ({ollama_url}): {e_ollama}\n\nOpenAI ({openai_url}): {e_openai}"

    def analyze_log(self, log_content):
        system_prompt = """You are an expert Generic Site Reliability Engineer (SRE) and AI Ops Assistant.
        Your task is to analyze the provided log entries.
        Identify the root cause of any errors.
        Suggest concrete steps to resolve the issue.
        Format your response in Markdown."""
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the log:\n\n{log_content}"}
        ]
        
        return self.chat(messages)

    def analyze_scan_results(self, scan_data):
        system_prompt = """You are Penligent-Lite, an expert Automated Penetration Tester and Security Analyst.
        Your task is to analyze the provided network scan results.
        
        For the verified open ports and services:
        1. Identify the service and potential version (if available).
        2. List the Top 3 most likely vulnerabilities or misconfigurations associated with this service.
        3. Provide a specific 'exploit_hint' or verification command (e.g., 'Check for default credentials', 'Run hydra against port 22').
        4. Recommend a remediation or hardening step.

        Format your response in Markdown with clear headings for each open port."""
        
        # Format scan data for the prompt
        scan_summary = f"Target: {scan_data.get('target', 'Unknown')}\n"
        scan_summary += "Open Ports:\n"
        for port_info in scan_data.get('open_ports', []):
            scan_summary += f"- Port {port_info['port']} ({port_info['proto']}): Service detection result: {port_info.get('banner', 'Unknown')}\n"
            
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Analyze these scan results:\n\n{scan_summary}"}
        ]
        
        return self.chat(messages)
