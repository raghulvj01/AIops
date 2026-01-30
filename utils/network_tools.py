import socket
import time

def basic_port_scan(target, start_port=1, end_port=1024, progress_callback=None):
    """
    A simple Python-based TCP connect scanner.
    
    Args:
        target (str): IP or domain to scan.
        start_port (int): Start of port range.
        end_port (int): End of port range.
        progress_callback (func): Optional callback(current, total, text) for UI updates.
        
    Returns:
        list: List of dicts with 'port', 'proto', 'banner'.
    """
    open_ports = []
    
    # Common ports to scan if range is default, to speed things up
    common_ports = [21, 22, 23, 25, 53, 80, 110, 135, 139, 443, 445, 1433, 3306, 3389, 5432, 5678, 6379, 8080, 8443, 11434]
    ports_to_scan = sorted(list(set(common_ports + list(range(start_port, min(end_port, 100)))))) # Scan common + first 100
    
    total_ports = len(ports_to_scan)
    
    for i, port in enumerate(ports_to_scan):
        status_msg = f"Scanning {target}:{port}..."
        if progress_callback:
            progress_callback(i + 1, total_ports, status_msg)
        
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.5)
        result = sock.connect_ex((target, port))
        if result == 0:
            # Try to grab a banner
            banner = "Unknown"
            try:
                sock.send(b'HEAD / HTTP/1.0\r\n\r\n')
                banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            except:
                pass
            
            open_ports.append({
                "port": port,
                "proto": "tcp",
                "banner": banner[:100] # Limit banner length
            })
        sock.close()
        
        
    return open_ports

def ssh_exec(host, username, password, command="uname -a"):
    """
    Connects to a host via SSH and executes a command.
    """
    import paramiko
    
    result = {"success": False, "output": "", "error": ""}
    
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        client.connect(host, username=username, password=password, timeout=5)
        
        stdin, stdout, stderr = client.exec_command(command)
        out = stdout.read().decode().strip()
        err = stderr.read().decode().strip()
        
        result["success"] = True
        result["output"] = out
        result["error"] = err
        
        client.close()
        
    except Exception as e:
        result["error"] = str(e)
        
    return result
