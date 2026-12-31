"""Version 2 range, release identity, and executable example coverage."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import unittest
from frog import FrogError, run_source
from frog_help import VERSION

ROOT = Path(__file__).resolve().parents[1]


class VersionTwoTests(unittest.TestCase):
    def output(self, body):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source('File demo { deffunc main(){\n' + body + '\n}}', 'demo.frog')
        return stream.getvalue()

    def test_range_forms_and_exclusive_stop(self):
        self.assertEqual(self.output('for(i in range(3)){output.print(i);} for(i in range(2,5)){output.print(i);}'),
                         '0\n1\n2\n2\n3\n4\n')

    def test_range_steps_empty_and_descending(self):
        self.assertEqual(self.output('for(i in range(5,0,-2)){output.print(i);} for(i in range(0)){output.print("wrong");} for(i in range(5,0)){output.print("wrong");}'), '5\n3\n1\n')

    def test_range_is_lazy_indexable_and_has_python_type(self):
        self.assertEqual(self.output('r=range(1000000000000); output.print(len(r),r[999999999999],type(r)==range,type(range)==type);'),
                         '1000000000000 999999999999 true true\n')

    def test_range_alias_and_boolean_integer_arguments(self):
        self.assertEqual(self.output('sequence=range; output.print(len(sequence(true,4)),str(sequence(3)));'),
                         '3 range(0, 3)\n')

    def test_range_invalid_arguments_have_callsite(self):
        for expression in ['range()', 'range(1,2,3,4)', 'range(1,2,0)', 'range(1.5)', 'range("3")', 'range(stop=3)']:
            with self.subTest(expression=expression):
                with self.assertRaises(FrogError) as caught:
                    self.output(expression)
                self.assertIn('range',str(caught.exception))
                self.assertIn('第 2 行',str(caught.exception))

    def test_version_and_range_help(self):
        self.assertEqual(self.output('output.print(frog.version);'), VERSION+'\n')
        self.assertIn('range(start, stop[, step])',self.output('frog.help(range);'))
        self.assertIn(VERSION,self.output('frog.help("frog.version");'))

    def test_version_command_does_not_require_source_file(self):
        cli = 'frogcompile.py' if (ROOT/'frogcompile.py').exists() else 'frog.py'
        result = subprocess.run([sys.executable,str(ROOT/cli),'--version'],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn(VERSION,result.stdout)
        self.assertEqual(result.stderr,'')

    def test_v2_example(self):
        path=ROOT/'examples/v2_smoke.frog'
        stream=io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(path.read_text(),path)
        self.assertEqual(stream.getvalue(),'Frog '+VERSION+'\n5\n15\n16 true\n3\n2\n1\n')
