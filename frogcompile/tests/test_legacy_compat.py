"""Compatibility-only coverage for the pre-File classobj Main entry.

Normal language tests use File entries. These cases intentionally retain the
old spelling so existing user programs remain covered.
"""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from frog import run_source


class LegacyCompatibilityTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source, 'legacy.frog')
        return stream.getvalue()

    def run_program(self, source, files=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, content in (files or {}).items():
                (root / name).write_text(content)
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                run_source(source, root / 'legacy.frog')
            return stream.getvalue()

    def test_legacy_main_with_thisobj_is_initialized(self):
        source = '''
            classobj Main {
                deffunc init(thisobj) { thisobj.value=42; }
                deffunc main(thisobj) { output.print(thisobj.value); }
            }
        '''
        self.assertEqual(self.output(source), '42\n')


    def test_legacy_entry_imports_file(self):
        self.assertEqual(self.run_program('import util\nclassobj Main {deffunc main(){output.print(util.get());}}',
           {'util.frog':'File util {deffunc get(){return 7;}}'}), '7\n')

