"""Check the name seen by another macOS process, as Dock sees it."""

import ctypes
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.install_local import build_macos_runtime


@unittest.skipUnless(sys.platform == 'darwin', 'macOS Dock identity')
class DockIdentityTests(unittest.TestCase):
    def test_runtime_name_seen_outside_the_gui_process(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = build_macos_runtime(Path(sys.executable), Path(directory))
            code = '''import os, tkinter as tk
root = tk.Tk()
root.withdraw()
root.update()
print(os.getpid(), flush=True)
root.after(5000, root.destroy)
root.mainloop()
'''
            process = subprocess.Popen([str(executable), '-u', '-c', code],
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                pid = process.stdout.readline().strip()
                self.assertTrue(pid, 'GUI interpreter did not start')
                ctypes.CDLL('/System/Library/Frameworks/AppKit.framework/AppKit')
                objc = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
                objc.objc_getClass.argtypes = [ctypes.c_char_p]
                objc.objc_getClass.restype = ctypes.c_void_p
                objc.sel_registerName.argtypes = [ctypes.c_char_p]
                objc.sel_registerName.restype = ctypes.c_void_p
                send = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(('objc_msgSend', objc))
                send_pid = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                            ctypes.c_int)(('objc_msgSend', objc))
                send_text = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p,
                                             ctypes.c_void_p)(('objc_msgSend', objc))
                application = send_pid(objc.objc_getClass(b'NSRunningApplication'),
                                       objc.sel_registerName(b'runningApplicationWithProcessIdentifier:'), int(pid))
                name = send(application, objc.sel_registerName(b'localizedName'))
                self.assertEqual(send_text(name, objc.sel_registerName(b'UTF8String')), b'frog')
            finally:
                if process.poll() is None:
                    process.terminate()
                process.communicate(timeout=5)
