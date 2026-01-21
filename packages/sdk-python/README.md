# `packages/sdk-python`

Python instrumentation SDK for Trace2Test (Week 1 scope: OpenAI calls).

## Install (editable)

```bash
pip install -e packages/sdk-python
```

## Usage

```python
from openai import OpenAI
from trace2test import instrument_openai

client = instrument_openai(OpenAI(), api_base_url="http://localhost:4318", trace_name="my-run")

client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "Say hello"}],
)
```

