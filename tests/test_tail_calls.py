import contextlib
import io
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from frog import run_source


class TailCallTests(unittest.TestCase):
    def output(self, source):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            run_source(source)
        return stream.getvalue()

    def test_deep_tail_return(self):
        source = '''
            File demo {
                deffunc total(n, result) {
                    if(n==0) { return result; }
                    return total(n-1, result+n);
                }
                deffunc main() { output.print(total(10000,0)); }
            }
        '''
        self.assertEqual(self.output(source), '50005000\n')

    def test_thisobj_main_repeats_with_independent_local_frames(self):
        source = '''
            classobj Repeater {
                deffunc init(thisobj) { thisobj.count=0; }
                deffunc main(thisobj) {
                    local=1
                    thisobj.count+=local
                    if(thisobj.count<10000) { thisobj.main(); }
                    else { output.print(thisobj.count); }
                }
            }
            File demo { deffunc main() { repeater=Repeater(); repeater.main(); } }
        '''
        self.assertEqual(self.output(source), '10000\n')

    def test_mutual_tail_recursion(self):
        source = '''
            File demo {
                deffunc even(n) {
                    if(n==0) { return true; }
                    return odd(n-1);
                }
                deffunc odd(n) {
                    if(n==0) { return false; }
                    return even(n-1);
                }
                deffunc main() { output.print(even(10000),odd(10000)); }
            }
        '''
        self.assertEqual(self.output(source), 'true false\n')

    def test_implicit_null_is_preserved_through_tail_calls(self):
        source = '''
            File demo {
                deffunc number() { return 42; }
                deffunc implicit() { number(); }
                deffunc explicit() { return implicit(); }
                deffunc main() { output.print(implicit(),explicit()); }
            }
        '''
        self.assertEqual(self.output(source), 'null null\n')

    def test_return_inside_loop_preserves_value_and_keyword_arguments(self):
        source = '''
            File demo {
                deffunc step(n) {
                    while(true) {
                        if(n==0) { return 7; }
                        return step(n=n-1);
                    }
                }
                deffunc main() { output.print(step(10000)); }
            }
        '''
        self.assertEqual(self.output(source), '7\n')

    @unittest.skipIf(sys.platform == 'win32', '此中断检查使用 POSIX SIGINT')
    def test_unbounded_main_keeps_running_until_ctrl_c(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, 'forever.frog')
            script.write_text('File forever { deffunc main() { output.print("tick"); main(); } }')
            output = Path(folder, 'output.txt')
            with output.open('w') as stream:
                process = subprocess.Popen(
                    [sys.executable, str(Path(__file__).resolve().parents[1] / 'frog.py'), str(script)],
                    stdout=stream, stderr=subprocess.PIPE, text=True,
                )
                try:
                    deadline = time.monotonic() + 5
                    while process.poll() is None and output.stat().st_size < 10000 and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertIsNone(process.poll(), '无限尾递归不应自行结束')
                    self.assertGreaterEqual(output.stat().st_size, 10000)
                    process.send_signal(signal.SIGINT)
                    _, error = process.communicate(timeout=5)
                    self.assertEqual(process.returncode, 130, error)
                    self.assertIn('运行已中断', error)
                    self.assertNotIn('递归层数过深', error)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.communicate()


if __name__ == '__main__':
    unittest.main()
