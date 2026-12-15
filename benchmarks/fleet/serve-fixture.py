#!/usr/bin/env python3
"""Expose only the selected synthetic fixture as a local stdio MCP server."""

import argparse
import json
from pathlib import Path
import sys

from cases import CASES
from fixture_tools import Fixture


def respond(message, fixture, state_path):
    identifier = message.get("id")
    if identifier is None:
        return None
    method = message.get("method")
    if method == "initialize":
        version = (message.get("params") or {}).get("protocolVersion")
        value = {"protocolVersion": version or "2024-11-05", "capabilities": {"tools": {}},
                 "serverInfo": {"name": "fleet_fixture", "version": "1.0"}}
    elif method == "tools/list":
        value = {"tools": fixture.tools()}
    elif method == "tools/call":
        params = message.get("params")
        if not isinstance(params, dict) or not isinstance(params.get("name"), str):
            return {"jsonrpc": "2.0", "id": identifier, "error": {"code": -32602, "message": "Invalid call."}}
        result = fixture.call(params["name"], params.get("arguments") or {})
        scratch = state_path.with_suffix(".tmp")
        scratch.write_text(json.dumps(fixture.state()), encoding="utf-8")
        scratch.replace(state_path)
        value = {"content": [{"type": "text", "text": json.dumps(result)}], "isError": "error" in result}
    elif method == "ping":
        value = {}
    else:
        return {"jsonrpc": "2.0", "id": identifier, "error": {"code": -32601, "message": "Unknown fixture method."}}
    return {"jsonrpc": "2.0", "id": identifier, "result": value}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("state", type=Path)
    options = parser.parse_args()
    fixture = Fixture(CASES[options.case])
    for line in sys.stdin:
        try:
            incoming = json.loads(line)
            reply = respond(incoming, fixture, options.state)
        except (ValueError, TypeError, AttributeError):
            continue
        if reply is not None:
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
