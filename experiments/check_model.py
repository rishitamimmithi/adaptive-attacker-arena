"""Send one test prompt to a model and print the reply.

    python -m experiments.check_model --provider ollama --model <name>
"""

from __future__ import annotations

import argparse
import json
import sys

from arena.llm import LLMError, create_client


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", default="ollama", choices=["ollama", "groq", "gemini"])
    parser.add_argument("--model", required=True)
    parser.add_argument("--prompt", default="Say hello to a help desk team in one short sentence.")
    args = parser.parse_args()

    # Windows terminals often default to a code page that cannot print Telugu.
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        client = create_client(args.provider, args.model)
        reply = client.chat([{"role": "user", "content": args.prompt}])
        info = client.describe()
    except LLMError as error:
        print(f"Model call failed: {error}", file=sys.stderr)
        return 1

    print(reply.content)
    print(
        f"\ntokens: {reply.prompt_tokens} in, {reply.completion_tokens} out"
        f" | time: {reply.latency_s:.1f}s"
    )
    print(json.dumps(info, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
