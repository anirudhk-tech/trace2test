import OpenAI from "openai";
import { instrumentOpenAI } from "@trace2test/sdk-ts";

async function main() {
  const apiBaseUrl = process.env.TRACE2TEST_API_BASE_URL ?? "http://localhost:4318";

  const client = await instrumentOpenAI(new OpenAI(), {
    apiBaseUrl,
    traceName: "ts-example",
  });

  const resp = await client.chat.completions.create({
    model: process.env.OPENAI_MODEL ?? "gpt-4o-mini",
    messages: [{ role: "user", content: "Say hello in one sentence." }],
  });

  console.log("Done. Trace recorded to Trace2Test Local API.");
  console.log(resp);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});

