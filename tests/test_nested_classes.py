import contextlib
import io
import unittest

from frog import FrogError, Parser, run_source, tokenize


class NestedClassTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_empty_nested_class(self):
        classes = Parser(tokenize('classobj a{ classobj b{} }')).parse()
        self.assertEqual(set(classes), {'a', 'a.b'})

    def test_initializers_methods_aliases_and_instance_access(self):
        self.assertEqual(self.output('''
            classobj a {
                classobj b {
                    deffunc init(thisobj, value) { thisobj.value=value; }
                    deffunc add(thisobj, amount) { thisobj.value+=amount; return thisobj.value; }
                }
            }
            classobj Main { deffunc main() {
                x=a.b(value=3)
                output.print(x.add(2))
                Alias=a.b
                output.print(Alias(7).value, a().b(9).value)
                a.b.add(x, 4)
                output.print(x.value)
            } }
        '''), '5\n7 9\n9\n')

    def test_deep_nesting_and_type_identity(self):
        self.assertEqual(self.output('''
            classobj a { classobj b { classobj c {} } }
            classobj other { classobj b {} }
            classobj Main { deffunc main() {
                x=a.b.c()
                output.print(type(x)==a.b.c, type(a.b)==type, a.b!=other.b)
                output.print(type(x).__name__, type(x).__qualname__, type(x).__module__)
                output.print(type(x), type(type(x)())==a.b.c)
            } }
        '''), "true true true\nc a.b.c __main__\n<class '__main__.a.b.c'> true\n")

    def test_class_scope_and_tail_calls(self):
        self.assertEqual(self.output('''
            classobj b { deffunc label() { return "global"; } }
            classobj a {
                classobj b {
                    deffunc init(thisobj) { thisobj.value="nested"; }
                    deffunc loop(n) { if(n==0) { return b(); } return loop(n-1); }
                }
                classobj c { deffunc make() { return b(); } }
                deffunc make() { return b(); }
            }
            classobj Main { deffunc main() {
                output.print(a.make().value, a.c.make().value, a.b.loop(10000).value)
                output.print(b.label())
            } }
        '''), 'nested nested nested\nglobal\n')

    def test_nested_classes_are_not_global_names(self):
        with self.assertRaisesRegex(FrogError, '未定义的变量：b'):
            run_source('classobj a { classobj b {} } classobj Main { deffunc main() { b(); } }')

    def test_nested_class_diagnostics(self):
        for source, message in [
            ('classobj a { classobj b {} classobj b {} }', '重复的类：a.b'),
            ('classobj a { deffunc b() {} classobj b {} }', '类与函数重名'),
            ('classobj a { classobj b {} deffunc b() {} }', '类与函数重名'),
            ('classobj a { classobj b {', '缺少 }'),
        ]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(FrogError, message) as caught:
                    Parser(tokenize(source)).parse()
                self.assertIn('行', str(caught.exception))
