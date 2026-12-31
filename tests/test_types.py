import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from frog import FrogError, run_source


class TypeTests(unittest.TestCase):
    def output(self, body, definitions=''):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source('classobj Main { deffunc main() {' + body + '} }' + definitions)
        return stream.getvalue()

    def test_basic_types_match_python(self):
        values = [('123', 123), ('1.5', 1.5), ('"hello"', 'hello'),
                  ('true', True), ('false', False), ('null', None)]
        for source, value in values:
            with self.subTest(value=source):
                self.assertEqual(self.output(f'output.print(type({source}));'), f'{type(value)}\n')

    def test_type_objects_comparison_and_names(self):
        result = self.output('''
            output.print(type(1)==int, type(1.5)==float, type("a")==str, type(true)==bool)
            output.print(type(true)==int, type(1)=="int", type(false)!=type(0))
            output.print(type(int)==type, type(type)==type, type(type(1))==type)
            output.print(type(null).__name__, type(1).__module__)
        ''')
        self.assertEqual(result, 'true true true true\nfalse false true\ntrue true true\nNoneType builtins\n')

    def test_user_classes_types_aliases_and_constructor(self):
        result = self.output('''
            a=Box(7)
            b=Other()
            T=type(a)
            output.print(T==Box, T==type(Box(1)), T!=Other, type(b)==Other)
            output.print(T.__name__, T.__module__, type(Box)==type)
            output.print(type(a))
            output.print(T(9).value, type(a)(10).value)
        ''', '''
            classobj Box { deffunc init(thisobj,value) { thisobj.value=value; } }
            classobj Other {}
        ''')
        self.assertEqual(result, "true true true true\nBox __main__ true\n<class '__main__.Box'>\n9 10\n")

    def test_type_alias_and_primitive_constructor(self):
        result = self.output('''
            inspect=type
            output.print(inspect(1)==int, type(1)("42"), type(1.0)("2.5"))
            output.print(type("")(123), bool(0), bool(1), str(null))
            output.print(type(null)())
        ''')
        self.assertEqual(result, 'true 42 2.5\n123 false true null\nnull\n')

    def test_functions_and_bound_methods(self):
        result = self.output('''
            box=Box()
            output.print(type(box.method).__name__, type(Box.method).__name__)
            output.print(type(len).__name__, type(output.print).__name__)
        ''', 'classobj Box { deffunc method(thisobj) {} }')
        self.assertEqual(result, 'method function\nbuiltin_function_or_method builtin_function_or_method\n')

    def test_library_types(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).as_posix()
            result = self.output('''
                import time
                from pathlib import Path
                p=Path("DIRECTORY")
                output.print(type(time).__name__, type(Path)==type)
                output.print(type(p).__name__, type(p.iterdir()).__name__, type(p.parts).__name__)
                output.print(type(p.stat()).__name__)
            '''.replace('DIRECTORY', path))
        self.assertEqual(result, f'module true\n{type(Path()).__name__} list tuple\nstat_result\n')

    def test_type_arity_and_keyword_errors(self):
        for expr, error in [('type()', 'type 需要一个参数'),
                            ('type(1,2)', 'type 需要一个参数'),
                            ('type(value=1)', 'type 不接受关键字参数')]:
            with self.subTest(expr=expr):
                with self.assertRaisesRegex(FrogError, error) as caught:
                    self.output('\n' + expr + ';')
                self.assertIn('第 2 行', str(caught.exception))


if __name__ == '__main__':
    unittest.main()
