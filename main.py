#!/usr/bin/env python3
"""
NetRunner - Automated Security Testing Framework
Main entry point for command-line usage
"""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.tool_executor import ToolExecutor, quick_port_scan, quick_web_test
from core.base_agent import AgentManager, ReconAgent, ExploitAgent, ReportAgent


async def run_port_scan(target: str, ports: str = "1-1000") -> Dict[str, Any]:
    """Run a basic port scan"""
    logger.info(f"Starting port scan on {target}:{ports}")
    
    try:
        result = await quick_port_scan(target, ports)
        logger.info(f"Scan completed. Found {len(result.get('ports', []))} ports")
        return result
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        return {"error": str(e), "target": target}


async def run_web_test(url: str) -> Dict[str, Any]:
    """Run basic web application tests"""
    logger.info(f"Starting web test on {url}")
    
    try:
        result = await quick_web_test(url)
        logger.info("Web test completed")
        return result
    except Exception as e:
        logger.error(f"Web test failed: {e}")
        return {"error": str(e), "url": url}


async def run_recon(target: str) -> Dict[str, Any]:
    """Run reconnaissance using the agent framework"""
    logger.info(f"Starting reconnaissance on {target}")
    
    try:
        # Create agent manager
        manager = AgentManager()
        
        # Register recon agent
        recon_agent = ReconAgent()
        manager.register_agent(recon_agent)
        
        # Create reconnaissance task
        task = {
            "target": target,
            "type": "port_scan",
            "ports": "1-1000",
            "name": f"recon_{target}"
        }
        
        # Execute task
        result = await manager.execute_with_agent("recon", task)
        
        logger.info(f"Reconnaissance completed. Success: {result.success}")
        
        if result.success:
            return result.data
        else:
            return {"error": result.error, "target": target}
            
    except Exception as e:
        logger.error(f"Reconnaissance failed: {e}")
        return {"error": str(e), "target": target}


async def generate_report(scan_data: Dict[str, Any], output_file: str) -> bool:
    """Generate a report from scan data"""
    logger.info(f"Generating report: {output_file}")
    
    try:
        # Create report agent
        report_agent = ReportAgent()
        
        # Create report task
        task = {
            "type": "summary",
            "data": scan_data,
            "format": "json"
        }
        
        # Generate report
        result = await report_agent.execute(task)
        
        if result.success:
            # Write report to file
            with open(output_file, 'w') as f:
                json.dump(result.data, f, indent=2)
            
            logger.info(f"Report saved to {output_file}")
            return True
        else:
            logger.error(f"Report generation failed: {result.error}")
            return False
            
    except Exception as e:
        logger.error(f"Report generation failed: {e}")
        return False


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="NetRunner - Automated Security Testing Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic port scan
  python main.py scan example.com
  
  # Port scan with custom range
  python main.py scan 192.168.1.1 --ports 1-65535
  
  # Web application test
  python main.py web http://testsite.com
  
  # Run reconnaissance
  python main.py recon target.com
  
  # Generate report from scan data
  python main.py report scan_results.json --output report.html
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Run port scan")
    scan_parser.add_argument("target", help="Target host or IP")
    scan_parser.add_argument("--ports", default="1-1000", help="Port range (default: 1-1000)")
    scan_parser.add_argument("--output", help="Output file for results")
    
    # Web test command
    web_parser = subparsers.add_parser("web", help="Run web application test")
    web_parser.add_argument("url", help="Target URL")
    web_parser.add_argument("--output", help="Output file for results")
    
    # Recon command
    recon_parser = subparsers.add_parser("recon", help="Run reconnaissance")
    recon_parser.add_argument("target", help="Target host or domain")
    recon_parser.add_argument("--output", help="Output file for results")
    
    # Report command
    report_parser = subparsers.add_parser("report", help="Generate report")
    report_parser.add_argument("input_file", help="Input JSON file with scan data")
    report_parser.add_argument("--output", default="report.json", help="Output file")
    
    # Global options
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--quiet", "-q", action="store_true", help="Quiet output")
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    elif args.quiet:
        logging.getLogger().setLevel(logging.WARNING)
    
    # Run async function based on command
    if args.command == "scan":
        result = asyncio.run(run_port_scan(args.target, args.ports))
        
    elif args.command == "web":
        result = asyncio.run(run_web_test(args.url))
        
    elif args.command == "recon":
        result = asyncio.run(run_recon(args.target))
        
    elif args.command == "report":
        try:
            with open(args.input_file, 'r') as f:
                scan_data = json.load(f)
            success = asyncio.run(generate_report(scan_data, args.output))
            result = {"success": success, "output_file": args.output}
        except Exception as e:
            logger.error(f"Failed to read input file: {e}")
            return 1
            
    else:
        parser.print_help()
        return 0
    
    # Output results
    if 'result' in locals():
        if args.output:
            # Save to file
            try:
                with open(args.output, 'w') as f:
                    json.dump(result, f, indent=2)
                logger.info(f"Results saved to {args.output}")
            except Exception as e:
                logger.error(f"Failed to save results: {e}")
                return 1
        else:
            # Print to stdout
            print(json.dumps(result, indent=2))
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)