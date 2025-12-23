"""
Tool execution wrapper for NetRunner
Provides unified interface for running security tools
"""

import asyncio
import subprocess
import logging
import shlex
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from pathlib import Path
import json
import tempfile

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    """Result from tool execution"""
    success: bool
    output: str
    error: Optional[str] = None
    return_code: int = 0
    execution_time: float = 0.0


class ToolExecutor:
    """Executes security tools with proper error handling"""
    
    def __init__(self, timeout: int = 300):
        self.timeout = timeout
        self.logger = logging.getLogger("tool.executor")
        
        # Common tool paths - adjust based on your system
        self.tool_paths = {
            "nmap": "nmap",
            "masscan": "masscan",
            "sqlmap": "sqlmap",
            "gobuster": "gobuster",
            "nikto": "nikto",
            "dirb": "dirb",
            "hydra": "hydra",
            "john": "john",
            "hashcat": "hashcat",
            "nslookup": "nslookup",
            "dig": "dig",
            "whois": "whois",
            "curl": "curl",
            "wget": "wget"
        }
    
    async def execute(self, tool: str, args: List[str], input_data: Optional[str] = None) -> ToolResult:
        """Execute a tool with given arguments"""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Check if tool exists
            if not await self._tool_exists(tool):
                return ToolResult(
                    success=False,
                    error=f"Tool not found: {tool}",
                    return_code=127
                )
            
            # Build command
            cmd = [self.tool_paths.get(tool, tool)] + args
            
            self.logger.info(f"Executing: {' '.join(cmd)}")
            
            # Execute tool
            result = await self._run_command(cmd, input_data)
            
            # Calculate execution time
            execution_time = asyncio.get_event_loop().time() - start_time
            result.execution_time = execution_time
            
            self.logger.info(f"Tool completed in {execution_time:.2f}s")
            return result
            
        except asyncio.TimeoutError:
            self.logger.error(f"Tool execution timed out: {tool}")
            return ToolResult(
                success=False,
                error=f"Command timed out after {self.timeout}s",
                return_code=-1,
                execution_time=self.timeout
            )
            
        except Exception as e:
            self.logger.error(f"Tool execution failed: {tool} - {str(e)}")
            execution_time = asyncio.get_event_loop().time() - start_time
            
            return ToolResult(
                success=False,
                error=str(e),
                return_code=-1,
                execution_time=execution_time
            )
    
    async def _run_command(self, cmd: List[str], input_data: Optional[str] = None) -> ToolResult:
        """Run command with timeout and input handling"""
        try:
            # Create subprocess
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                stdin=asyncio.subprocess.PIPE if input_data else None
            )
            
            # Prepare input
            input_bytes = input_data.encode() if input_data else None
            
            # Run with timeout
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(input=input_bytes),
                    timeout=self.timeout
                )
                
                # Decode output
                output = stdout.decode('utf-8', errors='ignore') if stdout else ""
                error = stderr.decode('utf-8', errors='ignore') if stderr else ""
                
                return ToolResult(
                    success=process.returncode == 0,
                    output=output,
                    error=error if error else None,
                    return_code=process.returncode or 0
                )
                
            except asyncio.TimeoutError:
                # Kill process on timeout
                try:
                    process.kill()
                    await process.wait()
                except:
                    pass
                
                raise asyncio.TimeoutError()
                
        except FileNotFoundError:
            return ToolResult(
                success=False,
                error=f"Command not found: {cmd[0]}",
                return_code=127
            )
        
        except Exception as e:
            return ToolResult(
                success=False,
                error=f"Process execution failed: {str(e)}",
                return_code=-1
            )
    
    async def _tool_exists(self, tool: str) -> bool:
        """Check if a tool is available on the system"""
        try:
            result = await self._run_command(["which", tool])
            return result.success
        except:
            return False
    
    def get_available_tools(self) -> List[str]:
        """Get list of available tools"""
        available = []
        for tool in self.tool_paths.keys():
            # This is synchronous for simplicity
            # In production, you might want to cache this
            try:
                result = asyncio.run(self._tool_exists(tool))
                if result:
                    available.append(tool)
            except:
                pass
        
        return available
    
    async def nmap_scan(self, target: str, ports: str = "1-1000", args: Optional[List[str]] = None) -> ToolResult:
        """Run nmap scan"""
        if args is None:
            args = ["-sS", "-T4", "-p", ports, target]
        
        return await self.execute("nmap", args)
    
    async def sqlmap_test(self, url: str, args: Optional[List[str]] = None) -> ToolResult:
        """Run sqlmap test"""
        if args is None:
            args = ["--url", url, "--batch", "--random-agent"]
        
        return await self.execute("sqlmap", args)
    
    async def gobuster_scan(self, url: str, wordlist: str, args: Optional[List[str]] = None) -> ToolResult:
        """Run gobuster directory scan"""
        if args is None:
            args = ["dir", "-u", url, "-w", wordlist, "-q"]
        
        return await self.execute("gobuster", args)
    
    async def dns_lookup(self, domain: str, record_type: str = "A") -> ToolResult:
        """Perform DNS lookup"""
        args = [domain, record_type]
        return await self.execute("nslookup", args)
    
    async def whois_lookup(self, domain: str) -> ToolResult:
        """Perform WHOIS lookup"""
        return await self.execute("whois", [domain])
    
    def parse_nmap_output(self, output: str) -> Dict[str, Any]:
        """Parse nmap output into structured data"""
        parsed = {
            "target": "",
            "ports": [],
            "services": []
        }
        
        lines = output.split('\n')
        current_target = None
        
        for line in lines:
            line = line.strip()
            
            # Extract target
            if "Nmap scan report for" in line:
                current_target = line.split("for")[-1].strip()
                parsed["target"] = current_target
            
            # Extract port information
            elif "/tcp" in line or "/udp" in line:
                parts = line.split()
                if len(parts) >= 3:
                    port_info = parts[0]
                    port, protocol = port_info.split("/")
                    state = parts[1]
                    service = " ".join(parts[2:]) if len(parts) > 2 else "unknown"
                    
                    parsed["ports"].append({
                        "port": int(port),
                        "protocol": protocol,
                        "state": state,
                        "service": service
                    })
                    
                    parsed["services"].append({
                        "port": int(port),
                        "service": service,
                        "protocol": protocol
                    })
        
        return parsed
    
    def parse_sqlmap_output(self, output: str) -> Dict[str, Any]:
        """Parse sqlmap output into structured data"""
        parsed = {
            "vulnerabilities": [],
            "databases": [],
            "tables": [],
            "injection_type": None
        }
        
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if "Parameter:" in line and "is vulnerable" in line:
                param = line.split("Parameter:")[1].split()[0]
                parsed["vulnerabilities"].append({
                    "parameter": param,
                    "type": "sql_injection"
                })
            
            elif "available databases" in line.lower():
                # Extract database names
                pass
            
            elif "injection type:" in line.lower():
                inj_type = line.split("injection type:")[1].strip()
                parsed["injection_type"] = inj_type
        
        return parsed


