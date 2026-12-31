import contextlib
import io
import unittest

from frog import FrogError, run_source


class ConditionTests(unittest.TestCase):
    def output(self, body, methods=''):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source('classobj Main { deffunc main() {' + body + '} ' + methods + '}')
        return stream.getvalue()

    def test_fibonacci_with_comma_conditions(self):
        output = self.output('''
            a=1
            b=1
            while(a<1000,b<1000) {
                output.print(a)
                a=a+b
                output.print(b)
                b=b+a
            }
        ''')
        self.assertEqual(output.splitlines(),
                         ['1', '1', '2', '3', '5', '8', '13', '21', '34',
                          '55', '89', '144', '233', '377', '610', '987'])

    def test_while_requires_every_condition(self):
        self.assertEqual(self.output('''
            a=0
            b=0
            while(a<5,b<2) { a++; b++; }
            output.print(a,b)
        '''), '2 2\n')

    def test_short_circuit_and_multiple_conditions(self):
        self.assertEqual(self.output('''
            if(false,missing) { output.print("wrong"); }
            if(true,
                1<2,
                3<4) { output.print("yes"); }
        '''), 'yes\n')

    def test_for_condition_and_nested_function_arguments(self):
        self.assertEqual(self.output('''
            for(i=0;i<5,less(i,2);i++) { output.print(i); }
            if(less(1,2),less(2,3)) { output.print("ok"); }
        ''', 'deffunc less(a,b) { return a<b; }'), '0\n1\nok\n')

    def test_missing_condition_after_comma(self):
        with self.assertRaisesRegex(FrogError, '需要表达式'):
            self.output('while(true,) {}')


if __name__ == '__main__':
    unittest.main()
