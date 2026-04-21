from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
import traceback
from pathlib import Path
from typing import List, Optional

from .loader import load_plugin_from_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run one plugin in an isolated worker process.")
    parser.add_argument("--plugin", required=True, help="Absolute path to a plugin .py file.")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output = sys.stdout

    try:
        raw_input = sys.stdin.read() or "{}"
        payload = json.loads(raw_input)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ValueError("Worker input field data must be a JSON object.")

        captured_stdout = io.StringIO()
        with contextlib.redirect_stdout(captured_stdout):
            plugin = load_plugin_from_file(Path(args.plugin))
            result = plugin.run(data)
        if not isinstance(result, dict):
            raise TypeError("plugin.run(data) must return a dict.")

        output.write(json.dumps({"ok": True, "result": result}, ensure_ascii=False) + "\n")
        return 0
    except Exception as exc:
        output.write(
            json.dumps(
                {
                    "ok": False,
                    "error": f"{type(exc).__name__}: {exc}",
                    "traceback": traceback.format_exc(limit=5),
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
