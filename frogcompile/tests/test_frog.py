import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from frog import FrogError, run_source


class FrogTests(unittest.TestCase):
    def output(self, source):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            run_source(source)
        return output.getvalue()

    def program(self, body, methods=''):
        return 'File demo { deffunc main() {\n' + body + '\n} ' + methods + ' }'

    def test_original_example(self):
        source = (Path(__file__).resolve().parents[1] / 'examples' / 'shili.frog').read_text()
        self.assertEqual(self.output(source), '1\n2\n3\n4\n1\n2\n3\n4\nhappy happy\n3\na\n')

    def test_nested_loops_break_and_continue(self):
        source = self.program('''
            total = 0
            for(i=0; i<5; i++) {
                if(i==1) { continue; }
                for(j=0; j<3; j++) {
                    if(j==2) { break; }
                    total += i;
                }
            }
            output.print(total, i, j);
        ''')
        self.assertEqual(self.output(source), '18 5 2\n')

    def test_recursion_return_and_local_variables(self):
        source = self.program('n=7; output.print(fact(5), n);', '''
            deffunc fact(n) {
                if(n<=1) { return 1; }
                return n * fact(n-1);
            }
        ''')
        self.assertEqual(self.output(source), '120 7\n')

    def test_non_tail_recursion_has_clear_diagnostic(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, 'recursion.frog')
            script.write_text(self.program('main(); output.print("unreachable");').replace('File demo', 'File recursion', 1), encoding='utf-8')
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / 'frog.py'), str(script)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn('递归层数过深，请为递归调用设置停止条件', result.stderr)
            self.assertNotIn('Traceback', result.stderr)
            self.assertNotIn('运算失败', result.stderr)

    def test_precedence_short_circuit_strings_and_comments(self):
        source = self.program('''
            // Ignore this line
            a = 2 + 3 * 4
            /* A multiline
               comment */
            output.print(a, false && missing, true || (1/0), "你好" + 'frog');
            output.print(int("12"), len("frog"), !false, 7%4);
        ''')
        self.assertEqual(self.output(source), '14 false true 你好frog\n12 4 true 3\n')

    def test_else_and_while_continue(self):
        source = self.program('''
            a=0
            while(a<4) {
                a++;
                if(a<3) { continue; }
                else if(a==3) { output.print("three"); }
                else { output.print("four"); }
            }
        ''')
        self.assertEqual(self.output(source), 'three\nfour\n')

    def test_cross_class_calls(self):
        source = self.program('output.print(Math.double(6));')
        source += 'classobj Math { deffunc double(n) { return n*2; } }'
        self.assertEqual(self.output(source), '12\n')

    def test_os_run_shell_output_status_and_redirection(self):
        source = self.program('''
            import os
            output.print("before")
            status=os.run("echo shell-output")
            output.print(status)
            os.run("echo saved > result.txt")
            output.print(os.run("exit 7"))
        ''')
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, 'shell.frog')
            script.write_text(source.replace('File demo', 'File shell', 1), encoding='utf-8')
            result = subprocess.run(
                [sys.executable, str(Path(__file__).resolve().parents[1] / 'frog.py'), str(script)],
                cwd=folder, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.splitlines(),
                             ['before', 'shell-output', '0', str(os.system('exit 7'))])
            self.assertEqual(Path(folder, 'result.txt').read_text().strip(), 'saved')

    def test_os_run_argument_errors(self):
        for call in ('os.run()', 'os.run(123)', 'os.run("echo a", "echo b")'):
            with self.subTest(call=call):
                with self.assertRaisesRegex(FrogError, 'os.run 需要一个字符串参数'):
                    run_source(self.program('import os; ' + call + ';'))

    def test_os_requires_import(self):
        with self.assertRaisesRegex(FrogError, '未定义的变量：os'):
            run_source(self.program('os.run("echo should-not-run");'))

    def test_os_import_aliases(self):
        source = 'import os as system\nfrom os import run as shell\n' + self.program(
            'output.print(system.run("exit 0"), shell("exit 0"));')
        self.assertEqual(self.output(source), '0 0\n')

    def test_local_os_import_does_not_leak(self):
        source = self.program('first(); second();', '''
            deffunc first() { import os; os.run("exit 0"); }
            deffunc second() { os.run("exit 0"); }
        ''')
        with self.assertRaisesRegex(FrogError, '未定义的变量：os'):
            run_source(source)

    def test_object_creation_with_same_variable_and_class_name(self):
        source = self.program('a=1; a=a(); a.a();')
        source += 'classobj a { deffunc a() { output.print("a"); } }'
        self.assertEqual(self.output(source), 'a\n')

    def test_object_alias_arguments_and_method_return(self):
        source = self.program('''
            item=Calculator()
            alias=item
            output.print(alias.add(2,3), use(item), item==alias, item==Calculator())
        ''', 'deffunc use(obj) { return obj.add(4,5); }')
        source += 'classobj Calculator { deffunc add(a,b) { return a+b; } }'
        self.assertEqual(self.output(source), '5 9 true false\n')

    def test_object_errors(self):
        for body, message in [
            ('obj=Box(1);', '不接受参数'),
            ('obj=Box(); obj.missing();', '未定义的函数'),
            ('obj=3; obj.method();', '不是对象'),
        ]:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FrogError, message):
                    run_source(self.program(body) + 'classobj Box {}')

    def test_diagnostics(self):
        for body, message in [
            ('output.print(x);', '未定义的变量'),
            ('output.print(1/0);', '运算失败'),
            ('a=1 a=2;', '分号或换行'),
            ('break;', '只能用在循环中'),
            ('output.print("abc);', '字符串没有结束'),
            ('output.print(int("abc"));', '运算失败'),
            ('x++;', '未定义的变量'),
        ]:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FrogError, message) as caught:
                    run_source(self.program(body))
                self.assertIn('行', str(caught.exception))

    def test_missing_entry_and_wrong_arity(self):
        with self.assertRaisesRegex(FrogError, '找不到入口'):
            run_source('classobj Other {}')
        with self.assertRaisesRegex(FrogError, '需要 1 个参数'):
            run_source(self.program('foo();', 'deffunc foo(x) {}'))


if __name__ == '__main__':
    unittest.main()
