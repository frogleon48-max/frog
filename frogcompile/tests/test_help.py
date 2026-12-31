import contextlib
import io
import unittest

from frog import FrogError, run_source


class HelpTests(unittest.TestCase):
    def output(self, body, definitions=''):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(definitions+'classobj Main { deffunc main() {'+body+'} }')
        return stream.getvalue()

    def test_overview_topics_unknown_and_return_value(self):
        output=self.output('frog.help(); frog.help("topics"); frog.help("missing-topic");')
        self.assertIn('Frog help', output)
        self.assertIn('global', output)
        self.assertIn('json.load', output)
        self.assertIn('No help found', output)
        self.assertTrue(self.output('output.print(frog.help("global"));').endswith('null\n'))

    def test_classes_instances_methods_and_nested_classes(self):
        definitions='''classobj Box {
            classobj Child {}
            deffunc init(thisobj,value) { thisobj.value=value; }
            deffunc get(thisobj) { return thisobj.value; }
        }'''
        output=self.output('frog.help(Box); frog.help(Box(3)); frog.help(Box.get); frog.help("Box.get"); frog.help(Box.Child);',definitions)
        self.assertIn('Help on class Box:',output)
        self.assertIn('init(thisobj, value)',output)
        self.assertIn('Nested classes: Box.Child',output)
        self.assertIn('Box.get(thisobj)',output)
        self.assertIn('Help on class Box.Child:',output)

    def test_imported_libraries_native_functions_and_builtins(self):
        output=self.output('''import json
            from pathlib import Path
            frog.help(json)
            frog.help(json.load)
            frog.help(Path)
            frog.help(type)
            frog.help(output.print)
            import frog as f
            f.help("while")
        ''')
        for expected in ('json.loads','json.load(path','Path(path)','type(value)','output.print','while(condition)'):
            self.assertIn(expected,output)

    def test_bad_arguments_have_locations(self):
        for body,message in [('frog.help(1,2);','最多接受一个参数'),('frog.help(topic="global");','不接受关键字参数')]:
            with self.subTest(body=body):
                with self.assertRaisesRegex(FrogError,message) as caught:
                    self.output(body)
                self.assertIn('行',str(caught.exception))
