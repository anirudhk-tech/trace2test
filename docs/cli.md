# CLI Reference

The `trace2test` CLI provides commands for managing traces, tests, and running evaluations.

## Installation

```bash
# Python
pip install trace2test

# Node.js
npm install -g trace2test
```

## Global Options

| Option | Description |
|--------|-------------|
| `--config <path>` | Path to config file (default: `.trace2test.yaml`) |
| `--db <path>` | Path to SQLite database (default: `.trace2test/data.db`) |
| `--verbose`, `-v` | Enable verbose output |
| `--quiet`, `-q` | Suppress non-essential output |
| `--version` | Print version and exit |
| `--help`, `-h` | Show help for any command |

## Commands

### `trace2test dashboard`

Start the local dashboard web interface.

```bash
trace2test dashboard [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--port`, `-p` | 3000 | Port to run the dashboard on |
| `--host` | localhost | Host to bind to |
| `--open`, `-o` | false | Open browser automatically |

**Examples:**

```bash
# Start on default port
trace2test dashboard

# Start on custom port and open browser
trace2test dashboard --port 8080 --open

# Bind to all interfaces (for remote access)
trace2test dashboard --host 0.0.0.0
```

---

### `trace2test traces`

Manage recorded traces.

#### `trace2test traces list`

List recorded traces.

```bash
trace2test traces list [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--limit`, `-n` | 20 | Maximum traces to show |
| `--offset` | 0 | Skip first N traces |
| `--tag`, `-t` | | Filter by tag (repeatable) |
| `--status` | | Filter by status: running, completed, failed |
| `--since` | | Filter by start time (ISO 8601 or relative) |
| `--format` | table | Output format: table, json, csv |

**Examples:**

```bash
# List recent traces
trace2test traces list

# List production traces from the last hour
trace2test traces list --tag production --since "1 hour ago"

# Output as JSON
trace2test traces list --format json
```

#### `trace2test traces show <id>`

Show detailed information about a trace.

```bash
trace2test traces show <trace-id> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--spans` | true | Include span details |
| `--artifacts` | false | Include artifact contents |
| `--format` | tree | Output format: tree, json, timeline |

**Examples:**

```bash
# Show trace with span tree
trace2test traces show trc_abc123

# Show full trace with artifacts as JSON
trace2test traces show trc_abc123 --artifacts --format json
```

#### `trace2test traces delete <id>`

Delete a trace and all associated data.

```bash
trace2test traces delete <trace-id> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--force`, `-f` | false | Skip confirmation prompt |

---

### `trace2test convert`

Convert a trace into a test case.

```bash
trace2test convert <trace-id> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--name`, `-n` | | Test case name (required) |
| `--assertions`, `-a` | | Assertion types (comma-separated) |
| `--tag`, `-t` | | Add tags to test case (repeatable) |
| `--description` | | Test case description |
| `--interactive`, `-i` | false | Interactive mode to select assertions |

**Assertion Types:**

- `schema` - Validate output against JSON Schema
- `tool_called` - Assert tool was/wasn't called
- `tool_args` - Validate tool arguments
- `cost_budget` - Cost under threshold
- `latency_budget` - Latency under threshold
- `retrieval_grounding` - Output grounded in retrieved docs
- `judge` - LLM-as-judge evaluation

**Examples:**

```bash
# Basic conversion with schema and tool assertions
trace2test convert trc_abc123 --name "flight-search-baseline" --assertions schema,tool_called

# Interactive mode to configure assertions
trace2test convert trc_abc123 --name "my-test" --interactive

# Add tags and description
trace2test convert trc_abc123 \
  --name "booking-flow" \
  --assertions schema,cost_budget \
  --tag regression \
  --tag critical \
  --description "Tests the complete booking flow with tool calls"
```

---

### `trace2test tests`

Manage test cases.

#### `trace2test tests list`

List all test cases.

```bash
trace2test tests list [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--limit`, `-n` | 20 | Maximum tests to show |
| `--tag`, `-t` | | Filter by tag (repeatable) |
| `--format` | table | Output format: table, json |

#### `trace2test tests show <id>`

Show test case details.

```bash
trace2test tests show <test-id> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--format` | yaml | Output format: yaml, json |

#### `trace2test tests delete <id>`

Delete a test case.

```bash
trace2test tests delete <test-id> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--force`, `-f` | false | Skip confirmation prompt |

---

### `trace2test run`

Run test cases and generate reports.

```bash
trace2test run [path] [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--output`, `-o` | results.json | Output file path |
| `--format` | json,html | Output formats (comma-separated) |
| `--filter`, `-f` | | Filter by name pattern or tag |
| `--parallel`, `-p` | 1 | Number of parallel test executions |
| `--timeout` | 60000 | Timeout per test in milliseconds |
| `--fail-fast` | false | Stop on first failure |
| `--dry-run` | false | List tests without running |
| `--git-sha` | auto | Git SHA to record (auto-detected) |
| `--git-branch` | auto | Git branch to record (auto-detected) |

**Examples:**

```bash
# Run all tests
trace2test run

# Run tests in a specific directory
trace2test run tests/regression/

# Run with filters
trace2test run --filter "booking*" --filter tag:critical

# Run in parallel with custom output
trace2test run --parallel 4 --output ./reports/results.json

# Dry run to see what would execute
trace2test run --dry-run
```

**Output:**

```
Running 5 test cases...

✓ flight-search-baseline          (1.2s, $0.003)
✓ hotel-booking-simple            (0.8s, $0.002)
✓ multi-step-itinerary            (3.4s, $0.008)
✗ booking-with-preferences        (2.1s, $0.005)
  └─ Assertion failed: tool_called("apply_discount")
     Expected: tool to be called
     Actual: tool was not invoked
⊘ deprecated-flow                 (skipped)

═══════════════════════════════════════════════════════

Results: 3/5 passed, 1 failed, 1 skipped (60.0%)
Total cost: $0.018
Total time: 7.5s
Agent Reliability Score: 72.4

Reports written to:
  - results.json
  - report.html
```

---

### `trace2test config`

Manage configuration.

#### `trace2test config init`

Create a default configuration file.

```bash
trace2test config init [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--force`, `-f` | false | Overwrite existing config |

#### `trace2test config show`

Display current configuration.

```bash
trace2test config show
```

---

## Configuration File

Create `.trace2test.yaml` in your project root:

```yaml
# Trace2Test Configuration

# Database settings
database:
  path: .trace2test/data.db

# Default test runner settings
runner:
  parallel: 2
  timeout: 60000
  fail_fast: false

# Default assertion settings
assertions:
  cost_budget:
    default_max_usd: 1.00
  latency_budget:
    default_max_ms: 30000
  judge:
    model: gpt-4
    temperature: 0

# Redaction settings
redaction:
  enabled: true
  patterns:
    - 'sk-[a-zA-Z0-9]+'
    - '\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
  fields:
    - password
    - api_key
    - secret

# CI settings
ci:
  pr_comment: true
  fail_threshold: 0.8  # Fail CI if pass rate below 80%
  
# Dashboard settings
dashboard:
  port: 3000
  host: localhost
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `TRACE2TEST_DB_PATH` | SQLite database path |
| `TRACE2TEST_CONFIG` | Config file path |
| `TRACE2TEST_DEBUG` | Enable debug logging (1/0) |
| `OPENAI_API_KEY` | OpenAI API key for judge assertions |

## Exit Codes

| Code | Description |
|------|-------------|
| 0 | Success |
| 1 | Test failures (some tests failed) |
| 2 | Configuration error |
| 3 | Runtime error |
| 130 | Interrupted (Ctrl+C) |
