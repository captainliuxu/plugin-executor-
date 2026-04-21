from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from plugin_system.manager import PluginManager


ROOT_DIR = Path(__file__).resolve().parent
DEFAULT_PLUGINS_DIR = ROOT_DIR / "plugins"
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "plugins.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Plugin-based execution system demo.")
    parser.add_argument("--plugins-dir", default=str(DEFAULT_PLUGINS_DIR))
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Run all enabled plugins.")
    run_parser.add_argument("--input-file", type=str, help="JSON file containing input object.")
    run_parser.add_argument("--input", dest="input_json", type=str, help="Inline JSON object.")
    run_parser.add_argument("--timeout", type=float, help="Override per-plugin timeout seconds.")
    run_parser.add_argument("--max-workers", type=int, help="Override concurrent worker count.")

    subparsers.add_parser("list", help="List discovered plugins and statuses.")

    enable_parser = subparsers.add_parser("enable", help="Enable a plugin.")
    enable_parser.add_argument("name", help="Plugin name, for example word-count.")

    disable_parser = subparsers.add_parser("disable", help="Disable a plugin.")
    disable_parser.add_argument("name", help="Plugin name, for example word-count.")

    subparsers.add_parser("reload", help="Rescan plugin directory and show status.")
    return parser


def load_input(args: argparse.Namespace) -> Dict[str, Any]:
    if args.input_file:
        with Path(args.input_file).open("r", encoding="utf-8") as file:
            data = json.load(file)
    elif args.input_json:
        data = json.loads(args.input_json)
    else:
        data = {
            "text": "Python plugin system is flexible and reliable.",
            "numbers": [3, 8, 13, 21, 34],
        }

    if not isinstance(data, dict):
        raise ValueError("Input data must be a JSON object.")
    return data


def print_json(data: Dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def print_plugins(rows: Iterable[Dict[str, Any]]) -> None:
    table_rows: List[Dict[str, Any]] = list(rows)
    if not table_rows:
        print("No plugins found.")
        return

    headers = ["name", "version", "status", "module", "error"]
    widths = {
        header: max(len(header), *(len(str(row.get(header) or "")) for row in table_rows))
        for header in headers
    }
    print("  ".join(header.ljust(widths[header]) for header in headers))
    print("  ".join("-" * widths[header] for header in headers))
    for row in table_rows:
        print("  ".join(str(row.get(header) or "").ljust(widths[header]) for header in headers))


def make_manager(args: argparse.Namespace) -> PluginManager:
    return PluginManager(plugin_dir=Path(args.plugins_dir), config_path=Path(args.config))


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    if not argv:
        argv = ["run"]

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    try:
        manager = make_manager(args)
        if args.command == "list":
            print_plugins(manager.list_plugins())
            return 0
        if args.command == "reload":
            print_plugins(plugin.to_dict() for plugin in manager.reload())
            return 0
        if args.command == "enable":
            manager.enable(args.name)
            print(f"Enabled plugin: {args.name}")
            print_plugins(manager.list_plugins())
            return 0
        if args.command == "disable":
            manager.disable(args.name)
            print(f"Disabled plugin: {args.name}")
            print_plugins(manager.list_plugins())
            return 0
        if args.command == "run":
            print_json(
                manager.execute(
                    load_input(args),
                    timeout_seconds=args.timeout,
                    max_workers=args.max_workers,
                )
            )
            return 0
        parser.print_help()
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
