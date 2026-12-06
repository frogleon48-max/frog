import contextlib
import io
import unittest

from frog import FrogError, Parser, run_source, tokenize


class GlobalTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_top_level_initialization_and_shared_updates(self):
        self.assertEqual(self.output('''
            count=0
            classobj Other { deffunc add() { global count; count+=2; } }
            classobj Main {
                deffunc read() { return count; }
                deffunc main() {
                    output.print(count)
                    Other.add()
                    output.print(count, read())
                    Other.add()
                    output.print(count)
                }
            }
        '''), '0\n2 2\n4\n')

    def test_creating_globals_and_multiple_names(self):
        self.assertEqual(self.output('''
            classobj Main {
                deffunc create() { global a,b; a=4; b=8; }
                deffunc main() { create(); output.print(a,b); }
            }
        '''), '4 8\n')

    def test_assignment_is_local_without_global(self):
        self.assertEqual(self.output('''
            value=10
            classobj Main {
                deffunc change() { value=99; output.print(value); }
                deffunc main() { change(); output.print(value); }
            }
        '''), '99\n10\n')
        with self.assertRaisesRegex(FrogError, '赋值前'):
            run_source('x=1\nclassobj Main { deffunc main() { output.print(x); x=2; } }')

    def test_declaration_in_unexecuted_branch_is_function_wide(self):
        self.assertEqual(self.output('''
            count=0
            classobj Main {
                deffunc change() { if(false) { global count; } count++; }
                deffunc main() { change(); output.print(count); }
            }
        '''), '1\n')

    def test_global_loop_targets_and_imports(self):
        self.assertEqual(self.output('''
            classobj Main {
                deffunc prepare() {
                    global i,letter,clock
                    import time as clock
                    for(i=0;i<3;i++) {}
                    for(letter in "ab") {}
                }
                deffunc main() { prepare(); output.print(i,letter,clock.time()>0); }
            }
        '''), '3 b true\n')

    def test_live_global_after_nested_call_and_tail_recursion(self):
        self.assertEqual(self.output('''
            count=0
            classobj Main {
                deffunc add(n) {
                    global count
                    if(n==0) { return; }
                    count++
                    return add(n-1)
                }
                deffunc main() { add(10000); output.print(count); }
            }
        '''), '10000\n')

    def test_undefined_global_augmented_assignment(self):
        with self.assertRaisesRegex(FrogError, '未定义的变量：missing'):
            run_source('classobj Main { deffunc main() { global missing; missing++; } }')

    def test_module_control_flow_and_invalid_flow_statements(self):
        self.assertEqual(self.output('''
            count=0
            while(count<3) { count++; if(count==2) { break; } }
            classobj Main { deffunc main() { output.print(count); } }
        '''), '2\n')
        for source in ('return 1', 'break', 'if(true) { continue; }', 'while(false) { return; }'):
            with self.subTest(source=source):
                with self.assertRaisesRegex(FrogError, '只能用在'):
                    Parser(tokenize(source)).parse()

    def test_scope_errors_are_reported_before_execution(self):
        for body, params, message in [
            ('output.print(x); global x;', '', '声明前已使用'),
            ('x=1; global x;', '', '声明前已赋值'),
            ('global x;', 'x', '参数 x'),
            ('if(false) { x=1; } global x;', '', '声明前已赋值'),
            ('import time as x; global x;', '', '声明前已赋值'),
            ('for(x in "a") {} global x;', '', '声明前已赋值'),
        ]:
            source='classobj Main { deffunc unused('+params+') {'+body+'} deffunc main() {} }'
            with self.subTest(body=body):
                with self.assertRaisesRegex(FrogError, message) as caught:
                    Parser(tokenize(source)).parse()
                self.assertIn('行', str(caught.exception))
