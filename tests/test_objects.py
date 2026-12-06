import contextlib
import io
from pathlib import Path
import unittest

from frog import FrogError, run_source


class ObjectTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def program(self, body, methods=''):
        return 'classobj Main { deffunc main() {' + body + '} } classobj Box {' + methods + '}'

    def test_example_and_independent_fields(self):
        source = (Path(__file__).resolve().parents[1] / 'examples/objects.frog').read_text()
        self.assertEqual(self.output(source), '第一个 15\n第二个 0\n第二个 1\n')

    def test_initializer_runs_once_and_returns_instance(self):
        source = self.program('box=Box(7); output.print(box.value);', '''
            deffunc init(self, value) {
                output.print("init")
                self.value=value
                return
            }
        ''')
        self.assertEqual(self.output(source), 'init\n7\n')

    def test_bound_method_alias_unbound_call_and_return_self(self):
        source = self.program('''
            box=Box(2)
            callback=box.add
            callback(3)
            Box.add(box, 4)
            box.add(amount=1).add(2)
            output.print(box.value, box==box.add(0))
        ''', '''
            deffunc init(self, value) { self.value=value; }
            deffunc add(self, amount) { self.value+=amount; return self; }
        ''')
        self.assertEqual(self.output(source), '12 true\n')

    def test_nested_objects_and_private_fields(self):
        source = self.program('''
            a=Box(1)
            b=Box(2)
            a.child=b
            a.child._value++
            output.print(b.get(), a.get())
        ''', '''
            deffunc init(self, value) { self._value=value; }
            deffunc get(self) { return self._value; }
        ''')
        self.assertEqual(self.output(source), '3 1\n')

    def test_attribute_assignment_evaluates_target_once(self):
        source = self.program('''
            b=Box()
            b.child=Box()
            b.get().value+=5
            output.print(b.calls, b.child.value)
        ''', '''
            deffunc init(self) { self.value=0; self.calls=0; }
            deffunc get(self) { self.calls++; return self.child; }
        ''')
        self.assertEqual(self.output(source), '1 5\n')

    def test_class_alias_and_matching_class_variable_name(self):
        source = self.program('''
            Alias=Box
            a=Alias(value=3)
            Box=Box(4)
            output.print(a.value, Box.value)
        ''', 'deffunc init(self, value) { self.value=value; }')
        self.assertEqual(self.output(source), '3 4\n')

    def test_main_with_self_is_initialized(self):
        source = '''
            classobj Main {
                deffunc init(self) { self.value=42; }
                deffunc main(self) { output.print(self.value); }
            }
        '''
        self.assertEqual(self.output(source), '42\n')

    def test_constructor_and_attribute_diagnostics(self):
        cases = [
            ('b=Box();', 'deffunc init(self,x) {}', '需要 1 个参数'),
            ('b=Box(1,x=2);', 'deffunc init(self,x) {}', '参数重复传入'),
            ('b=Box(y=2);', 'deffunc init(self,x) {}', '没有参数'),
            ('b=Box();', 'deffunc init(self) { return 1; }', '不能返回'),
            ('b=Box(); b.value++;', '', '未定义的属性'),
            ('b=Box(); output.print(b.value);', '', '未定义的函数或属性'),
            ('b=3; b.value=1;', '', '只能给 Frog 对象设置属性'),
            ('output.print(self);', '', '未定义的变量：self'),
        ]
        for body, methods, error in cases:
            with self.subTest(body=body, methods=methods):
                with self.assertRaisesRegex(FrogError, error) as caught:
                    run_source(self.program(body, methods))
                self.assertIn('行', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
