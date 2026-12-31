import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from compiler import Compiler, run_source
from frogcompile import prepare_generated


class CompilerTests(unittest.TestCase):
    def test_generated_program_runs_without_compiler_or_source(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            generated = prepare_generated('''classobj Main {
                deffunc main() { for(i=0;i<3;i++) { output.print(i); } }
            }''', 'missing-original.frog', folder / 'program.py')
            self.assertFalse((folder / 'compiler.py').exists())
            self.assertFalse((folder / 'frog_frontend.py').exists())
            result = subprocess.run([sys.executable, str(generated)], cwd=folder,
                                    env=dict(os.environ, PYTHONPATH=''),
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '0\n1\n2\n')
            code = generated.read_text()
            self.assertNotIn('Interpreter', code)
            self.assertNotIn('.evaluate(', code)
            self.assertNotIn('.execute(', code)
            self.assertIn('while ', code)

    def test_compiler_instances_can_be_reused(self):
        compiler = Compiler()
        for number in (11, 22):
            source = 'classobj Main { deffunc main() { output.print(' + str(number) + '); } }'
            generated = compiler.compile(source)
            namespace = {'__name__': '_test_'}
            stream = io.StringIO()
            with contextlib.redirect_stdout(stream):
                exec(compile(generated, '<generated>', 'exec'), namespace)
                namespace['run_program']()
            self.assertEqual(stream.getvalue(), str(number) + '\n')

    def test_for_continue_runs_step_and_nested_break_is_local(self):
        source = '''classobj Main { deffunc main() {
            total=0
            for(i=0;i<6;i++) {
                if(i==2) { continue; }
                for(j=0;j<3;j++) {
                    if(j==1) { break; }
                    total+=i
                }
            }
            output.print(total,i,j)
        } }'''
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        self.assertEqual(stream.getvalue(), '13 6 1\n')

    def test_diagnostic_keeps_original_frog_line(self):
        with tempfile.TemporaryDirectory() as folder:
            generated = prepare_generated('classobj Main {\n deffunc main() {\n output.print(1/0)\n }\n}',
                                          'original.frog', Path(folder) / 'program.py')
            result = subprocess.run([sys.executable, str(generated)], cwd=folder,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertIn('original.frog: 第 3 行', result.stderr)
            self.assertNotIn('Traceback', result.stderr)

    def test_filename_entry_is_baked_into_generated_program(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            source = '''File app {deffunc main(){output.print("app");}}
File renamed {deffunc main(){output.print("wrong");}}'''
            generated = prepare_generated(source, 'app.frog', folder / 'renamed.py')
            result = subprocess.run([sys.executable, str(generated)], cwd=folder,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'app\n')
