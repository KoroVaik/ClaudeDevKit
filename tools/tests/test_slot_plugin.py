"""dev-kit's scripts/slot_plugin.py: the one way dev-kit finds the plugin of a slot, its command and its data folder."""
import ast
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGINS = Path(__file__).resolve().parents[2] / "plugins"
SOURCE = PLUGINS / "dev-kit" / "scripts" / "slot_plugin.py"
TABLE = "| Slot | Skill | Command | Data |\n|---|---|---|---|\n"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def load(dev_kit):
    """A copy of slot_plugin.py placed in `<dev_kit>/scripts`, loaded as its own module."""
    target = dev_kit / "scripts" / "slot_plugin.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(SOURCE, target)
    spec = importlib.util.spec_from_file_location(f"slot_plugin_{abs(hash(str(target)))}", target)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SlotPluginTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for name in [n for n in os.environ if n.startswith("DEV_KIT_SLOT_") or n in ("RULES_KIT_BIN", "SPEND_KIT_BIN",
                                                                                         "RULES_KIT_DIR")]:
            del os.environ[name]

    # protects: Flow
    def test_repo_layout_finds_command_and_data_by_slot(self):
        plugins = self.tmp / "plugins"
        write(plugins / "dev-kit" / "slots.md", "| Slot | What it must do |\n|---|---|\n| retro | x |\n")
        write(plugins / "addon" / "slots.md", TABLE + "| retro | `addon:retro` | `scripts/r.py` | addon-data |\n")
        write(plugins / "addon" / "scripts" / "r.py", "")
        write(plugins / "addon" / ".claude-plugin" / "plugin.json", '{"name": "addon"}')
        module = load(plugins / "dev-kit")
        self.assertEqual(plugins / "addon", module.folder("retro"))
        self.assertEqual("addon", module.name("retro"))
        self.assertEqual([sys.executable, "-X", "utf8", str(plugins / "addon" / "scripts" / "r.py")], module.command("retro"))
        self.assertEqual(self.tmp / "h" / ".claude" / "addon-data", module.data_dir("retro", home=self.tmp / "h"))
        self.assertIsNone(module.folder("paid-api"))
        self.assertIsNone(module.command("paid-api"))
        self.assertIsNone(module.run("paid-api", ["x"], 5))

    # protects: Flow
    def test_cache_layout_takes_the_newest_version(self):
        market = self.tmp / "market"
        write(market / "dev-kit" / "1.0" / "slots.md", "| Slot | What it must do |\n|---|---|\n")
        for version in ("0.1", "0.2"):
            write(market / "addon" / version / "slots.md", TABLE + f"| paid-api | - | - | data-{version} |\n")
        os.utime(market / "addon" / "0.1" / "slots.md", (1, 1))
        module = load(market / "dev-kit" / "1.0")
        self.assertEqual(market / "addon" / "0.2", module.folder("paid-api"))

    # protects: Rule
    def test_env_overrides_and_old_names_still_work(self):
        # Running setups still set the old per-plugin names; the new name wins over them.
        script = self.tmp / "stub.py"
        write(script, "")
        module = load(self.tmp / "plugins" / "dev-kit")
        os.environ["RULES_KIT_DIR"] = str(self.tmp / "old")
        os.environ["SPEND_KIT_BIN"] = str(script)
        self.assertEqual(self.tmp / "old", module.data_dir("retro"))
        self.assertEqual(str(script), module.command("paid-api")[-1])
        os.environ["DEV_KIT_SLOT_RETRO_DATA"] = str(self.tmp / "new")
        self.assertEqual(self.tmp / "new", module.data_dir("retro"))

    # protects: Rule
    def test_the_add_on_copies_keep_dev_kits_code(self):
        # An add-on that needs another add-on keeps its own copy of the lookup; only the module doc may differ.
        def code(path):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            return ast.dump(ast.Module(body=tree.body[1:], type_ignores=[]))
        for addon in ("rules-kit", "spend-kit", "pc-kit"):
            copy = PLUGINS / addon / "scripts" / "slot_plugin.py"
            self.assertEqual(code(SOURCE), code(copy), addon)
            self.assertTrue(ast.get_docstring(ast.parse(copy.read_text(encoding="utf-8"))).startswith(
                "Copy of dev-kit's scripts/slot_plugin.py, keep equal"), addon)

    # protects: Flow
    def test_the_real_plugins_fill_the_slots_dev_kit_reads(self):
        import importlib
        sys.path.insert(0, str(SOURCE.parent))
        self.addCleanup(sys.path.remove, str(SOURCE.parent))
        module = importlib.import_module("slot_plugin")
        for slot in ("retro", "paid-api", "watcher"):
            self.assertIsNotNone(module.folder(slot), slot)
        self.assertTrue(module.command("retro")[-1].endswith("retro.py"))
        self.assertTrue(module.command("paid-api")[-1].endswith("spend.py"))
        self.assertIsNotNone(module.data_dir("watcher"))


if __name__ == "__main__":
    unittest.main()
