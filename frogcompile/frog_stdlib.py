"""Native libraries exposed to Frog through explicit namespaces."""

from dataclasses import dataclass
import json
import sys
from pathlib import Path
from types import BuiltinFunctionType
import time


@dataclass
class Namespace:
    members: dict
    native_type: object = None


class InputNamespace(Namespace):
    """Callable input built-in, retaining the existing input.read interface."""

    def __init__(self, function, read):
        super().__init__({'read': read}, native_type=BuiltinFunctionType)
        self.function = function

    def __call__(self, *args, **kwargs):
        return self.function(*args, **kwargs)

    def __str__(self):
        return '<built-in function input>'


class Factory(Namespace):
    def __init__(self, function, members=None):
        super().__init__(members or {})
        self.function = function

    def __call__(self, *args, **kwargs):
        return self.function(*args, **kwargs)


def configure_macos_app(path=None):
    """Set the GUI identity before Tk initializes, and optionally its Dock icon."""
    import ctypes as c

    c.CDLL('/System/Library/Frameworks/AppKit.framework/AppKit')
    objc = c.CDLL('/usr/lib/libobjc.A.dylib')
    objc.objc_getClass.argtypes = [c.c_char_p]
    objc.objc_getClass.restype = c.c_void_p
    objc.sel_registerName.argtypes = [c.c_char_p]
    objc.sel_registerName.restype = c.c_void_p
    send = c.CFUNCTYPE(c.c_void_p, c.c_void_p, c.c_void_p)(('objc_msgSend', objc))
    send_arg = c.CFUNCTYPE(c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p)(('objc_msgSend', objc))
    send_text = c.CFUNCTYPE(c.c_void_p, c.c_void_p, c.c_void_p, c.c_char_p)(('objc_msgSend', objc))
    send_void = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.c_void_p)(('objc_msgSend', objc))
    send_pair = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p)(('objc_msgSend', objc))
    is_kind = c.CFUNCTYPE(c.c_bool, c.c_void_p, c.c_void_p, c.c_void_p)(('objc_msgSend', objc))
    selector = lambda name: objc.sel_registerName(name.encode())
    def string(value):
        return send_text(objc.objc_getClass(b'NSString'), selector('stringWithUTF8String:'),
                         str(value).encode('utf-8'))

    name = string('frog')
    process = send(objc.objc_getClass(b'NSProcessInfo'), selector('processInfo'))
    send_void(process, selector('setProcessName:'), name)
    bundle = send(objc.objc_getClass(b'NSBundle'), selector('mainBundle'))
    # Python's bundle supplies a mutable dictionary. Change only this process's
    # in-memory metadata; never modify the installed Python application.
    for getter in ('infoDictionary', 'localizedInfoDictionary'):
        info = send(bundle, selector(getter))
        if info and is_kind(info, selector('isKindOfClass:'), objc.objc_getClass(b'NSMutableDictionary')):
            for key in ('CFBundleName', 'CFBundleDisplayName'):
                send_pair(info, selector('setObject:forKey:'), name, string(key))
    if path is None:
        return
    text = string(path)
    image = send_arg(send(objc.objc_getClass(b'NSImage'), selector('alloc')),
                     selector('initWithContentsOfFile:'), text)
    if not image:
        raise RuntimeError(f'无法加载 Frog 图标：{path}')
    app = send(objc.objc_getClass(b'NSApplication'), selector('sharedApplication'))
    send_void(app, selector('setApplicationIconImage:'), image)
    send(image, selector('release'))


def path_member(path, name):
    attributes = {'name', 'stem', 'suffix', 'suffixes', 'parent', 'parents', 'parts', 'anchor'}
    methods = {'exists', 'is_file', 'is_dir', 'is_absolute', 'resolve', 'absolute',
               'expanduser', 'joinpath', 'with_name', 'with_suffix', 'relative_to',
               'mkdir', 'rmdir', 'unlink', 'rename', 'replace', 'touch', 'as_posix'}
    if name in attributes or name in methods:
        return getattr(path, name)
    if name == 'read_text':
        return lambda encoding='utf-8': path.read_text(encoding=encoding)
    if name == 'write_text':
        return lambda data, encoding='utf-8': path.write_text(data, encoding=encoding)
    if name == 'read_bytes':
        return path.read_bytes
    if name == 'write_bytes':
        return path.write_bytes
    if name in ('iterdir', 'glob', 'rglob'):
        return lambda *args: list(getattr(path, name)(*args))
    if name == 'stat':
        def stat():
            result = path.stat()
            return Namespace({key: getattr(result, key) for key in
                              ('st_size', 'st_mtime', 'st_atime', 'st_ctime', 'st_mode')},
                             native_type=type(result))
        return stat
    raise RuntimeError(f'Path 没有成员：{name}')


