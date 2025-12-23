# NetRunner

A Python framework for automating common security testing tasks.

## What is it?

NetRunner wraps popular security tools in a simple Python interface, making it easier to run basic penetration testing tasks without dealing with complex command-line arguments.

## Features

- **Simple API**: Run security tools with Python functions
- **Tool Integration**: Works with nmap, sqlmap, gobuster, and others
- **Async Support**: Non-blocking execution for multiple targets
- **Report Generation**: Structured output in JSON format
- **Extensible**: Easy to add new tools

## Quick Start

### Installation

```bash
git clone https://github.com/yourusername/netrunner.git
cd netrunner
pip install -r requirements.txt
```

### Basic Usage

```python
import asyncio
from core.tool_executor import quick_port_scan

# Simple port scan
async def main():
    result = await quick_port_scan("example.com", "1-1000")
    print(f"Found {len(result['ports'])} open ports")

asyncio.run(main())
```

### Command Line

```bash
# Port scan
python main.py scan example.com --ports 1-1000

# Web test
python main.py web http://testsite.com

# Generate report
python main.py report scan_results.json --output report.html
```

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Agent     │───▶│   Tools     │───▶│  Results    │
│             │    │             │    │             │
│ - Recon     │    │ - nmap      │    │ - JSON      │
│ - Exploit   │    │ - sqlmap    │    │ - Summary   │
│ - Report    │    │ - gobuster  │    │ - Details   │
└─────────────┘    └─────────────┘    └─────────────┘
```

## Supported Tools

- **nmap**: Network scanning and port discovery
- **sqlmap**: SQL injection testing
- **gobuster**: Directory and file brute forcing
- **nikto**: Web server scanning
- **whois**: Domain information lookup
- **nslookup/dig**: DNS enumeration

## Configuration

Create a `.env` file:

# NetRunner

Repository: <https://github.com/HuaJianX/Netrunner-2077>

A Python framework for automating common security testing tasks.

## What is it?

NetRunner wraps popular security tools in a simple Python interface, making it easier to run basic penetration testing tasks without dealing with complex command-line arguments.

## Features

- **Simple API**: Run security tools with Python functions
- **Tool Integration**: Works with nmap, sqlmap, gobuster, and others
- **Async Support**: Non-blocking execution for multiple targets
- **Report Generation**: Structured output in JSON format
- **Extensible**: Easy to add new tools

## Quick Start

### Installation

```bash
git clone https://github.com/HuaJianX/Netrunner-2077.git
cd netrunner-2077
pip install -r requirements.txt
```

### Basic Usage

```python
import asyncio
from core.tool_executor import quick_port_scan

# Simple port scan
async def main():
    result = await quick_port_scan("example.com", "1-1000")
    print(f"Found {len(result['ports'])} open ports")

asyncio.run(main())
```

### Command Line

```bash
# Port scan
python main.py scan example.com --ports 1-1000

# Web test
python main.py web http://testsite.com

# Generate report
python main.py report scan_results.json --output report.html
```

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Agent     │───▶│   Tools     │───▶│  Results    │
│             │    │             │    │             │
│ - Recon     │    │ - nmap      │    │ - JSON      │
│ - Exploit   │    │ - sqlmap    │    │ - Summary   │
│ - Report    │    │ - gobuster  │    │ - Details   │
└─────────────┘    └─────────────┘    └─────────────┘
```

## Supported Tools

- **nmap**: Network scanning and port discovery
- **sqlmap**: SQL injection testing
- **gobuster**: Directory and file brute forcing
- **nikto**: Web server scanning
- **whois**: Domain information lookup
- **nslookup/dig**: DNS enumeration

## Configuration

Create a `.env` file:

```env
LOG_LEVEL=INFO
MAX_CONCURRENT_SCANS=3
SCAN_TIMEOUT=1800
```

## Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/

# Format code
black .

# Run linting
flake8 .
```

## Adding New Tools

1. Add tool path to `tool_paths` in `ToolExecutor`
2. Create wrapper method (e.g., `async def mytool_scan()`)
3. Add command-line interface in `main.py`
4. Write tests

## Security Notes

- Only use on systems you own or have permission to test
- Respect rate limits and don't overwhelm targets
- Store sensitive data securely
- Follow responsible disclosure for vulnerabilities found

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Write tests
5. Submit a pull request

See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

## License

MIT License - see [LICENSE](LICENSE) file.

## Disclaimer

This tool is for authorized security testing only. Users are responsible for ensuring they have proper permission before testing any systems.
