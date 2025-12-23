# NetRunner Architecture

## Overview

NetRunner uses a simple agent-based architecture to coordinate security testing tools.

## Components

### 1. Core Layer

**ToolExecutor**
- Wraps system commands (nmap, sqlmap, etc.)
- Handles timeouts and error handling
- Parses tool output into structured data

**BaseAgent**
- Abstract base class for all agents
- Provides common execution framework
- Handles task validation and result formatting

### 2. Agent Layer

**ReconAgent**
- Network discovery and mapping
- DNS enumeration
- WHOIS lookups

**ExploitAgent**
- Web application testing
- Service exploitation
- Brute force attacks

**ReportAgent**
- Result aggregation
- Report formatting
- Output generation

### 3. Tool Integration

Each tool is wrapped with:
- Command building
- Argument validation
- Output parsing
- Error handling

## Data Flow

```
User Input → Agent → ToolExecutor → System Tool → Parsed Output → Report
```

## Example Implementation

```python
# Agent coordinates tool execution
agent = ReconAgent()
result = await agent.execute({
    "type": "port_scan",
    "target": "example.com",
    "ports": "1-1000"
})

# ToolExecutor handles the actual command
executor = ToolExecutor()
tool_result = await executor.execute("nmap", ["-sS", "-p", "1-1000", "example.com"])

# Output is parsed and structured
parsed_data = executor.parse_nmap_output(tool_result.output)
```

## Extension Points

### Adding a New Agent

1. Inherit from `BaseAgent`
2. Implement `_execute_task()` method
3. Register with `AgentManager`

### Adding a New Tool

1. Add tool path to `ToolExecutor.tool_paths`
2. Create wrapper method
3. Implement output parser
4. Add CLI command

## Error Handling

- Tool execution failures are caught and logged
- Timeout handling for long-running commands
- Graceful degradation when tools are unavailable
- Structured error messages in results

## Security Considerations

- Commands are properly escaped
- Input validation prevents injection
- Rate limiting avoids overwhelming targets
- Audit logging for accountability