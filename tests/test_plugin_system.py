from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from plugin_system.config import PluginConfig
from plugin_system.manager import PluginManager


class PluginSystemTest(unittest.TestCase):
    def test_execute_enabled_plugin_and_skip_disabled_plugin(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            config_path = root / "plugins.json"

            _write_plugin(
                plugins_dir / "plus_one.py",
                """
                class PlusOne:
                    name = "plus-one"
                    version = "1.0"
                    def run(self, data):
                        return {"value": data["value"] + 1}
                plugin = PlusOne()
                """,
            )
            _write_plugin(
                plugins_dir / "disabled.py",
                """
                class Disabled:
                    name = "disabled"
                    version = "1.0"
                    def run(self, data):
                        return {"should_not_run": True}
                plugin = Disabled()
                """,
            )
            PluginConfig(disabled_plugins=["disabled"]).save(config_path)

            response = PluginManager(plugins_dir, config_path).execute({"value": 41})

            self.assertEqual(response["summary"]["succeeded"], 1)
            self.assertEqual(response["summary"]["skipped_plugins"], 1)
            self.assertEqual(response["results"][0]["result"], {"value": 42})
            self.assertEqual(response["skipped"][0]["name"], "disabled")

    def test_plugin_failure_is_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            config_path = root / "plugins.json"
            PluginConfig(timeout_seconds=1).save(config_path)

            _write_plugin(
                plugins_dir / "good.py",
                """
                class Good:
                    name = "good"
                    version = "1.0"
                    def run(self, data):
                        return {"ok": True}
                plugin = Good()
                """,
            )
            _write_plugin(
                plugins_dir / "bad.py",
                """
                class Bad:
                    name = "bad"
                    version = "1.0"
                    def run(self, data):
                        raise RuntimeError("boom")
                plugin = Bad()
                """,
            )

            response = PluginManager(plugins_dir, config_path).execute({})
            by_name = {item["name"]: item for item in response["results"]}

            self.assertTrue(by_name["good"]["ok"])
            self.assertFalse(by_name["bad"]["ok"])
            self.assertIn("boom", by_name["bad"]["error"])
            self.assertEqual(response["summary"]["failed"], 1)

    def test_timeout_is_reported_as_plugin_failure(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            config_path = root / "plugins.json"
            PluginConfig(timeout_seconds=0.2).save(config_path)

            _write_plugin(
                plugins_dir / "slow.py",
                """
                import time
                class Slow:
                    name = "slow"
                    version = "1.0"
                    def run(self, data):
                        time.sleep(2)
                        return {"finished": True}
                plugin = Slow()
                """,
            )

            response = PluginManager(plugins_dir, config_path).execute({})

            self.assertFalse(response["results"][0]["ok"])
            self.assertIn("timeout", response["results"][0]["error"])

    def test_invalid_plugin_is_marked_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            config_path = root / "plugins.json"

            _write_plugin(plugins_dir / "invalid.py", "x = 1")

            plugins = PluginManager(plugins_dir, config_path).list_plugins()

            self.assertEqual(plugins[0]["status"], "error")
            self.assertIn("plugin", plugins[0]["error"])

    def test_plugin_stdout_does_not_break_worker_protocol(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            config_path = root / "plugins.json"

            _write_plugin(
                plugins_dir / "chatty.py",
                """
                print("import log")
                class Chatty:
                    name = "chatty"
                    version = "1.0"
                    def run(self, data):
                        print("runtime log")
                        return {"ok": True}
                plugin = Chatty()
                """,
            )

            response = PluginManager(plugins_dir, config_path).execute({})

            self.assertTrue(response["results"][0]["ok"])
            self.assertEqual(response["results"][0]["result"], {"ok": True})


def _write_plugin(path: Path, content: str) -> None:
    path.write_text(textwrap.dedent(content).strip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
