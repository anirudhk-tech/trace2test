# `packages/sdk-ts`

TypeScript/Node instrumentation SDK for Trace2Test (Week 1 scope: OpenAI calls).

## Install (workspace)

From repo root:

```bash
npm install
```

## Usage

```ts
import OpenAI from "openai";
import { instrumentOpenAI } from "@trace2test/sdk-ts";

const client = await instrumentOpenAI(new OpenAI(), {
  apiBaseUrl: "http://localhost:4318",
  traceName: "ts-example",
});

await client.chat.completions.create({
  model: "gpt-4o-mini",
  messages: [{ role: "user", content: "Say hello" }],
});
```

