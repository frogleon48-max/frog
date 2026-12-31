import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from frog import FrogError, run_source


class LibraryTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_import_alias_and_time_calls(self):
        with patch('frog_stdlib.time.sleep') as sleep:
            output = self.output('''
                import time as clock
                from time import sleep as pause
                classobj Main {
                    deffunc main() {
                        pause(0.25)
                        output.print(clock.time()>0, clock.monotonic()>0)
                        output.print(clock.strftime("%Y", clock.gmtime(0)))
                    }
                }
            ''')
        sleep.assert_called_once_with(0.25)
        self.assertEqual(output, 'true true\n1970\n')

    def test_json_text_and_nested_values(self):
        self.assertEqual(self.output('''
            import json as j
            classobj Main {
                deffunc main() {
                    data=j.loads('{"name":"青蛙","items":[1,true,null,{"x":2.5}]}')
                    output.print(data["name"], data["items"][0], data["items"][1],
                                 data["items"][2], data["items"][3]["x"])
                    output.print(j.loads('false'), j.loads('42'), j.loads('"hello"'))
                }
            }
        '''), '青蛙 1 true null 2.5\nfalse 42 hello\n')

    def test_json_file_and_from_import(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, 'data.json')
            path.write_text('{"name":"青蛙"}', encoding='utf-8')
            source = '''
                from json import load as read
                from pathlib import Path
                classobj Main {
                    deffunc main() {
                        output.print(read("FILE")["name"])
                        output.print(read(Path("FILE"), encoding="utf-8")["name"])
                    }
                }
            '''.replace('FILE', path.as_posix())
            self.assertEqual(self.output(source), '青蛙\n青蛙\n')

    def test_import_inside_function(self):
        self.assertEqual(self.output('''
            classobj Main {
                deffunc main() {
                    import pathlib as paths
                    output.print(paths.Path("hello.txt").stem)
                }
            }
        '''), 'hello\n')

    @unittest.skipUnless(sys.platform == 'darwin' or os.name == 'nt' or os.environ.get('DISPLAY'),
                         'GUI 测试需要桌面显示环境')
    def test_real_gui_widgets_callback_and_event_loop(self):
        source = '''
            import gui
            classobj Handler {
                deffunc init(thisobj) { thisobj.count=0; }
                deffunc clicked(thisobj) { thisobj.count++; output.print("clicked"); }
            }
            classobj Main {
                deffunc main() {
                    window=gui.Window("Frog test", 320, 200)
                    label=gui.Label(window, "test")
                    label.pack()
                    label.set_text("updated")
                    entry=gui.Entry(window)
                    entry.pack()
                    entry.set("你好 Frog")
                    output.print(entry.get())
                    handler=Handler()
                    button=gui.Button(window, "click", command=handler.clicked)
                    button.pack()
                    button.invoke()
                    output.print(handler.count)
                    window.after(150, window.close)
                    window.mainloop()
                    output.print("closed")
                }
            }
        '''
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, 'gui_test.frog')
            script.write_text(source, encoding='utf-8')
            result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / 'frog.py'), str(script)],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, '你好 Frog\nclicked\n1\nclosed\n')

    def test_string_values_are_not_parsed_as_operators(self):
        self.assertEqual(self.output('classobj Main { deffunc main() { output.print("!", "(", "import"); } }'),
                         '! ( import\n')

    def test_paths_keywords_chains_iteration_and_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            # Forward slashes also work as paths on Windows.
            root = Path(directory).as_posix()
            source = '''
                from pathlib import Path
                classobj Main {
                    deffunc main() {
                        folder=Path("ROOT") / "sub" / "nested"
                        folder.mkdir(parents=true, exist_ok=true)
                        file=folder.joinpath("hello.txt")
                        output.print(file.write_text("你好", encoding="utf-8"))
                        output.print(file.read_text(), file.exists(), file.is_file(), folder.is_dir())
                        output.print(file.name, file.stem, file.suffix, file.parent.name)
                        output.print(file.stat().st_size, file.resolve().is_absolute())
                        output.print(folder.glob("*.txt")[0].name)
                        for(item in folder.iterdir()) {
                            output.print(item.name)
                        }
                        renamed=file.rename(file.with_name("new.txt"))
                        output.print(renamed.exists(), file.exists())
                        renamed.unlink()
                        folder.rmdir()
                        folder.parent.rmdir()
                        output.print(Path.cwd().is_dir(), Path.home().is_dir())
                    }
                }
            '''.replace('ROOT', root)
            self.assertEqual(self.output(source),
                             '2\n你好 true true true\nhello.txt hello .txt nested\n'
                             '6 true\nhello.txt\nhello.txt\ntrue false\ntrue true\n')
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_library_errors_have_locations(self):
        for source, message in [
            ('import missing\nclassobj Main { deffunc main() {} }', '未知模块'),
            ('classobj Main { deffunc main() { json.loads("null"); } }', '未定义的变量'),
            ('import json\nclassobj Main { deffunc main() { json.loads("{"); } }', '运算失败'),
            ('import json\nclassobj Main { deffunc main() { json.load("/missing/frog/json"); } }', '运算失败'),
            ('from time import missing\nclassobj Main { deffunc main() {} }', '没有成员'),
            ('classobj Main { deffunc main() { time.sleep(0); } }', '未定义的变量'),
            ('import time\nclassobj Main { deffunc main() { time.sleep(-1); } }', '运算失败'),
            ('from pathlib import Path\nclassobj Main { deffunc main() { Path("/missing/frog/file").read_text(); } }', '运算失败'),
        ]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(FrogError, message) as caught:
                    run_source(source)
                self.assertIn('行', str(caught.exception))

    def test_foreach_control_flow_and_function_reference(self):
        self.assertEqual(self.output('''
            import time
            classobj Main {
                deffunc greet() { output.print("hello"); }
                deffunc main() {
                    callback=greet
                    callback()
                    for(letter in "abcd") {
                        if(letter=="b") { continue; }
                        if(letter=="d") { break; }
                        output.print(letter)
                    }
                }
            }
        '''), 'hello\na\nc\n')


if __name__ == '__main__':
    unittest.main()
