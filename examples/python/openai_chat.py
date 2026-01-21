import os

from openai import OpenAI

from trace2test import instrument_openai


def main() -> None:
    # Requires OPENAI_API_KEY in environment.
    api_base_url = os.getenv("TRACE2TEST_API_BASE_URL", "http://localhost:4318")

    client = instrument_openai(OpenAI(), api_base_url=api_base_url, trace_name="python-example")

    resp = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "user", "content": "Say hello in one sentence."}],
    )

    print("Done. Trace recorded to Trace2Test Local API.")
    print(resp)


if __name__ == "__main__":
    main()

