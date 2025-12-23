# Contributing to NetRunner

Thank you for your interest in contributing to NetRunner!

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/yourusername/netrunner.git`
3. Create a virtual environment: `python -m venv venv`
4. Activate it: `source venv/bin/activate` (Linux/Mac) or `venv\Scripts\activate` (Windows)
5. Install dependencies: `pip install -r requirements.txt`
6. Install dev dependencies: `pip install -r requirements-dev.txt`

## Development Workflow

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Run tests: `pytest tests/`
4. Run linting: `black . && flake8 .`
5. Commit your changes: `git commit -m "Add your feature"`
6. Push to your fork: `git push origin feature/your-feature`
7. Create a Pull Request

## Code Style

- Follow PEP 8
- Use type hints where appropriate
- Write docstrings for public functions
- Keep functions focused and small

## Testing

- Write tests for new features
- Ensure all tests pass before submitting PR
- Test on multiple Python versions if possible

## Reporting Issues

- Use the issue tracker
- Provide clear description and steps to reproduce
- Include system information and error messages

Thank you for contributing!