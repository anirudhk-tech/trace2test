# Contributing to Trace2Test

Thank you for your interest in improving Trace2Test! This project aims to be a **universal, production-grade testing layer for agentic systems**, so we value correctness, reproducibility, and careful API design.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Making Changes](#making-changes)
- [Pull Request Process](#pull-request-process)
- [Style Guidelines](#style-guidelines)
- [Testing](#testing)
- [Documentation](#documentation)
- [Security](#security)

## Code of Conduct

All participants must follow our [Code of Conduct](CODE_OF_CONDUCT.md). Please read it before contributing.

## Getting Started

### Good First Contributions

If you're new to the project, consider starting with:

- **Documentation**: Fix typos, improve explanations, add examples
- **Bug reports**: Well-documented issues with minimal reproductions
- **Test cases**: Add test fixtures for edge cases
- **Examples**: Create example agent integrations

### Before You Start

1. **Search existing issues** to avoid duplicates
2. **Open an issue first** for significant changes to discuss the approach
3. **Check the RFC process** for changes to public contracts

## Development Setup

### Prerequisites

- Python 3.10+ and/or Node.js 18+
- Git

### Clone and Install

```bash
# Clone the repository
git clone https://github.com/trace2test/trace2test.git
cd trace2test

# Python SDK development
cd packages/sdk-python
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -e ".[dev]"

# TypeScript SDK development
cd packages/sdk-ts
npm install

# Local API development
cd apps/local-api
pip install -e ".[dev]"

# Dashboard development
cd apps/dashboard
npm install
```

### Running Tests

```bash
# Python tests
pytest

# TypeScript tests
npm test

# All tests
./scripts/test-all.sh
```

### Running Locally

```bash
# Start the local API
cd apps/local-api
uvicorn main:app --reload

# Start the dashboard
cd apps/dashboard
npm run dev
```

## Making Changes

### Development Principles

1. **Stable contracts**: The trace schema and CLI are public interfaces. Breaking changes require an RFC and migration path.

2. **Local-first by default**: A developer should be able to run Trace2Test without external services or accounts.

3. **Provider-agnostic core**: SDK adapters should map provider-specific formats into the common span/artifact model.

4. **Privacy-aware**: Traces may contain sensitive prompt/user data. Redaction hooks and safe defaults are required.

5. **Test everything**: New features need tests. Bug fixes need regression tests.

### Branch Naming

- `feat/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation changes
- `refactor/description` - Code refactoring
- `test/description` - Test additions/changes

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
type(scope): description

[optional body]

[optional footer]
```

Types: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

Examples:
```
feat(sdk-python): add streaming support for chat completions
fix(cli): handle empty test directory gracefully
docs(readme): add CI integration examples
```

## Pull Request Process

1. **Fork and branch**: Create a feature branch from `main`

2. **Make changes**: Follow the style guidelines and add tests

3. **Test locally**: Ensure all tests pass

4. **Update docs**: Update relevant documentation

5. **Update CHANGELOG**: Add an entry under "Unreleased"

6. **Open PR**: Use the PR template and link related issues

7. **Address feedback**: Respond to review comments

8. **Squash and merge**: Maintainers will merge once approved

### PR Requirements

- [ ] Tests pass
- [ ] No linter errors
- [ ] Documentation updated (if applicable)
- [ ] CHANGELOG entry added (if applicable)
- [ ] Follows style guidelines

## Style Guidelines

### Python

- Follow [PEP 8](https://pep8.org/)
- Use [Ruff](https://github.com/astral-sh/ruff) for linting and formatting
- Use type hints for all public APIs
- Docstrings for all public functions/classes

```python
def instrument(
    client: T,
    trace2test: Trace2Test | None = None,
    redaction: RedactionConfig | None = None,
) -> T:
    """Wrap an LLM client to capture traces.
    
    Args:
        client: The LLM client to instrument (e.g., OpenAI).
        trace2test: Trace2Test instance for storage. Creates one if None.
        redaction: Configuration for sensitive data redaction.
    
    Returns:
        The instrumented client with the same interface.
    
    Example:
        >>> client = instrument(OpenAI())
        >>> response = client.chat.completions.create(...)
    """
    ...
```

### TypeScript

- Follow the project ESLint/Prettier config
- Use TypeScript strict mode
- Export types for all public APIs
- JSDoc comments for public functions

```typescript
/**
 * Wrap an LLM client to capture traces.
 * 
 * @param client - The LLM client to instrument
 * @param options - Instrumentation options
 * @returns The instrumented client with the same interface
 * 
 * @example
 * ```typescript
 * const client = instrument(new OpenAI());
 * const response = await client.chat.completions.create(...);
 * ```
 */
export function instrument<T extends OpenAI>(
  client: T,
  options?: InstrumentOptions
): T {
  // ...
}
```

### SQL/Schema

- Use snake_case for table and column names
- Include comments for non-obvious columns
- Provide migration scripts for schema changes

## Testing

### Test Structure

```
tests/
├── unit/           # Fast, isolated unit tests
├── integration/    # Tests with real dependencies
├── fixtures/       # Test data and golden files
└── e2e/           # End-to-end tests
```

### Writing Tests

```python
def test_instrument_captures_llm_call():
    """Instrumented client should capture LLM calls as spans."""
    t2t = Trace2Test(db_path=":memory:")
    client = instrument(MockOpenAI(), trace2test=t2t)
    
    client.chat.completions.create(
        model="gpt-4",
        messages=[{"role": "user", "content": "Hello"}]
    )
    
    traces = t2t.list_traces()
    assert len(traces) == 1
    assert traces[0].spans[0].type == "llm"
```

### Test Requirements

- Unit tests for all new functions
- Integration tests for SDK instrumentation
- Regression tests for bug fixes
- Golden file tests for trace schema changes

## Documentation

### When to Update Docs

- New features → Add to relevant doc + README
- API changes → Update SDK docs + trace-schema.md
- CLI changes → Update cli.md
- Breaking changes → Update migration guide

### Documentation Style

- Use clear, concise language
- Include code examples
- Keep examples runnable
- Update table of contents when adding sections

## Security

**Do not open public issues for security vulnerabilities.**

See [SECURITY.md](SECURITY.md) for responsible disclosure instructions.

When contributing security-sensitive code:
- Follow secure coding practices
- Add redaction for potentially sensitive data
- Document security considerations
- Request security review for auth/crypto changes

## Questions?

- Check the [FAQ](docs/faq.md)
- Open a [GitHub Discussion](https://github.com/trace2test/trace2test/discussions)
- Review existing [issues](https://github.com/trace2test/trace2test/issues)

Thank you for contributing to Trace2Test!