class ToolConfig:
    """Configuration for tool execution"""
    
    def __init__(self, 
                 timeout: int = 300,
                 max_output_size: int = 10 * 1024 * 1024,  # 10MB
                 working_dir: Optional[str] = None,
                 env_vars: Optional[Dict[str, str]] = None):
        self.timeout = timeout
        self.max_output_size = max_output_size
        self.working_dir = working_dir
        self.env_vars = env_vars or {}


# Convenience functions for common operations
async def quick_port_scan(target: str, ports: str = "1-1000") -> Dict[str, Any]:
    """Quick port scan with sensible defaults"""
    executor = ToolExecutor()
    result = await executor.nmap_scan(target, ports)
    
    if result.success:
        return executor.parse_nmap_output(result.output)
    else:
        return {"error": result.error, "target": target}


async def quick_web_test(url: str) -> Dict[str, Any]:
    """Quick web application test"""
    executor = ToolExecutor()
    
    # Run basic tests
    results = {}
    
    # Check if URL is accessible
    curl_result = await executor.execute("curl", ["-I", url])
    results["accessibility"] = curl_result.success
    
    # DNS lookup
    domain = url.replace("http://", "").replace("https://", "").split("/")[0]
    dns_result = await executor.dns_lookup(domain)
    results["dns"] = dns_result.success
    
    return results