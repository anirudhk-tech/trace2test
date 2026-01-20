# Assertions

Assertions are validators that run against replay traces to determine pass/fail status. Trace2Test provides built-in assertions designed for agentic systems.

## Overview

When you convert a trace to a test, you select which assertions to apply. During test execution:

1. The agent runs with the recorded inputs
2. A new trace is captured
3. Each assertion validates the new trace
4. The test passes if all assertions pass

## Built-in Assertions

### `schema`

Validates that the final output matches a JSON Schema.

**Configuration:**

```yaml
type: schema
config:
  schema:
    type: object
    properties:
      flights:
        type: array
        items:
          type: object
          required: [airline, price, departure]
    required: [flights]
```

**Use cases:**
- Ensure structured outputs match expected format
- Validate API response shapes
- Check required fields are present

**Example:**

```python
# In test conversion
trace2test convert trc_abc123 \
  --name "flight-search" \
  --assertions schema \
  --schema-file schemas/flight_response.json
```

---

### `tool_called`

Asserts that a specific tool was or wasn't invoked during the run.

**Configuration:**

```yaml
type: tool_called
config:
  tool: search_flights
  required: true  # true = must be called, false = must NOT be called
  min_calls: 1    # optional: minimum number of calls
  max_calls: 3    # optional: maximum number of calls
```

**Use cases:**
- Ensure the agent uses expected tools
- Prevent unwanted tool invocations
- Validate tool call counts

**Examples:**

```yaml
# Tool must be called at least once
- type: tool_called
  config:
    tool: search_flights
    required: true

# Tool must NOT be called
- type: tool_called
  config:
    tool: delete_account
    required: false

# Tool must be called exactly 2 times
- type: tool_called
  config:
    tool: search_hotels
    min_calls: 2
    max_calls: 2
```

---

### `tool_args`

Validates that tool arguments match a schema or contain expected values.

**Configuration:**

```yaml
type: tool_args
config:
  tool: search_flights
  schema:
    type: object
    properties:
      origin:
        type: string
        pattern: "^[A-Z]{3}$"
      destination:
        type: string
        pattern: "^[A-Z]{3}$"
      date:
        type: string
        format: date
    required: [origin, destination, date]
```

**Use cases:**
- Ensure tool arguments are well-formed
- Validate required parameters are passed
- Check argument formats (dates, codes, etc.)

---

### `cost_budget`

Ensures the total cost of the run stays under a threshold.

**Configuration:**

```yaml
type: cost_budget
config:
  max_usd: 0.50
  warn_at_usd: 0.40  # optional: warn threshold
```

**Use cases:**
- Prevent runaway costs in production
- Set cost expectations for test cases
- Track cost regressions

**Notes:**
- Cost is calculated from token usage and model pricing
- Includes all LLM spans in the trace

---

### `latency_budget`

Ensures the total latency stays under a threshold.

**Configuration:**

```yaml
type: latency_budget
config:
  max_ms: 10000
  warn_at_ms: 8000  # optional: warn threshold
  measure: total    # total, p50, p95, p99
```

**Use cases:**
- Enforce response time SLAs
- Catch performance regressions
- Set expectations for user-facing agents

**Measurement modes:**
- `total`: End-to-end trace duration
- `p50/p95/p99`: Percentile of span durations (for repeated spans)

---

### `retrieval_grounding`

Validates that the agent's output is grounded in retrieved documents.

**Configuration:**

```yaml
type: retrieval_grounding
config:
  min_score: 0.8        # minimum grounding score (0-1)
  method: overlap       # overlap, entailment, citation
  require_citation: false
```

**Methods:**
- `overlap`: Token/semantic overlap between output and retrieved docs
- `entailment`: LLM judges if output is entailed by docs
- `citation`: Checks for explicit citations to retrieved docs

**Use cases:**
- Ensure RAG agents don't hallucinate
- Validate claims are supported by sources
- Enforce citation requirements

