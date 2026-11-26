import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class SourceInstallTests(unittest.TestCase):
    def test_app_can_edit_its_own_source_and_keep_its_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder)
            target = app / "local_ui"
            command = [sys.executable, "-m", "shadcn_qt", "init", str(target)]
            install = subprocess.run(
                command, check=False, capture_output=True, text=True
            )
            self.assertEqual(install.returncode, 0, install.stderr)
            for name in ("LICENSE", "THIRD_PARTY.md", "assets/Inter-LICENSE.txt"):
                self.assertTrue((target / name).is_file(), name)
            inputs = target / "inputs.py"
            inputs.write_text(
                inputs.read_text(encoding="utf-8") + '\nAPP_LABEL = "My app"\n',
                encoding="utf-8",
            )
            again = subprocess.run(command, check=False, capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)
            self.assertIn("already exists", again.stderr)
            env = {**os.environ, "PYTHONPATH": "", "QT_QPA_PLATFORM": "offscreen"}
            program = """
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication
from local_ui import COLLECTIONS, components, create
from local_ui.build_catalog import build
from local_ui import CATALOG_PATH
from local_ui.inputs import APP_LABEL
assert APP_LABEL == 'My app'
assert 'shadcn_qt' not in sys.modules
app = QApplication([])
build(CATALOG_PATH)
for group in COLLECTIONS:
    for entry in components(collection=group):
        widget = create(entry.slug, **entry.example)
        assert type(widget).__name__ == entry.qt_type, entry.slug
assert 'shadcn_qt' not in sys.modules
"""
            run = subprocess.run(
                [sys.executable, "-c", program],
                cwd=app,
                env=env,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)

    def test_core_widgets_can_run_without_charts_module(self):
        program = """
import sys
sys.modules['PySide6.QtCharts'] = None
from PySide6.QtWidgets import QApplication
from shadcn_qt import components, create
app = QApplication([])
assert len(components(collection="Charts")) == 68
assert create('button', text='Save').text() == 'Save'
assert create('chart-pie-simple').plot
"""
        run = subprocess.run(
            [sys.executable, "-c", program], check=False, capture_output=True, text=True
        )
        self.assertEqual(run.returncode, 0, run.stderr)