def gui_module():
    # Imported only on `import gui`; text-only programs do not need a display.
    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError as error:
        raise ImportError('GUI 需要带 Tk 支持的 Python；独立发布包已包含 Tk。') from error

    windows = []

    def checked(function):
        def invoke(*args, **kwargs):
            try:
                return function(*args, **kwargs)
            except tk.TclError as error:
                raise RuntimeError(f'GUI 操作失败：{error}') from error
        return invoke

    def raw(widget):
        if not isinstance(widget, Namespace) or '_widget' not in widget.members:
            raise TypeError('需要 GUI 窗口或控件')
        return widget.members['_widget']

    def wrap(widget, is_window=False):
        def set_text(text):
            widget.configure(text=str(text))

        members = {
            '_widget': widget,
            'destroy': widget.destroy,
            'config': widget.configure,
            'configure': widget.configure,
            'after': widget.after,
            'update': widget.update,
            'columnconfigure': widget.columnconfigure,
            'rowconfigure': widget.rowconfigure,
        }
        if not is_window:
            members.update(pack=widget.pack, grid=widget.grid, place=widget.place)
        if isinstance(widget, (tk.Label, tk.Button)):
            members['set_text'] = set_text
        if isinstance(widget, tk.Entry):
            def set_value(text):
                widget.delete(0, tk.END)
                widget.insert(0, str(text))
            members.update(get=widget.get, set=set_value, insert=widget.insert, delete=widget.delete)
        if isinstance(widget, tk.Button):
            members['invoke'] = widget.invoke
        if is_window:
            members.update(title=widget.title, geometry=widget.geometry,
                           mainloop=widget.mainloop, close=widget.destroy,
                           quit=widget.quit, withdraw=widget.withdraw)
        # The raw widget is kept internal for parenting, not exposed as an API.
        return Namespace({key: checked(value) if callable(value) and key != '_widget' else value
                          for key, value in members.items()})

    @checked
    def window(title='frog', width=480, height=320):
        while windows:
            try:
                if windows[0].winfo_exists():
                    break
            except tk.TclError:
                pass
            windows.pop(0)
        if sys.platform == 'darwin' and not windows:
            configure_macos_app()
        root = tk.Tk() if not windows else tk.Toplevel(windows[0])
        root.tk.call('tk', 'appname', 'frog')
        # Keep a Python reference: Tk deletes PhotoImages when they are collected.
        root._frog_icon = tk.PhotoImage(master=root,
                                       file=str(Path(__file__).resolve().parent / 'assets/frog.png'))
        root.iconphoto(True, root._frog_icon)
        if sys.platform == 'darwin':
            configure_macos_app(Path(__file__).resolve().parent / 'assets/frog.png')
        root.title(title)
        root.geometry(f'{int(width)}x{int(height)}')
        windows.append(root)
        return wrap(root, True)

    @checked
    def label(parent, text='', **options):
        return wrap(tk.Label(raw(parent), text=text, **options))

    @checked
    def button(parent, text='', command=None, **options):
        if command is not None and not callable(command):
            raise TypeError('按钮 command 需要函数名，例如 command=on_click，而不是 on_click()')
        return wrap(tk.Button(raw(parent), text=text, command=command, **options))

    @checked
    def entry(parent, **options):
        return wrap(tk.Entry(raw(parent), **options))

    @checked
    def run():
        if not windows:
            raise RuntimeError('请先创建 gui.Window()')
        windows[0].mainloop()

    return Namespace({'Window': window, 'Label': label, 'Button': button, 'Entry': entry,
                      'Frame': checked(lambda parent, **options: wrap(tk.Frame(raw(parent), **options))),
                      'run': run,
                      'showinfo': checked(messagebox.showinfo),
                      'showerror': checked(messagebox.showerror),
                      'askyesno': checked(messagebox.askyesno)})


def load_module(name):
    if name == 'json':
        def load(path, encoding='utf-8'):
            with Path(path).open(encoding=encoding) as stream:
                return json.load(stream)
        return Namespace({'load': load, 'loads': json.loads})
    if name == 'time':
        return Namespace({key: getattr(time, key) for key in
                          ('sleep', 'time', 'monotonic', 'perf_counter', 'strftime',
                           'localtime', 'gmtime', 'ctime')})
    if name == 'pathlib':
        return Namespace({'Path': Factory(Path, {'cwd': Path.cwd, 'home': Path.home})})
    if name == 'gui':
        return gui_module()
    raise ImportError(f'未知模块：{name}；可导入 gui、time、pathlib、os、json')
