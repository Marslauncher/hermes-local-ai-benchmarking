"""Emit direct request bodies as JSONL without sending them or including gold answers."""

import json
from pathlib import Path

seen = set()
for row in json.loads(Path(__file__).with_name("results.json").read_text()):
    if row["kind"] == "Native":
        continue
    request = dict(
        model="REPLACE_WITH_VERIFIED_ALIAS",
        messages=[dict(role="user", content=row["prompt"])],
        temperature=0,
        seed=42,
        max_tokens=row["cap"],
        stream=False,
    )
    if row["kind"] == "Manual":
        request["chat_template_kwargs"] = dict(
            reasoning_effort="medium", enable_thinking=True
        )
    if row["model"].startswith("pte"):
        request["reasoning_effort"] = "medium"
    body = json.dumps(request, ensure_ascii=False)
    if body not in seen:
        print(body)
        seen.add(body)
