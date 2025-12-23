"""
Base agent implementation for NetRunner
Provides common functionality for all testing agents
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class AgentResult:
    """Standard result format for agent operations"""
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
    execution_time: float = 0.0


class BaseAgent(ABC):
    """Base class for all testing agents"""
    
    def __init__(self, name: str, config: Optional[Dict] = None):
        self.name = name
        self.config = config or {}
        self.logger = logging.getLogger(f"agent.{name}")
        self._running = False
        self.results: List[AgentResult] = []
    
    async def execute(self, task: Dict[str, Any]) -> AgentResult:
        """Execute a task with error handling"""
        start_time = datetime.now()
        self._running = True
        
        try:
            self.logger.info(f"Starting task: {task.get('name', 'unnamed')}")
            
            # Validate task parameters
            if not self._validate_task(task):
                return AgentResult(
                    success=False,
                    error="Invalid task parameters",
                    execution_time=0.0
                )
            
            # Execute the specific agent logic
            result = await self._execute_task(task)
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds()
            result.execution_time = execution_time
            
            self.results.append(result)
            self.logger.info(f"Task completed in {execution_time:.2f}s")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Task failed: {str(e)}")
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return AgentResult(
                success=False,
                error=str(e),
                execution_time=execution_time
            )
        
        finally:
            self._running = False
    
    @abstractmethod
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Agent-specific task execution logic"""
        pass
    
    def _validate_task(self, task: Dict[str, Any]) -> bool:
        """Validate task parameters"""
        required_fields = ["target", "type"]
        
        for field in required_fields:
            if field not in task:
                self.logger.error(f"Missing required field: {field}")
                return False
        
        return True
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            "name": self.name,
            "running": self._running,
            "config": self.config,
            "results_count": len(self.results),
            "last_result": self.results[-1] if self.results else None
        }
    
    def cleanup(self):
        """Cleanup resources"""
        self.logger.info(f"Cleaning up agent: {self.name}")
        self._running = False
        self.results.clear()


class AgentManager:
    """Manages multiple agents"""
    
    def __init__(self):
        self.agents: Dict[str, BaseAgent] = {}
        self.logger = logging.getLogger("agent.manager")
    
    def register_agent(self, agent: BaseAgent):
        """Register an agent"""
        self.agents[agent.name] = agent
        self.logger.info(f"Registered agent: {agent.name}")
    
    def get_agent(self, name: str) -> Optional[BaseAgent]:
        """Get an agent by name"""
        return self.agents.get(name)
    
    async def execute_with_agent(self, agent_name: str, task: Dict[str, Any]) -> AgentResult:
        """Execute task with specific agent"""
        agent = self.get_agent(agent_name)
        if not agent:
            return AgentResult(
                success=False,
                error=f"Agent not found: {agent_name}"
            )
        
        return await agent.execute(task)
    
    def list_agents(self) -> List[str]:
        """List all registered agents"""
        return list(self.agents.keys())
    
    def cleanup_all(self):
        """Cleanup all agents"""
        for agent in self.agents.values():
            agent.cleanup()
        self.agents.clear()


