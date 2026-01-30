"""
AI Ops Agent - ReAct-style autonomous executor

This module provides an agent that can execute system commands and tools
based on natural language requests from the user.
"""

import subprocess
import json
import re
import os
from typing import Callable, Dict, Any, List, Optional

from utils.llm_client import LLMClient
from utils.network_tools import basic_port_scan, ssh_exec


# ============================================================================
# TOOL DEFINITIONS
# ============================================================================

def tool_run_command(command: str, timeout: int = 60) -> Dict[str, Any]:
    """
    Execute a shell command and return the output.
    
    Args:
        command: The shell command to execute
        timeout: Maximum seconds to wait (default 60)
    
    Returns:
        Dict with 'success', 'stdout', 'stderr', 'return_code'
    """
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[:5000],  # Limit output size
            "stderr": result.stderr[:2000],
            "return_code": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "error": f"Command timed out after {timeout}s"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def tool_port_scan(target: str, ports: str = "common") -> Dict[str, Any]:
    """
    Scan ports on a target host.
    
    Args:
        target: IP address or hostname to scan
        ports: "common" for common ports, or "1-1024" range format
    
    Returns:
        Dict with scan results
    """
    try:
        results = basic_port_scan(target)
        return {
            "success": True,
            "target": target,
            "open_ports": results,
            "count": len(results)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def tool_ssh_command(host: str, username: str, password: str, command: str = "uname -a") -> Dict[str, Any]:
    """
    Execute a command on a remote host via SSH.
    
    Args:
        host: Remote host IP or hostname
        username: SSH username
        password: SSH password
        command: Command to execute
    
    Returns:
        Dict with command output
    """
    return ssh_exec(host, username, password, command)


def tool_read_file(filepath: str) -> Dict[str, Any]:
    """
    Read contents of a local file.
    
    Args:
        filepath: Path to the file to read
    
    Returns:
        Dict with file contents
    """
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read(50000)  # Limit to 50KB
        return {"success": True, "content": content, "path": filepath}
    except Exception as e:
        return {"success": False, "error": str(e)}


def tool_write_file(filepath: str, content: str) -> Dict[str, Any]:
    """
    Write content to a local file.
    
    Args:
        filepath: Path to the file to write
        content: Content to write
    
    Returns:
        Dict with status
    """
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"success": True, "message": f"Written {len(content)} bytes to {filepath}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ============================================================================
# TOOL REGISTRY
# ============================================================================

TOOLS = {
    "run_command": {
        "function": tool_run_command,
        "description": "Execute any shell command (nmap, curl, ping, cat, ls, etc.)",
        "parameters": {
            "command": "The shell command to execute (required)",
            "timeout": "Max seconds to wait, default 60 (optional)"
        }
    },
    "port_scan": {
        "function": tool_port_scan,
        "description": "Quick TCP port scan on a target host",
        "parameters": {
            "target": "IP address or hostname to scan (required)",
            "ports": "'common' or range like '1-1024' (optional)"
        }
    },
    "ssh_command": {
        "function": tool_ssh_command,
        "description": "Execute a command on a remote host via SSH",
        "parameters": {
            "host": "Remote host IP or hostname (required)",
            "username": "SSH username (required)",
            "password": "SSH password (required)",
            "command": "Command to execute, default 'uname -a' (optional)"
        }
    },
    "read_file": {
        "function": tool_read_file,
        "description": "Read contents of a local file",
        "parameters": {
            "filepath": "Path to the file to read (required)"
        }
    },
    "write_file": {
        "function": tool_write_file,
        "description": "Write content to a local file",
        "parameters": {
            "filepath": "Path to the file to write (required)",
            "content": "Content to write to the file (required)"
        }
    }
}


# ============================================================================
# AGENT SYSTEM PROMPT
# ============================================================================

def get_system_prompt() -> str:
    """Generate system prompt with available tools."""
    
    tools_desc = []
    for name, info in TOOLS.items():
        params = ", ".join([f"{k}: {v}" for k, v in info["parameters"].items()])
        tools_desc.append(f"- **{name}**: {info['description']}\n  Parameters: {params}")
    
    tools_text = "\n".join(tools_desc)
    
    return f"""You are an autonomous AI DevOps Agent. You can execute tools to help the user with system administration, security scanning, and DevOps tasks.

## Available Tools
{tools_text}

## How to Use Tools
When you need to use a tool, respond with a JSON block in this exact format:
```tool
{{"tool": "tool_name", "args": {{"param1": "value1", "param2": "value2"}}}}
```

## Rules
1. Think step-by-step about what you need to do
2. Use tools when you need to execute commands or interact with the system
3. After receiving tool results, analyze them and decide next steps
4. When you have completed the task or have the answer, respond normally WITHOUT a tool block
5. Be concise but informative in your responses
6. If a command fails, try to diagnose the issue and suggest alternatives

## Important
- You can chain multiple tool calls across turns
- Always explain what you're doing and why
- For security scans, always get explicit targets from the user
- Do NOT make up results - always use tools to get real data"""


# ============================================================================
# AGENT EXECUTOR
# ============================================================================

class Agent:
    """ReAct-style agent that can execute tools based on LLM decisions."""
    
    def __init__(self, llm_client: LLMClient, max_iterations: int = 5):
        self.llm = llm_client
        self.max_iterations = max_iterations
        self.tools = TOOLS
    
    def parse_tool_call(self, response: str) -> Optional[Dict[str, Any]]:
        """Extract tool call from LLM response if present."""
        
        # Look for ```tool ... ``` block
        pattern = r'```tool\s*\n?(.*?)\n?```'
        match = re.search(pattern, response, re.DOTALL)
        
        if match:
            try:
                return json.loads(match.group(1).strip())
            except json.JSONDecodeError:
                return None
        return None
    
    def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a tool with given arguments."""
        
        if tool_name not in self.tools:
            return {"error": f"Unknown tool: {tool_name}"}
        
        tool_func = self.tools[tool_name]["function"]
        
        try:
            return tool_func(**args)
        except TypeError as e:
            return {"error": f"Invalid arguments: {e}"}
        except Exception as e:
            return {"error": f"Tool execution failed: {e}"}
    
    def run(self, user_message: str, history: List[Dict[str, str]] = None, 
            step_callback: Callable[[str, str, Any], None] = None) -> str:
        """
        Run the agent loop.
        
        Args:
            user_message: The user's request
            history: Previous conversation history
            step_callback: Optional callback(step_type, description, data) for UI updates
        
        Returns:
            Final response string
        """
        
        messages = [{"role": "system", "content": get_system_prompt()}]
        
        if history:
            messages.extend(history)
        
        messages.append({"role": "user", "content": user_message})
        
        for iteration in range(self.max_iterations):
            # Get LLM response
            response = self.llm.chat(messages, temperature=0.3)
            
            if step_callback:
                step_callback("thinking", f"Agent response (iteration {iteration + 1})", response)
            
            # Check for tool call
            tool_call = self.parse_tool_call(response)
            
            if not tool_call:
                # No tool call - this is the final response
                return response
            
            # Execute the tool
            tool_name = tool_call.get("tool", "unknown")
            tool_args = tool_call.get("args", {})
            
            if step_callback:
                step_callback("tool_call", f"Executing: {tool_name}", tool_args)
            
            result = self.execute_tool(tool_name, tool_args)
            
            if step_callback:
                step_callback("tool_result", f"Result from {tool_name}", result)
            
            # Add assistant response and tool result to messages
            messages.append({"role": "assistant", "content": response})
            messages.append({
                "role": "user", 
                "content": f"Tool Result:\n```json\n{json.dumps(result, indent=2)}\n```\n\nAnalyze this result and continue with the task. If complete, provide your final answer."
            })
        
        return "Agent reached maximum iterations. Here's what was accomplished:\n\n" + response
