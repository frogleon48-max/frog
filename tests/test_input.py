import contextlib
import io
import unittest
from unittest.mock import patch

from frog import FrogError, run_source


class InputTests(unittest.TestCase):
    def output(self, body, lines):
        source='classobj Main {\n deffunc main() {\n'+body+'\n }\n}'
        stream=io.StringIO()
        with patch('sys.stdin',io.StringIO(lines)),contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_prompt_newline_string_result_and_whitespace(self):
        self.assertEqual(self.output('name=input("输入：\\n"); output.print("["+name+"]",type(name)==str);',
                                     '  Frog  \n'), '输入：\n[  Frog  ] true\n')

    def test_empty_input_alias_and_legacy_read(self):
        self.assertEqual(self.output('\n            empty=input()\n            ask=input\n            value=ask("number:")\n            old=input.read("legacy:")\n            output.print(len(empty),value,old)\n        ', '\n23\nold\n'), 'number:legacy:0 23 old\n')

    def test_callable_input_type_and_import_alias(self):
        self.assertEqual(self.output('\n            from input import read as old_read\n            import input as ask\n            output.print(type(input).__name__,type(input)==type(input.read))\n            output.print(ask(),old_read(),str(input))\n        ', 'new\nold\n'),
                         'builtin_function_or_method true\nnew old <built-in function input>\n')

    def test_eof_and_invalid_arguments_have_callsite_locations(self):
        for expression,message in [('input()', '输入已结束'),
                                   ('input("a","b")', '最多接受一个提示'),
                                   ('input(prompt="a")', '不接受关键字参数'),
                                   ('input.read("a","b")', 'input.read 最多接受')]:
            with self.subTest(expression=expression):
                with self.assertRaisesRegex(FrogError,message) as caught:
                    self.output(expression+';', '')
                self.assertIn('第 3 行',str(caught.exception))

    def test_other_modules_remain_non_callable(self):
        with self.assertRaisesRegex(FrogError,'不可调用'):
            self.output('import json; json();','')
