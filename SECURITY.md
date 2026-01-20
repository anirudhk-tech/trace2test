# Security Policy

## Supported versions

Trace2Test is in early development. Security fixes will be released on the latest `main` branch until a tagged release process exists.

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security reports.

Instead, email: **anirudhkuppili.dev@gmail.com**

Include:

- Description and impact
- Steps to reproduce (proof-of-concept if available)
- Affected components (SDKs, local API, dashboard, CLI)
- Any suggested fix or mitigation

We aim to acknowledge receipt within **72 hours** and provide a remediation timeline after triage.

## Data sensitivity

Traces may include prompts, tool arguments, retrieved documents, and model outputs. Assume trace data can contain secrets and PII. Use redaction hooks and avoid committing trace data to git.