---

### `judge`

Uses an LLM to evaluate the output against custom criteria.

**Configuration:**

```yaml
type: judge
config:
  model: gpt-4
  prompt: |
    Evaluate the following travel itinerary for quality.
    
    Criteria:
    - Is it practical and logistically sound?
    - Does it respect the user's stated preferences?
    - Are the recommendations specific and actionable?
    
    Itinerary:
    {{output}}
    
    User request:
    {{input}}
    
    Respond with PASS or FAIL, followed by a brief explanation.
  temperature: 0
  pass_pattern: "^PASS"
```

**Template variables:**
- `{{input}}`: The original user input
- `{{output}}`: The agent's final output
- `{{trace}}`: Full trace JSON (advanced)
- `{{tool_calls}}`: Summary of tool calls made

**Use cases:**
- Semantic quality evaluation
- Complex criteria that can't be expressed as schemas
- Subjective assessments (helpfulness, tone, etc.)

**Best practices:**
- Use temperature 0 for consistency
- Be specific in criteria
- Use structured pass/fail responses
- Consider cost (judge calls add to test cost)

---

### `custom`

Define custom assertion logic with a Python/TypeScript function.

**Configuration:**

```yaml
type: custom
config:
  module: my_assertions
  function: validate_booking_flow
  args:
    require_confirmation: true
```

**Python implementation:**

```python
# my_assertions.py
from trace2test import Trace, AssertionResult

def validate_booking_flow(trace: Trace, require_confirmation: bool = True) -> AssertionResult:
    """Custom assertion for booking flow validation."""
    
    # Find booking confirmation span
    confirmation_spans = [
        s for s in trace.spans 
        if s.type == "tool" and s.name == "confirm_booking"
    ]
    
    if require_confirmation and not confirmation_spans:
        return AssertionResult(
            passed=False,
            message="Booking flow did not include confirmation step",
            expected="confirm_booking tool call",
            actual="No confirmation found"
        )
    
    # Check confirmation was successful
    for span in confirmation_spans:
        result = span.get_artifact("tool_result")
        if result and result.content.get("status") != "confirmed":
            return AssertionResult(
                passed=False,
                message=f"Booking confirmation failed: {result.content}",
            )
    
    return AssertionResult(passed=True, message="Booking flow valid")
```

---

## Combining Assertions

Test cases can have multiple assertions. All must pass for the test to pass.

```yaml
# test_case.yaml
name: complete-booking-flow
source_trace_id: trc_abc123
assertions:
  - type: tool_called
    config:
      tool: search_flights
      required: true
  
  - type: tool_called
    config:
      tool: confirm_booking
      required: true
  
  - type: schema
    config:
      schema:
        $ref: "schemas/booking_response.json"
  
  - type: cost_budget
    config:
      max_usd: 0.25
  
  - type: latency_budget
    config:
      max_ms: 15000
  
  - type: judge
    config:
      model: gpt-4
      prompt: |
        Is this a valid, complete flight booking confirmation?
        {{output}}
        Answer PASS or FAIL.
      pass_pattern: "^PASS"
```

## Assertion Results

Each assertion produces a result:

```json
{
  "assertion_type": "tool_called",
  "passed": false,
  "message": "Expected tool 'search_flights' to be called",
  "expected": "search_flights called >= 1 time",
  "actual": "search_flights called 0 times",
  "details": {
    "tool_calls": ["get_weather", "search_hotels"]
  }
}
```

Failed assertions include:
- What was expected
- What actually happened
- Additional context for debugging

## Writing Good Assertions

1. **Start with schemas**: They're fast, deterministic, and catch structural issues
2. **Use tool assertions for workflows**: Ensure the agent follows expected patterns
3. **Add budgets for production**: Catch cost/latency regressions early
4. **Use judges sparingly**: They add cost and latency; use for subjective criteria
5. **Combine for coverage**: Multiple assertion types catch different failure modes
