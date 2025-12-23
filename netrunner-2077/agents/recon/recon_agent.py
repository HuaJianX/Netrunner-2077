"""
Reconnaissance agent for NetRunner
Handles network discovery and information gathering
"""

import asyncio
import logging
from typing import Dict, Any, List, Optional
from core.base_agent import BaseAgent, AgentResult
from core.tool_executor import ToolExecutor

logger = logging.getLogger(__name__)


class ReconAgent(BaseAgent):
    """Reconnaissance and information gathering agent"""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__("recon", config)
        self.tool_executor = ToolExecutor()
        self.logger = logging.getLogger("agent.recon")
    
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Perform reconnaissance based on task parameters"""
        task_type = task.get("type", "port_scan")
        target = task["target"]
        
        self.logger.info(f"Starting reconnaissance: {task_type} on {target}")
        
        try:
            if task_type == "port_scan":
                return await self._port_scan(target, task.get("ports", "1-1000"))
            elif task_type == "service_detection":
                return await self._service_detection(target)
            elif task_type == "dns_enum":
                return await self._dns_enumeration(target)
            elif task_type == "whois":
                return await self._whois_lookup(target)
            else:
                return AgentResult(
                    success=False,
                    error=f"Unsupported reconnaissance type: {task_type}"
                )
        except Exception as e:
            self.logger.error(f"Reconnaissance failed: {str(e)}")
            return AgentResult(
                success=False,
                error=str(e)
            )
    
    async def _port_scan(self, target: str, ports: str) -> AgentResult:
        """Perform port scanning using nmap"""
        try:
            self.logger.info(f"Scanning ports {ports} on {target}")
            
            # Build nmap command
            args = ["-sS", "-T4", "-p", ports, target]
            result = await self.tool_executor.execute("nmap", args)
            
            if result.success:
                # Parse nmap output
                parsed_data = self._parse_nmap_output(result.output)
                parsed_data["target"] = target
                parsed_data["ports_scanned"] = ports
                parsed_data["scan_type"] = "port_scan"
                
                return AgentResult(
                    success=True,
                    data=parsed_data
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"Nmap scan failed: {result.error}"
                )
                
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Port scan failed: {str(e)}"
            )
    
    async def _service_detection(self, target: str) -> AgentResult:
        """Detect services on open ports"""
        try:
            self.logger.info(f"Detecting services on {target}")
            
            # Use nmap service detection
            args = ["-sV", "-T4", target]
            result = await self.tool_executor.execute("nmap", args)
            
            if result.success:
                parsed_data = self._parse_nmap_services(result.output)
                parsed_data["target"] = target
                parsed_data["scan_type"] = "service_detection"
                
                return AgentResult(
                    success=True,
                    data=parsed_data
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"Service detection failed: {result.error}"
                )
                
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Service detection failed: {str(e)}"
            )
    
    async def _dns_enumeration(self, target: str) -> AgentResult:
        """Enumerate DNS records"""
        try:
            self.logger.info(f"Enumerating DNS for {target}")
            
            dns_data = {}
            
            # A record lookup
            a_result = await self.tool_executor.dns_lookup(target, "A")
            if a_result.success:
                dns_data["a_records"] = self._parse_dns_output(a_result.output)
            
            # MX record lookup
            mx_result = await self.tool_executor.dns_lookup(target, "MX")
            if mx_result.success:
                dns_data["mx_records"] = self._parse_dns_output(mx_result.output)
            
            # NS record lookup
            ns_result = await self.tool_executor.dns_lookup(target, "NS")
            if ns_result.success:
                dns_data["ns_records"] = self._parse_dns_output(ns_result.output)
            
            dns_data["target"] = target
            dns_data["scan_type"] = "dns_enum"
            
            return AgentResult(
                success=True,
                data=dns_data
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"DNS enumeration failed: {str(e)}"
            )
    
    async def _whois_lookup(self, target: str) -> AgentResult:
        """Perform WHOIS lookup"""
        try:
            self.logger.info(f"WHOIS lookup for {target}")
            
            result = await self.tool_executor.execute("whois", [target])
            
            if result.success:
                whois_data = {
                    "target": target,
                    "scan_type": "whois",
                    "raw_output": result.output,
                    "parsed": self._parse_whois_output(result.output)
                }
                
                return AgentResult(
                    success=True,
                    data=whois_data
                )
            else:
                return AgentResult(
                    success=False,
                    error=f"WHOIS lookup failed: {result.error}"
                )
                
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"WHOIS lookup failed: {str(e)}"
            )
    
    def _parse_nmap_output(self, output: str) -> Dict[str, Any]:
        """Parse nmap output for port information"""
        parsed = {
            "ports": [],
            "services": []
        }
        
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # Look for port lines (e.g., "80/tcp open  http")
            if "/tcp" in line or "/udp" in line:
                parts = line.split()
                if len(parts) >= 3:
                    port_info = parts[0]
                    port, protocol = port_info.split("/")
                    state = parts[1]
                    service = parts[2] if len(parts) > 2 else "unknown"
                    
                    parsed["ports"].append({
                        "port": int(port),
                        "protocol": protocol,
                        "state": state,
                        "service": service
                    })
        
        return parsed
    
    def _parse_nmap_services(self, output: str) -> Dict[str, Any]:
        """Parse nmap service detection output"""
        parsed = {
            "services": []
        }
        
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            
            # Look for service lines with version info
            if "/tcp" in line and "open" in line:
                parts = line.split()
                if len(parts) >= 4:
                    port_info = parts[0]
                    port, protocol = port_info.split("/")
                    state = parts[1]
                    service = parts[2]
                    version = " ".join(parts[3:]) if len(parts) > 3 else "unknown"
                    
                    parsed["services"].append({
                        "port": int(port),
                        "protocol": protocol,
                        "state": state,
                        "service": service,
                        "version": version
                    })
        
        return parsed
    
    def _parse_dns_output(self, output: str) -> List[str]:
        """Parse DNS query output"""
        records = []
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            # Extract IP addresses or domain names
            if line and not line.startswith(";") and not line.startswith(">"):
                parts = line.split()
                for part in parts:
                    # Simple IP detection
                    if "." in part and len(part.split(".")) == 4:
                        records.append(part)
                    # Domain detection
                    elif "." in part and len(part) > 3:
                        records.append(part)
        
        return list(set(records))  # Remove duplicates
    
    def _parse_whois_output(self, output: str) -> Dict[str, Any]:
        """Parse WHOIS output"""
        parsed = {}
        lines = output.split('\n')
        
        for line in lines:
            line = line.strip()
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip().lower().replace(' ', '_')
                value = value.strip()
                
                if key and value:
                    parsed[key] = value
        
        return parsed
    
    def get_capabilities(self) -> List[str]:
        """Return list of supported reconnaissance capabilities"""
        return [
            "port_scan",
            "service_detection", 
            "dns_enumeration",
            "whois_lookup"
        ]
    
    def get_required_tools(self) -> List[str]:
        """Return list of required system tools"""
        return ["nmap", "nslookup", "whois"]