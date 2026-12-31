"""Logical File modules and statically linked source imports."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from frog import FrogError, run_source


class FileModuleTests(unittest.TestCase):
    def run_program(self, source, files=None, filename='app.frog'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, text in (files or {}).items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                run_source(source, root / filename)
            return output.getvalue()

    def test_multiple_files_and_class_receiver(self):
        self.assertEqual(self.run_program('''File tools {
 classobj Item {
  deffunc init(thisobj, value){thisobj.value=value;}
  deffunc get(thisobj){return twice(thisobj.value);}
 }
 deffunc twice(n){return n*2;}
}
File app {
 import tools as t
 deffunc main(){item=t.Item(4); output.print(item.get());}
}'''), '8\n')

    def test_physical_import_and_from(self):
        self.assertEqual(self.run_program('''import utils
from utils import add as plus
File app { deffunc main(){output.print(utils.add(1,2),plus(3,4));} }
''', {'utils.frog':'File utils {deffunc add(a,b){return a+b;}}'}), '3 7\n')

    def test_source_containing_several_files(self):
        self.assertEqual(self.run_program('''import "lib/bundle.frog" as library
import second
File app { deffunc main(){output.print(library.first.get(),second.get());} }
''', {'lib/bundle.frog': 'File first {deffunc get(){return 1;}} File second {deffunc get(){return 2;}}'}), '1 2\n')

    def test_nested_relative_import_and_imports_alias(self):
        self.assertEqual(self.run_program('''imports "lib/tools.frog" as t
File app {deffunc main(){output.print(t.get());}}
''', {'lib/tools.frog': 'File tools {import helper; deffunc get(){return helper.value();}}',
       'lib/helper.frog': 'File helper {deffunc value(){return 42;}}'}), '42\n')

    def test_initialization_once_and_isolated_globals(self):
        self.assertEqual(self.run_program('''File a {
 n=0
 output.print("init")
 deffunc next(){global n; n++; return n;}
}
File b {n=90; deffunc get(){return n;}}
File app {
 import a
 import a as again
 import b
 deffunc main(){output.print(a.next(),again.next(),b.get());}
}'''), 'init\n1 2 90\n')

    def test_physical_cycle_and_repeated_paths(self):
        self.assertEqual(self.run_program('''import a
import "./a.frog" as again
File app {deffunc main(){output.print(a.get(),again.get());}}
''', {'a.frog':'File a {import b; deffunc get(){return b.value();}}',
       'b.frog':'File b {import a; deffunc value(){return 8;}}'}), '8 8\n')

    def test_recursive_file_entry(self):
        self.assertEqual(self.run_program('''File app {n=0
 deffunc main(){global n; n++; if(n<3){main();} else {output.print(n);}}
}'''), '3\n')

    def test_missing_source(self):
        with self.assertRaisesRegex(FrogError, '找不到源码文件'):
            self.run_program('import "missing.frog"\nFile app {deffunc main(){}}')

    def test_duplicate_file(self):
        with self.assertRaisesRegex(FrogError, '重复'):
            self.run_program('imports "a.frog"\nFile app {deffunc main(){}}',
                             {'a.frog':'File app {deffunc main(){}}'})

    def test_missing_entry_function(self):
        with self.assertRaisesRegex(FrogError, '需要定义'):
            self.run_program('File app {}')

    def test_legacy_entry_imports_file(self):
        self.assertEqual(self.run_program('import util\nclassobj Main {deffunc main(){output.print(util.get());}}',
           {'util.frog':'File util {deffunc get(){return 7;}}'}), '7\n')

    def test_entry_matches_source_filename(self):
        self.assertEqual(self.run_program('''File main {deffunc main(){output.print("wrong");}}
File app {deffunc main(){output.print("app");}}
File other {deffunc main(){output.print("other");}}
'''), 'app\n')

    def test_changing_filename_selects_corresponding_file(self):
        source = 'File first {deffunc main(){output.print(1);}} File second {deffunc main(){output.print(2);}}'
        self.assertEqual(self.run_program(source, filename='first.frog'), '1\n')
        self.assertEqual(self.run_program(source, filename='second.frog'), '2\n')

    def test_mismatched_file_main_is_not_used_as_fallback(self):
        with self.assertRaisesRegex(FrogError, 'File app'):
            self.run_program('File main {deffunc main(){output.print("wrong");}}')

    def test_entry_must_be_declared_in_root_source(self):
        with self.assertRaisesRegex(FrogError, 'File app'):
            self.run_program('import "library.frog"\nFile other {deffunc main(){}}',
                             {'library.frog':'File app {deffunc main(){output.print("wrong");}}'})

    def test_import_does_not_call_dependency_main(self):
        self.assertEqual(self.run_program('import util\nFile app {deffunc main(){output.print(util.get());}}',
            {'util.frog':'File util {deffunc main(){output.print("wrong");} deffunc get(){return 3;}}'}), '3\n')

    def test_unicode_source_name(self):
        self.assertEqual(self.run_program('File 你好 {deffunc main(){output.print("Frog");}}',
                                         filename='你好.frog'), 'Frog\n')

    def test_builtin_library_can_match_entry_name(self):
        self.assertEqual(self.run_program('''import json
File json {deffunc main(){output.print(json.loads("42"));}}
''', filename='json.frog'), '42\n')

    def test_explicit_source_path_can_import_builtin_named_file(self):
        self.assertEqual(self.run_program('''import json
import "json.frog" as custom
File app {deffunc main(){output.print(json.loads("42"),custom.get());}}
''', {'json.frog':'File json {deffunc get(){return 8;}}'}), '42 8\n')
