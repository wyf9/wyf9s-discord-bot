import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import config
import utils as u

ROOT_DIR = Path(__file__).resolve().parent.parent


class DataPathTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.data_dir = self.root / "data"
        self.data_dir.mkdir()
        self.program_dir = self.root / "program"
        self.program_dir.mkdir()
        for patcher in (
            mock.patch.object(u, "_DATA_DIR", str(self.data_dir)),
            mock.patch.object(
                u,
                "get_path",
                side_effect=lambda path, **_: str(self.program_dir / path),
            ),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_read_prefers_data_dir(self):
        data_file = self.data_dir / "perm.yaml"
        data_file.write_text("rules: []\n", encoding="utf-8")
        legacy = self.program_dir / "perm.yaml"
        legacy.write_text("rules: []\n", encoding="utf-8")

        self.assertEqual(
            u.get_data_path("perm.yaml", for_read=True),
            str(data_file),
        )

    def test_read_falls_back_to_program_dir(self):
        legacy = self.program_dir / "config.yaml"
        legacy.write_text("token: x\n", encoding="utf-8")

        self.assertEqual(
            u.get_data_path("config.yaml", for_read=True),
            str(legacy),
        )

    def test_read_returns_data_dir_when_neither_exists(self):
        self.assertEqual(
            u.get_data_path("not-exist.yaml", for_read=True),
            str(self.data_dir / "not-exist.yaml"),
        )

    def test_read_never_creates_directories(self):
        missing = self.root / "missing"

        with mock.patch.object(u, "_DATA_DIR", str(missing)):
            u.get_data_path("perm.yaml", for_read=True)

        self.assertFalse(missing.exists())

    def test_write_always_points_to_data_dir(self):
        legacy = self.program_dir / "config.yaml"
        legacy.write_text("token: x\n", encoding="utf-8")

        self.assertEqual(
            u.get_data_path("config.yaml"),
            str(self.data_dir / "config.yaml"),
        )

    def test_write_creates_data_dir(self):
        nested = self.root / "nested" / "data"

        with mock.patch.object(u, "_DATA_DIR", str(nested)):
            result = u.get_data_path("perm.yaml")

        self.assertTrue(nested.is_dir())
        self.assertEqual(result, str(nested / "perm.yaml"))

    def test_write_without_create_dirs_keeps_missing_dir(self):
        nested = self.root / "nested" / "data"

        with mock.patch.object(u, "_DATA_DIR", str(nested)):
            result = u.get_data_path("perm.yaml", create_dirs=False)

        self.assertFalse(nested.exists())
        self.assertEqual(result, str(nested / "perm.yaml"))

    def test_set_data_dir_updates_get_data_dir(self):
        original = u.get_data_dir()
        self.addCleanup(u.set_data_dir, original)

        u.set_data_dir(str(self.data_dir))
        self.assertEqual(u.get_data_dir(), str(self.data_dir))

        u.set_data_dir(None)
        self.assertEqual(u.get_data_dir(), "data")


class ConfigLoadTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.data_dir = self.root / "data"
        self.data_dir.mkdir()
        patcher = mock.patch.object(u, "_DATA_DIR", str(self.data_dir))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.program_dir = self.root / "program"
        self.program_dir.mkdir()
        get_path_patcher = mock.patch.object(
            u,
            "get_path",
            side_effect=lambda path, **_: str(self.program_dir / path),
        )
        get_path_patcher.start()
        self.addCleanup(get_path_patcher.stop)

    def write_config(self, path: Path, **fields) -> Path:
        lines = [f"{key}: {value!r}" for key, value in fields.items()]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def load(self, **kwargs) -> config.ConfigModel:
        return config.Config(**kwargs).config

    def test_data_dir_config_takes_priority(self):
        self.write_config(self.data_dir / "config.yaml", token="from-data")
        self.write_config(self.program_dir / "config.yaml", token="from-program")

        self.assertEqual(self.load().token, "from-data")

    def test_falls_back_to_program_dir_when_data_dir_has_no_config(self):
        self.write_config(self.program_dir / "config.yaml", token="from-program")

        self.assertEqual(self.load().token, "from-program")

    def test_token_file_falls_back_to_program_dir(self):
        self.write_config(self.data_dir / "config.yaml", token="from-config")
        self.write_config(self.program_dir / "tk.yaml", token="from-legacy-token-file")

        self.assertEqual(self.load().token, "from-legacy-token-file")

    def test_explicit_config_path_has_highest_priority(self):
        self.write_config(self.data_dir / "config.yaml", token="from-data")
        custom = self.write_config(
            self.root / "custom" / "config.yaml",
            token="from-explicit",
        )

        cfg = self.load(config_path=str(custom))

        self.assertEqual(cfg.token, "from-explicit")

    def test_token_file_in_data_dir_is_loaded(self):
        self.write_config(
            self.data_dir / "config.yaml",
            token="from-config",
            command_prefix="?",
        )
        self.write_config(self.data_dir / "tk.yaml", token="from-token-file")

        cfg = self.load()

        self.assertEqual(cfg.token, "from-token-file")
        self.assertEqual(cfg.command_prefix, "?")

    def test_explicit_token_has_highest_priority(self):
        self.write_config(self.data_dir / "config.yaml", token="from-config")
        self.write_config(self.data_dir / "tk.yaml", token="from-token-file")

        self.assertEqual(self.load(token="from-arg").token, "from-arg")

    def test_explicit_token_file_is_loaded(self):
        self.write_config(self.data_dir / "config.yaml", token="from-config")
        self.write_config(self.data_dir / "tk.yaml", token="from-token-file")
        explicit = self.write_config(
            self.root / "custom" / "tk.yaml",
            token="from-explicit-token-file",
        )

        cfg = self.load(token_file=str(explicit))

        self.assertEqual(cfg.token, "from-explicit-token-file")

    def test_missing_explicit_token_file_exits(self):
        self.write_config(self.data_dir / "config.yaml", token="from-config")

        with self.assertRaises(SystemExit) as ctx:
            self.load(token_file=str(self.root / "missing.yaml"))

        self.assertEqual(ctx.exception.code, 1)

    def test_missing_config_file_exits(self):
        with self.assertRaises(SystemExit) as ctx:
            self.load()

        self.assertEqual(ctx.exception.code, 1)

    def test_invalid_config_file_exits(self):
        (self.data_dir / "config.yaml").write_text(
            "token: [unclosed\n", encoding="utf-8"
        )

        with self.assertRaises(SystemExit) as ctx:
            self.load()

        self.assertEqual(ctx.exception.code, 1)

    def test_token_file_without_token_key_keeps_config_token(self):
        self.write_config(self.data_dir / "config.yaml", token="from-config")
        self.write_config(self.data_dir / "tk.yaml", other="x")

        self.assertEqual(self.load().token, "from-config")


class PyprojectIndexTest(unittest.TestCase):
    def test_pypi_is_the_default_index(self):
        text = (ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8")
        indexes = re.findall(r"(?ms)^\[\[tool\.uv\.index\]\]\s*\n(.*?)(?=^\[|\Z)", text)
        defaults = [
            i for i in indexes if re.search(r"(?m)^default\s*=\s*true\s*(?:#.*)?$", i)
        ]

        self.assertEqual(len(defaults), 1)
        self.assertRegex(
            defaults[0], r'(?m)^url\s*=\s*"https://pypi\.org/simple"\s*(?:#.*)?$'
        )

    def test_lock_file_only_uses_official_registry(self):
        text = (ROOT_DIR / "uv.lock").read_text(encoding="utf-8")
        registries = set(re.findall(r'registry = "([^"]+)"', text))

        self.assertTrue(registries)
        self.assertEqual(registries, {"https://pypi.org/simple"})


class ParseArgsTest(unittest.TestCase):
    def parse(self, *argv, env=None):
        clean_env = {
            k: v for k, v in os.environ.items() if not k.startswith("W9DCBOT_")
        }
        clean_env.update(env or {})
        result = subprocess.run(
            [sys.executable, "main.py", "--help", *argv],
            check=False,
            capture_output=True,
            text=True,
            env=clean_env,
            cwd=ROOT_DIR,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return " ".join(result.stdout.split())

    def test_help_mentions_data_dir_fallback_for_config(self):
        output = self.parse()

        self.assertIn("config.yaml in the data directory", output)
        self.assertIn("falling back to the program directory", output)

    def test_help_mentions_data_dir_fallback_for_token_file(self):
        output = self.parse()

        self.assertIn("tk.yaml in the data directory", output)
        self.assertIn("falling back to the program directory", output)

    def test_help_mentions_env_vars(self):
        output = self.parse()

        for name in (
            "W9DCBOT_CONFIG",
            "W9DCBOT_TOKEN_FILE",
            "W9DCBOT_TOKEN",
            "W9DCBOT_DATA_DIR",
        ):
            self.assertIn(name, output)


if __name__ == "__main__":
    unittest.main()
