import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == 'darwin' and platform.machine() == 'arm64',
                     'Prebuilt native smoke checks target macOS ARM64')
class NativeTests(unittest.TestCase):
    def binary(self, name):
        path = ROOT / 'dist' / (name + '.dist') / name
        if not path.is_file():
            self.skipTest('Build ' + name + ' before running native smoke checks')
        return path

    def test_native_runtime_types_tail_calls_globals_and_libraries(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([str(self.binary('native_smoke'))], cwd=folder,
                                    env=dict(os.environ, PATH='/usr/bin:/bin', PYTHONPATH=''),
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(result.stdout.startswith('10 true\nOuter.Inner\n2 50005000\nFrog 3\ncompiled frog true\ntrue\n'))
            self.assertFalse((Path(folder) / 'native-test.txt').exists())

    def test_relocated_native_binary_needs_no_compiler_or_frog_source(self):
        source = self.binary('fb').parent
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / 'renamed-app'
            shutil.copytree(source, destination, symlinks=True)
            result = subprocess.run([str(destination / 'fb')], cwd=folder,
                                    env=dict(os.environ, PATH='/usr/bin:/bin', PYTHONPATH=''),
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(), ['1','1','2','3','5','8','13','21','34',
                             '55','89','144','233','377','610','987','1597','2584','4181','6765'])

    def test_native_gui_widgets_callback_and_event_loop(self):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run([str(self.binary('gui_smoke'))], cwd=folder,
                                    env=dict(os.environ, PATH='/usr/bin:/bin', PYTHONPATH=''),
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'native GUI OK 1\n')
