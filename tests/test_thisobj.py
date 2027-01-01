import contextlib
import io
import unittest

from frog import FrogError, run_source


class ThisobjTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_thisobj_constructor_binding_keywords_and_explicit_class_call(self):
        source = """
            classobj Box {
                deffunc init(thisobj, value) { thisobj.value=value; }
                deffunc add(thisobj, amount) { thisobj.value+=amount; return thisobj; }
            }
            classobj App {
                deffunc init(thisobj) { thisobj.box=Box(value=1); }
                deffunc main(thisobj) {
                    callback=thisobj.box.add
                    callback(amount=2)
                    Box.add(thisobj.box,3)
                    output.print(thisobj.box.value, thisobj.box==thisobj.box.add(0))
                }
            }
            File demo { deffunc main() { app=App(); app.main(); } }
        """
        self.assertEqual(self.output(source), '6 true\n')

    def test_self_is_ordinary_and_string_data_is_unchanged(self):
        self.assertEqual(self.output("""
            classobj Box { deffunc echo(self) { return self; } }
            File demo { deffunc main() {
                output.print(Box().echo("ordinary"), "self", "thisobj")
            } }
        """), 'ordinary self thisobj\n')
        with self.assertRaisesRegex(FrogError, '需要 1 个参数'):
            self.output('classobj Box { deffunc echo(self) {} } File demo { deffunc main() { Box().echo(); } }')

    def test_help_reports_thisobj_signatures(self):
        text=self.output("""
            classobj Box { deffunc init(thisobj) {} deffunc get(thisobj) { return thisobj; } }
            File demo { deffunc main() {
                frog.help("thisobj")
                frog.help(Box)
                frog.help(Box.get)
            } }
        """)
        self.assertIn('init(thisobj)',text)
        self.assertIn('get(thisobj)',text)
        self.assertIn('thisobj.method()',text)
