import os
import contextlib
import errno
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from frogcompile import main, publish_file

CLI = Path(__file__).resolve().parents[1] / 'frogcompile.py'


@unittest.skipIf(os.name == 'nt', 'Temporary shell executables require POSIX')
class CommandTests(unittest.TestCase):
    def test_default_build_is_a_frogout_file_beside_its_source(self):
        with tempfile.TemporaryDirectory(prefix='frogc source ') as folder:
            source = Path(folder) / 'source folder' / 'hello.frog'
            source.parent.mkdir()
            original = 'classobj Main { deffunc main() { output.print("hello"); } }'
            source.write_text(original)
            calls = []

            def backend(command, **kwargs):
                calls.append(command)
                self.assertIn('--mode=onefile', command)
                self.assertIn('--remove-output', command)
                cache = Path(kwargs['env']['NUITKA_CACHE_DIR'])
                cache.mkdir(parents=True, exist_ok=True)
                (cache / 'cached-data').write_text('temporary cache')
                directory = Path(next(arg.split('=', 1)[1] for arg in command if arg.startswith('--output-dir=')))
                filename = next(arg.split('=', 1)[1] for arg in command if arg.startswith('--output-filename='))
                directory.mkdir(parents=True, exist_ok=True)
                binary = directory / filename
                binary.write_text('#!/bin/sh\necho hello\n')
                binary.chmod(0o755)
                return subprocess.CompletedProcess(command, 0)

            with patch('frogcompile.subprocess.run', side_effect=backend), contextlib.redirect_stdout(io.StringIO()):
                status = main([str(source)])
            self.assertEqual(status, 0)
            self.assertEqual(len(calls), 1)
            output = source.with_suffix('.frogout')
            self.assertTrue(output.is_file())
            self.assertTrue(os.access(output, os.X_OK))
            self.assertEqual(source.read_text(), original)
            self.assertFalse((source.parent / 'hello.dist').exists())
            self.assertFalse(Path(calls[0][-1]).parent.exists())
            self.assertFalse((source.parent / '.frog-build').exists())
            self.assertFalse((source.parent / '.nuitka-cache').exists())

    def test_failed_build_keeps_diagnostics_and_previous_executable(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / 'hello.frog'
            source.write_text('classobj Main { deffunc main() {} }')
            output = source.with_suffix('.frogout')
            output.write_text('previous working binary')
            workspace = folder / 'temporary-build'
            workspace.mkdir()

            def backend(command, **kwargs):
                (workspace / 'compiler.log').write_text('failure details')
                raise subprocess.CalledProcessError(3, command)

            with patch('frogcompile.tempfile.mkdtemp', return_value=str(workspace)), \
                    patch('frogcompile.subprocess.run', side_effect=backend), \
                    contextlib.redirect_stderr(io.StringIO()) as error:
                status = main([str(source)])
            self.assertEqual(status, 3)
            self.assertEqual(output.read_text(), 'previous working binary')
            self.assertTrue((workspace / 'compiler.log').exists())
            self.assertIn(str(workspace), error.getvalue())

    def test_keep_build_and_custom_cache_are_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / 'hello.frog'
            source.write_text('classobj Main { deffunc main() {} }')
            custom_cache = folder / 'custom-cache'
            custom_cache.mkdir()
            (custom_cache / 'user-data').write_text('keep me')
            workspaces = []

            def backend(command, **kwargs):
                workspaces.append(Path(command[-1]).parent)
                self.assertEqual(Path(kwargs['env']['NUITKA_CACHE_DIR']), custom_cache)
                native = Path(next(arg.split('=', 1)[1] for arg in command if arg.startswith('--output-dir=')))
                native.mkdir(parents=True, exist_ok=True)
                binary = native / 'hello.frogout'
                binary.write_text('binary')
                return subprocess.CompletedProcess(command, 0)

            with patch.dict(os.environ, {'NUITKA_CACHE_DIR': str(custom_cache)}), \
                    patch('frogcompile.subprocess.run', side_effect=backend), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(source), '--keep-build']), 0)
                self.assertEqual(main([str(source)]), 0)
            self.assertTrue(workspaces[0].exists())
            self.assertFalse(workspaces[1].exists())
            self.assertEqual((custom_cache / 'user-data').read_text(), 'keep me')

    def test_cross_device_publish_preserves_output_and_executable_permission(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'built-program'
            destination = Path(folder) / 'program.frogout'
            source.write_text('#!/bin/sh\necho native\n')
            source.chmod(0o755)
            destination.write_text('old binary')
            original_replace = Path.replace

            def replace(path, target):
                if path == source:
                    raise OSError(errno.EXDEV, 'cross-device move')
                return original_replace(path, target)

            with patch.object(Path, 'replace', replace):
                publish_file(source, destination)
            self.assertEqual(destination.read_text(), '#!/bin/sh\necho native\n')
            self.assertTrue(os.access(destination, os.X_OK))
            self.assertFalse(source.exists())
            self.assertEqual(list(Path(folder).iterdir()), [destination])

    def test_run_accepts_new_frogout_output(self):
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / 'hello.frogout'
            binary.write_text('#!/bin/sh\necho frogout\n')
            binary.chmod(0o755)
            result = subprocess.run([sys.executable, str(CLI), 'run', 'hello'], cwd=folder,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'frogout\n')

    def test_run_finds_native_output_and_preserves_arguments_and_exit_status(self):
        with tempfile.TemporaryDirectory(prefix='frogc commands ') as folder:
            executable = Path(folder) / 'dist/hello.dist/hello'
            executable.parent.mkdir(parents=True)
            executable.write_text('#!/bin/sh\nprintf "native:%s\\n" "$1"\nexit 7\n')
            executable.chmod(0o755)
            result = subprocess.run([sys.executable, str(CLI), 'run', 'hello', 'two words'],
                                    cwd=folder, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 7, result.stderr)
            self.assertEqual(result.stdout, 'native:two words\n')

    def test_run_accepts_dist_directory_and_does_not_execute_frog_source(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'hello.frog'
            source.write_text('#!/bin/sh\necho wrong\n')
            source.chmod(0o755)
            result = subprocess.run([sys.executable, str(CLI), 'run', str(source)],
                                    cwd=folder, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn('wrong', result.stdout)
            executable = Path(folder) / 'dist/hello.dist/hello'
            executable.parent.mkdir(parents=True)
            executable.write_text('#!/bin/sh\necho native\n')
            executable.chmod(0o755)
            result = subprocess.run([sys.executable, str(CLI), 'run', str(executable.parent)],
                                    cwd=folder, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'native\n')