# Example agent implementations
class ReconAgent(BaseAgent):
    """Reconnaissance and information gathering agent"""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__("recon", config)
        self.supported_tools = ["nmap", "masscan", "dnsrecon"]
    
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Perform reconnaissance based on task type"""
        task_type = task.get("type", "port_scan")
        target = task["target"]
        
        self.logger.info(f"Starting reconnaissance: {task_type} on {target}")
        
        if task_type == "port_scan":
            return await self._port_scan(target, task.get("ports", "1-1000"))
        elif task_type == "service_detection":
            return await self._service_detection(target)
        elif task_type == "dns_enum":
            return await self._dns_enumeration(target)
        else:
            return AgentResult(
                success=False,
                error=f"Unsupported reconnaissance type: {task_type}"
            )
    
    async def _port_scan(self, target: str, ports: str) -> AgentResult:
        """Perform port scanning"""
        try:
            # This would integrate with actual scanning tools
            # For now, return mock data
            scan_result = {
                "target": target,
                "ports": ports,
                "open_ports": [
                    {"port": 80, "service": "http", "state": "open"},
                    {"port": 443, "service": "https", "state": "open"}
                ],
                "scan_time": "2.3s"
            }
            
            return AgentResult(
                success=True,
                data=scan_result
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Port scan failed: {str(e)}"
            )
    
    async def _service_detection(self, target: str) -> AgentResult:
        """Perform service detection"""
        try:
            service_result = {
                "target": target,
                "services": [
                    {"port": 80, "service": "nginx", "version": "1.18.0"},
                    {"port": 443, "service": "nginx", "version": "1.18.0"}
                ]
            }
            
            return AgentResult(
                success=True,
                data=service_result
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Service detection failed: {str(e)}"
            )
    
    async def _dns_enumeration(self, target: str) -> AgentResult:
        """Perform DNS enumeration"""
        try:
            dns_result = {
                "target": target,
                "records": [
                    {"type": "A", "domain": target, "ip": "192.168.1.100"},
                    {"type": "MX", "domain": target, "mail": f"mail.{target}"}
                ]
            }
            
            return AgentResult(
                success=True,
                data=dns_result
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"DNS enumeration failed: {str(e)}"
            )


class ExploitAgent(BaseAgent):
    """Exploitation and vulnerability testing agent"""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__("exploit", config)
        self.supported_exploits = ["sql_injection", "xss", "command_injection"]
    
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Execute exploitation attempts"""
        exploit_type = task.get("type", "web")
        target = task["target"]
        
        self.logger.info(f"Starting exploitation: {exploit_type} on {target}")
        
        if exploit_type == "web":
            return await self._web_exploitation(target, task.get("url"))
        elif exploit_type == "network":
            return await self._network_exploitation(target)
        else:
            return AgentResult(
                success=False,
                error=f"Unsupported exploit type: {exploit_type}"
            )
    
    async def _web_exploitation(self, target: str, url: Optional[str]) -> AgentResult:
        """Perform web application exploitation"""
        try:
            exploit_result = {
                "target": target,
                "url": url or f"http://{target}",
                "vulnerabilities_tested": [
                    {"type": "sqli", "result": "not_vulnerable"},
                    {"type": "xss", "result": "not_vulnerable"}
                ],
                "exploits_attempted": 2,
                "successful_exploits": 0
            }
            
            return AgentResult(
                success=True,
                data=exploit_result
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Web exploitation failed: {str(e)}"
            )
    
    async def _network_exploitation(self, target: str) -> AgentResult:
        """Perform network exploitation"""
        try:
            exploit_result = {
                "target": target,
                "services_tested": ["smb", "ssh", "ftp"],
                "brute_force_attempts": 0,
                "successful_logins": 0
            }
            
            return AgentResult(
                success=True,
                data=exploit_result
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Network exploitation failed: {str(e)}"
            )


class ReportAgent(BaseAgent):
    """Report generation and analysis agent"""
    
    def __init__(self, config: Optional[Dict] = None):
        super().__init__("report", config)
        self.supported_formats = ["json", "html", "markdown", "pdf"]
    
    async def _execute_task(self, task: Dict[str, Any]) -> AgentResult:
        """Generate reports from scan data"""
        report_type = task.get("type", "summary")
        data = task.get("data", {})
        format_type = task.get("format", "json")
        
        self.logger.info(f"Generating {report_type} report in {format_type} format")
        
        try:
            if report_type == "summary":
                return await self._generate_summary(data, format_type)
            elif report_type == "detailed":
                return await self._generate_detailed(data, format_type)
            else:
                return AgentResult(
                    success=False,
                    error=f"Unsupported report type: {report_type}"
                )
                
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Report generation failed: {str(e)}"
            )
    
    async def _generate_summary(self, data: Dict[str, Any], format_type: str) -> AgentResult:
        """Generate summary report"""
        try:
            summary = {
                "report_type": "summary",
                "format": format_type,
                "scan_count": len(data.get("scans", [])),
                "vulnerabilities_found": data.get("vuln_count", 0),
                "high_risk": data.get("high_risk", 0),
                "medium_risk": data.get("medium_risk", 0),
                "low_risk": data.get("low_risk", 0),
                "generated_at": datetime.now().isoformat()
            }
            
            return AgentResult(
                success=True,
                data=summary
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Summary generation failed: {str(e)}"
            )
    
    async def _generate_detailed(self, data: Dict[str, Any], format_type: str) -> AgentResult:
        """Generate detailed report"""
        try:
            detailed = {
                "report_type": "detailed",
                "format": format_type,
                "targets": data.get("targets", []),
                "findings": data.get("findings", []),
                "recommendations": data.get("recommendations", []),
                "technical_details": data.get("technical", {}),
                "generated_at": datetime.now().isoformat()
            }
            
            return AgentResult(
                success=True,
                data=detailed
            )
            
        except Exception as e:
            return AgentResult(
                success=False,
                error=f"Detailed report generation failed: {str(e)}"
            )