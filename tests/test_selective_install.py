import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from shadcn_qt import COLLECTIONS, components


class SelectiveInstallTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.app = Path(temporary.name)
        self.ui = self.app / "ui"

    def cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-m", "shadcn_qt", *args, "--path", str(self.ui)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stdout if ok else result.stderr

    def test_add_preview_diff_and_incremental_edit(self):
        self.assertIn("inputs.py", self.cli("add", "button", "--dry-run"))
        self.assertFalse(self.ui.exists())
        self.cli("add", "button", "button")
        self.assertFalse((self.ui / "catalog.py").exists())
        self.assertFalse((self.ui / "assets/charts.json").exists())
        self.assertTrue((self.ui / "LICENSE").is_file())
        inputs = self.ui / "inputs.py"
        edited = inputs.read_bytes() + b'\nCUSTOM_LABEL = "Save now"\n'
        inputs.write_bytes(edited)
        self.assertIn('+CUSTOM_LABEL = "Save now"', self.cli("diff", "button"))
        self.cli("add", "login-01", "button")
        self.assertEqual(inputs.read_bytes(), edited)
        self.cli("add", "login-01")
        self.isolated("""
from ui.inputs import CUSTOM_LABEL
assert create('button', text=CUSTOM_LABEL).text() == 'Save now'
assert create('login-01', parent=window).parent() is window
try:
    create('input')
except KeyError:
    pass
else:
    raise AssertionError('Unselected widget exposed')
""")

    def test_failures_preserve_destination(self):
        self.assertIn("unknown", self.cli("add", "button", "typo", ok=False).lower())
        self.assertFalse(self.ui.exists())
        self.ui.mkdir()
        (self.ui / "notes.txt").write_text("keep")
        self.cli("add", "button", ok=False)
        self.assertEqual([p.name for p in self.ui.iterdir()], ["notes.txt"])
        self.ui = self.app / "widgets"
        self.cli("add", "button")
        before = (self.ui / "assets/lyra-registry.json").read_bytes()
        outside = self.app / "existing"
        outside.write_text("keep")
        (self.ui / "auth_blocks.py").symlink_to(outside)
        self.cli("add", "login-01", ok=False)
        self.assertEqual(outside.read_text(), "keep")
        self.assertEqual((self.ui / "assets/lyra-registry.json").read_bytes(), before)
        self.assertFalse((self.ui / "assets/block-cover.svg").exists())

    def test_retry_after_interrupted_first_add(self):
        from shadcn_qt.registry import PACKAGE

        program = """
import os, sys
from pathlib import Path
from shadcn_qt import selection
original = selection._contents
def interrupt(source):
    if isinstance(source, Path) and source.name == 'Inter.ttf':
        os._exit(70)
    return original(source)
selection._contents = interrupt
selection.add(Path(sys.argv[1]), ['button'])
"""
        run = subprocess.run([sys.executable, "-c", program, str(self.ui)], check=False)
        self.assertEqual(run.returncode, 70)
        self.assertFalse(self.ui.exists())
        self.cli("add", "button")
        # A crash after publishing a complete new module but before the registry.
        (self.ui / "auth_blocks.py").write_bytes(
            (PACKAGE / "auth_blocks.py").read_bytes()
        )
        self.cli("add", "login-01")

    def test_app_defined_recipes_survive_add_and_appear_in_diff(self):
        self.cli("add", "button")
        manifest = self.ui / "assets/lyra-registry.json"
        state = json.loads(manifest.read_text())
        state["items"]["save"] = {
            **state["items"]["button"],
            "kwargs": {"text": "Save"},
        }
        state["items"]["button"]["kwargs"]["text"] = "Local"
        manifest.write_text(json.dumps(state))
        self.assertIn("button", self.cli("diff", "button"))
        self.assertIn("save", self.cli("diff"))
        self.cli("add", "dialog")
        self.isolated(
            "assert create('save').text() == 'Save'\nassert create('button').text() == 'Local'"
        )

    def test_full_catalogue_runs_from_selected_source(self):
        entries = [e for group in COLLECTIONS for e in components(collection=group)]
        self.cli("add", *(e.slug for e in entries))
        data = [(e.slug, e.example, e.qt_type) for e in entries]
        (self.app / "examples.json").write_text(json.dumps(data))
        self.isolated("""
import json
from pathlib import Path
from PySide6.QtWidgets import QDialog
for slug, options, qt_type in json.loads(Path('examples.json').read_text()):
    widget = create(slug, parent=window, **options)
    assert type(widget).__name__ == qt_type, slug
    assert widget.parent() is window, slug
    if isinstance(widget, QDialog):
        assert widget.isWindow(), slug
""")

    def isolated(self, assertions):
        program = (
            """
import sys
from PySide6.QtWidgets import QApplication, QWidget
from ui import apply_theme, create
app = QApplication([])
window = QWidget()
apply_theme(window, 'dark')
"""
            + assertions
            + "\nassert 'shadcn_qt' not in sys.modules\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", program],
            cwd=self.app,
            env={**os.environ, "PYTHONPATH": "", "QT_QPA_PLATFORM": "offscreen"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
