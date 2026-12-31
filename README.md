# Frog

Version **2.0.0** · [Release notes and migration](CHANGELOG.md)

Check the installed version with `frog --version` or `frogc --version`.

English | [简体中文](README.zh-CN.md)

![Frog icon](assets/frog.png)

Frog is an interpreted programming language implemented in Python. It uses braces, `classobj` for classes, and `deffunc` for functions. The interpreter requires Python 3.9+ and uses only the standard library. Running GUI programs from source requires a Python installation with Tk support.

Frog is open source under the [MIT license](LICENSE). Download the standalone package from [GitHub Releases](https://github.com/frogleon48-max/frog/releases/latest). The current binary supports **macOS Apple Silicon (ARM64)** and does not require Python.

## Quick start

Download `frog.zip`, extract it, and open a terminal in the extracted directory:

```sh
./frog shili.frog
./frog examples/counter.frog
./frog examples/nested_classes.frog
```

On macOS, you can also move `frog.app` into Applications, open it to select a `.frog` file, or drag a file onto the app. Programs run in Terminal.

To run from source, use the project directory:

```sh
python3 frog.py examples/shili.frog
```

The `shili.frog` example prints:

```text
1
2
3
4
1
2
3
4
happy happy
3
a
```

Check syntax without executing the program:

```sh
python3 frog.py --check examples/shili.frog
```

Run the tests with `python3 -m unittest -v`. Errors include the filename, line, and column, and return a nonzero exit code.

## Project structure

```text
frog/
├── frog.py                 # CLI, parser, and interpreter
├── frog_stdlib.py          # Built-in libraries
├── README.md               # English documentation
├── README.zh-CN.md         # Chinese documentation
├── LICENSE                 # MIT license
├── THIRD_PARTY_NOTICES.md   # Third-party license information
├── assets/                 # Application and GUI icons
├── examples/               # Frog example programs
├── tests/                  # Automated tests
├── editor/                 # VS Code extension and packaging tool
├── scripts/                # Build and local installation scripts
├── third_party/            # Bundled runtime license notices
├── dist/                   # Generated standalone executable and macOS app
├── releases/               # Generated ZIP and VSIX downloads
│   └── archive/            # Older local builds
├── build/                  # Generated PyInstaller build files
└── .vscode/                # Project syntax color settings
```

## Install the global command

If Python is installed, run this from the project directory:

```sh
python3 scripts/install_local.py
```

The installer copies the interpreter into the current Python installation's `lib/frog-language/` directory and installs a `frog` launcher beside the Python command. If that directory is on `PATH`, you can run a program from any directory:

```sh
frog /path/to/your/program.frog
```

The installed command uses a separate source snapshot, so moving the project does not break it. Run the installer again after changing the interpreter. This installer supports macOS and Linux; Python must remain available and its installation directory must be writable.

On macOS, the launcher uses a dedicated `frog.app` runtime so the Dock identifies the application as `frog`. This avoids the extraction overhead of a PyInstaller single-file executable. Use the standalone release for computers without Python.

## Language basics

For `hello.frog`, execution starts at `File hello` → `main()`. The File name must match the source filename. Classes use `classobj`, functions use `deffunc`, and blocks use braces. Statements may end with a newline or a semicolon; the last semicolon before `}` is optional. The three parts of a C-style `for` loop must be separated by semicolons.

```text
classobj Main {
    deffunc main() {
        output.print("Hello, Frog!")
        for(i=1; i<=5; i++) {
            output.print(square(i));
        }
    }

    deffunc square(x) {
        return x * x;
    }
}
```

- Assignment creates a variable local to the current function. Blocks share that function's variables; each function call has its own variables.
- Values include integers, floating-point numbers, single- or double-quoted strings, `true`, `false`, and `null`. Identifiers may include Chinese characters.
- Operators include `+ - * / %`, `== != < <= > >=`, `&& || !`, and parentheses. `/` performs ordinary division. `&&` and `||` short-circuit and return booleans.
- Assignment operators include `=`, `+=`, `-=`, `*=`, `/=`, and `%=`. Increment and decrement are supported as standalone statements: `i++`, `i--`.
- Control flow includes `for`, `while`, `if / else if / else`, `break`, `continue`, and `return`.
- Tail calls such as a final `main()` or `return other(...)` do not grow the Python call stack. Methods and mutual tail recursion are supported. An endless tail call can run until interrupted with Ctrl+C. Non-tail recursion, such as `return 1 + f()`, still uses the call stack.
- Comma-separated conditions in `while`, `if`, and the condition part of `for` mean AND, with left-to-right short-circuiting. For example, `while(a<1000,b<1000)` is equivalent to `while((a<1000) && (b<1000))`. Commas in function calls still separate arguments.
- Call a function in the same class with `square(3)`, or another class's function with `Math.square(3)`. Recursion is supported.
- `output.print(a, b)` separates values with spaces and adds a newline. Boolean values display as `true` and `false`; null displays as `null`.
- `input()` or `input("Prompt: ")` reads one line as a string; `input.read(...)` remains supported.
- `int(x)`, `float(x)`, `str(x)`, `bool(x)`, and `len(x)` provide conversions and length queries for supported values.
- `type(x)` returns a type object that can be printed, compared, and inspected.
- Comments use `// comment`, `# comment`, or `/* block comment */`.
- String escapes include `\n`, `\t`, `\r`, `\\`, `\"`, and `\'`.

Frog parses and executes its own syntax without Python's `eval` or `exec`. Inheritance and array literals are not currently supported.

## Global variables

Assign variables at the top level to initialize program-wide values. A function can read globals directly. To assign to them, declare `global` before using or assigning the name:

```text
count = 0
classobj Main {
    deffunc add() {
        global count
        count++
    }
    deffunc main() {
        add()
        add()
        output.print(count)  // 2
    }
}
```

`global a, b` declares multiple names and applies to the whole function, including declarations inside conditionals or loops. Assignment can create a previously undefined global. Without `global`, assignment creates a local variable; reading that local before assignment is an error. A parameter cannot also be global. Other functions see global updates immediately, including during recursive calls. See [examples/global.frog](examples/global.frog).

## Built-in help

`frog` is available without importing. Use these calls inside `main()` or another function:

```text
frog.help()              // Overview
frog.help("global")      // Language feature
frog.help("topics")      // All documented topics
frog.help("json.load")   // Library function
frog.help(Person)        // Class and method signatures
frog.help(Person.method) // Function signature
```

Imported module objects and functions, instances, and type objects are also accepted, such as `frog.help(json)` or `frog.help(int)`. Help prints to the terminal and returns `null`; it does not open Python's interactive pager. See [examples/help.frog](examples/help.frog).

## Type inspection

`type(x)` follows Python's single-argument type inspection:

```text
output.print(type(123))           // <class 'int'>
output.print(type(3.14))          // <class 'float'>
output.print(type("hello"))       // <class 'str'>
output.print(type(true))          // <class 'bool'>
output.print(type(null))          // <class 'NoneType'>
output.print(type(123) == int)    // true
output.print(type(true) == int)   // false
output.print(type(true) == bool)  // true
```

For an instance `p` of `classobj Person`, `type(p) == Person` is true. Its type prints as `<class '__main__.Person'>`, with `__name__` equal to `Person` and `__module__` equal to `__main__`.

Type objects can be assigned and called: `T = type(p); copy = T(...)` constructs another instance and calls `init`. The built-ins `int`, `float`, `str`, `bool`, and `type` are also type objects.

Only one positional argument is supported by `type(x)`. Python's three-argument dynamic class creation is not supported. Compare types with `==` or `!=`. See [examples/types.frog](examples/types.frog).

## Objects

Construct an object with `ClassName()` and call a method with `object.method(...)`:

```text
classobj a {
    deffunc a() {
        output.print("a")
    }
}

classobj Main {
    deffunc main() {
        a = a()
        a.a()
    }
}
```

This prints `a`. A variable may have the same name as a class. Construction does not automatically call a method with the class's name: `a()` creates the object, and `a.a()` invokes the method.

Classes without `init` do not accept constructor arguments. Objects can be assigned to other variables, passed to functions, or returned from functions. Calls through a class, such as `ClassName.method(...)`, remain supported.

### Nested classes

Classes may contain other classes, at multiple levels:

```text
classobj a {
    classobj b {}
}
classobj Main {
    deffunc main() {
        obj = a.b()
        output.print(type(obj) == a.b)
    }
}
```

Inner classes support `init`, `thisobj`, fields, and methods. Construct one with `a.b()` or through an outer instance with `outer.b()`. An outer instance is not automatically passed to the inner class. Aliases also work: `B = a.b; item = B()`.

Methods in the enclosing class or its nested classes can refer to the inner class directly as `b()`. Outside that scope, use `a.b()`. Different outer classes may each contain a class named `b`, but a nested class and a method cannot share a name within the same class.

For an `a.b` instance, `type(obj).__name__` is `b` and `type(obj).__qualname__` is `a.b`. See [examples/nested_classes.frog](examples/nested_classes.frog).

### init and thisobj

The receiver parameter is now named `thisobj`, replacing the former `self`. Update existing Frog source and recompile existing `.frogout` files. `self` is an ordinary parameter and is no longer auto-bound. See [examples/thisobj.frog](examples/thisobj.frog).


`init` is Frog's equivalent of Python's `__init__` and runs once during construction. If a method's first parameter is `thisobj`, calls through an instance automatically supply that instance.

```text
classobj Person {
    deffunc init(thisobj, name) {
        thisobj.name = name
        thisobj.age = 0
    }
    deffunc birthday(thisobj) {
        thisobj.age++
        output.print(thisobj.name, thisobj.age)
    }
}

classobj Main {
    deffunc main() {
        person = Person("Alex")
        person.birthday()
        person.name = "Sam"
        person.birthday()
    }
}
```

This prints `Alex 1` and `Sam 2`. Each instance has independent fields. Supported operations include `thisobj.x`, `obj.x`, `thisobj.x += 1`, `thisobj.x++`, nested field access, and `thisobj.other_method()`.

`init` may finish early with `return` or `return null`, but cannot return another value. Constructors and ordinary Frog functions support keyword arguments, such as `Person(name="Alex")`.

Bound methods can be saved as callbacks: `callback = person.birthday; callback()`. GUI callbacks may use `command=thisobj.clicked`. An explicit call through the class can supply the instance: `Person.birthday(person)`.

Methods without a first parameter named `thisobj` retain their original calling behavior. The legacy classobj Main entry also supports `main(thisobj)`: Frog creates a `Main` instance and calls its no-argument initializer first.

See [examples/objects.frog](examples/objects.frog) and [examples/gui_self.frog](examples/gui_self.frog).

## User input

`input()` is available without importing. Pass an optional prompt, including `\n` for a newline:

```text
classobj Main {
    deffunc main() {
        i = input("Input: \n")
        output.print("Hello, " + i)
    }
}
```

The result is a string with the trailing line ending removed. Use `int(input(...))`
for integer input. Empty input returns an empty string; end-of-input reports a
Frog error. `input.read(...)` remains available. See [examples/input.frog](examples/input.frog).

## Imports

The built-in modules are `gui`, `time`, `pathlib`, `os`, and `json`. Import them at the top level or inside a function:

```text
import time
import pathlib as paths
from pathlib import Path
from time import sleep as pause
```

Top-level imports are available to all functions. Imports inside a function are local to that call. All five modules require an explicit import; `output`, `input`, and `frog` are available without importing.

Importing other `.frog` files, arbitrary Python modules, or third-party Python packages is not currently supported.

## os library

```text
import os
classobj Main {
    deffunc main() {
        status = os.run("echo hello")
        output.print(status)
    }
}
```

`os.run(command)` behaves like Python's `os.system`: it runs a string through the system shell synchronously, displays its output, and returns the system status. Shell pipes and redirection are supported. The working directory is the interpreter's starting directory.

On macOS and Linux, the return value is the encoded wait status; for example, `exit 7` returns `1792`. Windows returns the shell's status value.

## json library

```text
import json
classobj Main {
    deffunc main() {
        data = json.loads('{"name":"Frog","numbers":[1,2,3],"ready":true}')
        output.print(data["name"], data["numbers"][0], data["ready"])
        // Read a file: data = json.load("data.json")
    }
}
```

`json.loads(text)` parses JSON text. `json.load(path, encoding="utf-8")` reads a file directly; the path can be a string or a pathlib `Path`. Relative paths use the current working directory. Aliases and `from json import load` are supported.

Access object entries with `data["key"]` and array entries with `data[0]`, or iterate over arrays with `for`. JSON booleans and null become Frog's corresponding values. File and JSON parsing errors report the source location.

## time library

```text
import time
classobj Main {
    deffunc main() {
        start = time.perf_counter()
        time.sleep(0.1)
        output.print(time.strftime("%Y-%m-%d %H:%M:%S"))
        output.print("Elapsed:", time.perf_counter() - start)
    }
}
```

Supported functions are `sleep` (seconds), `time` (Unix timestamp), `monotonic`, `perf_counter`, `strftime`, `localtime`, `gmtime`, and `ctime`. Arguments follow the corresponding Python functions. For example, `time.strftime("%Y", time.gmtime(0))` returns `1970`.

## pathlib library

```text
from pathlib import Path
classobj Main {
    deffunc main() {
        folder = Path("data")
        folder.mkdir(parents=true, exist_ok=true)
        file = folder / "hello.txt"
        file.write_text("Hello Frog", encoding="utf-8")
        output.print(file.read_text())
        output.print(file.name, file.parent, file.stat().st_size)
        for(item in folder.glob("*.txt")) {
            output.print(item.resolve())
        }
    }
}
```

Use `Path(...)`, `Path.cwd()`, and `Path.home()`. Paths support joining with `/`, chained calls, keyword arguments, iteration over returned path lists, and indexing with `[0]`. Relative paths use the working directory at interpreter startup.

- Attributes: `name`, `stem`, `suffix`, `suffixes`, `parent`, `parents`, `parts`, `anchor`.
- Queries: `exists()`, `is_file()`, `is_dir()`, `is_absolute()`, `stat()`.
- Path operations: `resolve()`, `absolute()`, `expanduser()`, `joinpath()`, `with_name()`, `with_suffix()`, `relative_to()`, `as_posix()`.
- Reading and writing: `read_text()` and `write_text()` default to UTF-8 and accept `encoding`; `read_bytes()` and `write_bytes()` are also available.
- File operations: `mkdir()`, `touch()`, `unlink()`, `rmdir()`, `rename()`, `replace()`.
- Traversal: `iterdir()`, `glob()`, and `rglob()` return iterable path lists.
- `stat()` attributes: `st_size`, `st_mtime`, `st_atime`, `st_ctime`, `st_mode`.

This is a subset of Python's pathlib API. Interfaces not listed here are not currently supported.

## GUI library

The GUI library uses Tk and provides windows, labels, buttons, entries, frames, and message boxes.

```text
import gui
classobj Main {
    deffunc clicked() {
        gui.showinfo("Hello", "Hello from Frog!")
    }
    deffunc main() {
        window = gui.Window("Frog", 480, 320)
        label = gui.Label(window, "Welcome to Frog")
        label.pack(pady=20)
        button = gui.Button(window, "Click me", command=clicked)
        button.pack()
        window.mainloop()
    }
}
```

Run the full examples with `./dist/frog examples/gui.frog` or `python3 frog.py examples/gui.frog`. The counter in [examples/counter.frog](examples/counter.frog) has buttons for adding and subtracting 1, 5, 10, 50, and 100.

- Creation: `gui.Window(title, width, height)`, `gui.Label(parent, text)`, `gui.Button(parent, text, command=callback)`, `gui.Entry(parent)`, `gui.Frame(parent)`.
- Layout: `pack(...)`, `grid(...)`, and `place(...)` accept Tk keyword arguments such as `pady`, `padx`, `row`, and `column`.
- Windows and widgets support `columnconfigure(column, weight=1)` and `rowconfigure(row, weight=1)` for grid resizing.
- Labels and buttons: `set_text(text)`. Entries: `get()`, `set(text)`, `insert(index, text)`, `delete(first, last)`.
- Common methods: `config(...)` / `configure(...)`, `destroy()`, `update()`, `after(milliseconds, callback)`.
- Window methods: `title(text)`, `geometry("480x320")`, `mainloop()`, `close()`, `quit()`, `withdraw()`.
- Buttons: `invoke()` triggers the callback.
- Message boxes: `gui.showinfo(title, message)`, `gui.showerror(title, message)`, `gui.askyesno(title, message)`.
- `gui.run()` also starts the event loop. Pass the callback itself, such as `command=clicked`, without `()`.

A long `time.sleep` inside a callback blocks the interface. Use `window.after(1000, callback)` for scheduled GUI actions. Source execution requires Tk-enabled Python; standalone releases include Tk.

## VS Code support

Install `frog-language-2.0.0.vsix` from the release downloads or your local `releases/` directory. Open the extensions panel's `…` menu and choose **Install from VSIX...**. Reopen a `.frog` file; the language mode should be **Frog**.

The extension includes syntax highlighting, bracket completion, comment shortcuts, indentation, file icons, and the **Frog Green** color theme.

- Editor background: `#10231A`; main text: `#D8ECDD`.
- `if`, `while`, `import`, `from`, and `as`: `#C586C0`.
- Other keywords, including `deffunc`, `classobj`, and `return`: `#FF7C72`.

Strings, comments, numbers, function names, and class names also have highlighting. Choose **Frog Green** in other projects to use the supplied colors. The extension can be shared with VS Code users on Windows, macOS, and Linux. It is not required to execute Frog programs.

Rebuild the extension with `python3 editor/package_vscode.py`.

## Icons and the macOS app

The original artwork is `frog.png`. Smaller copies are used by the GUI and VS Code extension. `assets/frog.icns` is the macOS icon, and `assets/frog.ico` is the Windows icon.

`gui.Window()` automatically uses the Frog icon, including the runtime Dock icon on macOS. The installed global `frog` command uses a dedicated app runtime so the Dock's hover label is `frog`. Direct execution with `python3 frog.py` may still show Python as the host application; use `frog program.frog` for the dedicated runtime.

The macOS ZIP includes `frog.app`. Move it into Applications, double-click it to select a program, or drag a `.frog` file onto it. The app runs the program in Terminal. Allow it to control Terminal when prompted.

To associate `.frog` files in Finder, select a file, choose **Get Info → Open with → frog → Change All**. The VS Code file icon depends on whether the active file icon theme allows language-provided icons.

Icon generation uses Pillow, which is only a build dependency. Users of the standalone release do not need Pillow or Python.

## Build and distribute

Install the build dependencies, then build from the project directory:

```sh
python3 -m pip install -r requirements-build.txt
python3 scripts/build_release.py
```

The script generates the standalone executable at `dist/frog` (`dist/frog.exe` on Windows), the macOS `frog.app` where applicable, the latest VS Code extension, and `releases/frog.zip`.

The ZIP contains the executable, app, icons, published examples, extension, both language versions of the documentation, and a complete `source/` directory with the project and build scripts. It also contains the MIT license and third-party runtime notices. Local drafts, caches, build logs, and environment configuration are excluded.

Binaries only support the operating system and processor architecture used to build them. The current release targets macOS Apple Silicon (ARM64). Build separately for other platforms. On Windows, a Windows-built executable is run with `.\frog.exe shili.frog`.

For third-party license information, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## File modules and source imports

Name the entry File after the source filename: `hello.frog` runs
`File hello { deffunc main() { ... } }`. Matching is case-sensitive and excludes
the `.frog` suffix. With multiple File blocks, only the matching block's `main()`
is called; a mismatched `File main` is not a fallback. Imported files never have
their `main()` called automatically. Sources without File blocks can still use
the legacy `classobj Main` entry. One `.frog` source may declare multiple
`File` blocks, each containing functions, classes, imports, and initialization
statements. Each File has its own globals; `global` writes to that File.

Save as `module_main.frog`:

```frog
import modules
File module_main {
    deffunc main() {
        output.print(modules.add(2, 3))
        item = modules.Item("Frog")
        output.print(item.get())
    }
}
```

See `examples/modules.frog` and `examples/module_main.frog`.
`import modules` uses an already declared `File modules`, or loads `modules.frog`
relative to the importing source. `import "lib/tools.frog" as tools` and the
compatibility spelling `imports "lib/tools.frog" as tools` also load source.
`from modules import add as plus` selects a member. Built-in imports still work.
When a source contains a File matching its filename, that File is exposed directly;
otherwise its namespace exposes each declared File and top-level class.
Imported File blocks initialize once, before use. Circular imports can reference
already declared functions/classes, but must not read not-yet-initialized variables.
File and qualified class names must be unique across linked sources. Dependencies
are resolved before execution, including imports inside functions. Native builds
include all imported sources; the resulting executable needs no `.frog` files.

Built-in names such as `json` and `gui` keep their library meaning in bare
imports, even in `json.frog` / `gui.frog`. To import a local source with a
built-in name, use an explicit path, for example `import "json.frog" as custom`.

## Range loops (Version 2)

No import is required. Save this as `count.frog`:

```frog
File count {
    deffunc main() {
        for(i in range(1, 6)) {
            output.print(i)
        }
        for(i in range(5, 0, -2)) {
            output.print(i)
        }
    }
}
```

`range(stop)`, `range(start, stop)`, and `range(start, stop, step)` follow Python's
integer sequence rules: stop is excluded; step cannot be zero. Values are lazy,
so a large range does not allocate a list. `len(range(5))` is 5; `range(5)[2]` is 2.
Use `frog.help(range)` for help and `frog.version` for the language version.
