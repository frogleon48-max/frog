# Frog Compile

Version **2.0.0** · [Release notes and migration](CHANGELOG.md)

Check the installed version with `frog --version` or `frogc --version`.

English | [简体中文](README.zh-CN.md)

An ahead-of-time edition of Frog, kept separately from the original interpreter.
It accepts the same `.frog` syntax: classes and nested classes, `init`/`thisobj`,
globals, loops, keyword arguments, callbacks, tail calls, and the existing GUI,
JSON, time, pathlib, OS, and help APIs.

The build pipeline is **Frog source → generated control flow → Nuitka C backend
→ native executable**. The generated program has no Frog parser, source AST,
or AST interpreter. Its runtime retains Frog's dynamic values and object model.
The generated executable bundles the CPython and Tk runtimes; users do not need
to install Python. This is not a dependency-free, C-only language implementation.

## Compile and run

Install the global compiler command once from this directory:

```sh
python3 install_local.py
```

Compile a source file, then run its `.frogout` output:

```sh
frogc file.frog
./file.frogout
```

Windows command syntax is `frogc file.frog` followed by `.\file.frogout`.
Builds must be made on the target operating system; the binaries tested here are
macOS ARM64.

By default, compilation creates a single native file **beside the source**:
`examples/fb.frog` becomes `examples/fb.frogout`. Build files and the private Nuitka cache are created in a temporary directory
and removed automatically after a successful build. Share the `.frogout`
file; it bundles its runtime and does not need the original source or compiler.
Use `-o` to choose another output path.

```sh
frogc examples/fb.frog
./examples/fb.frogout
```

The single-file executable extracts its bundled runtime when it starts. For the
previous standalone directory layout, use `--standalone`:

```sh
frogc examples/fb.frog --standalone -o dist/fb
./dist/fb.dist/fb
```

When using `--standalone`, distribute the entire `.dist` directory. Existing
prebuilt `dist/fb.dist/fb` files still work. The old `frogc run name` shortcut
also remains available and now finds `.frogout` files. Recompile after changing
your source. `python3 frogcompile.py ...` remains an equivalent compiler entry.

## Requirements for building

The developer machine needs Python, Nuitka, a supported C compiler, and a
Tk-enabled Python for GUI builds. This edition has been tested with Python 3.14,
Nuitka 4.4.3, and Apple Clang on macOS ARM64.

```sh
python3 -m pip install -r requirements-build.txt
```

Successful builds clean up their temporary files automatically. Add
`--keep-build` to retain `.frog-build/` and `.nuitka-cache/` beside the output
for inspection or repeated builds. Failed builds retain their temporary
directory and print its path. A cache explicitly configured with
`NUITKA_CACHE_DIR` is left intact. In `--standalone` mode, keep the `.dist`
directory: it contains the executable and required runtime libraries.
Other systems require native builds on those systems; Windows/Linux builds
have not been verified here.

## Current object: thisobj

The receiver parameter is now named `thisobj`, replacing the former `self`. Update existing Frog source and recompile existing `.frogout` files. `self` is an ordinary parameter and is no longer auto-bound. See [examples/thisobj.frog](examples/thisobj.frog).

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

## Other commands

```sh
# Syntax check only.
python3 frogcompile.py examples/fb.frog --check

# Preview the generated code with Python; this does not build a native binary.
python3 frogcompile.py examples/counter.frog --run

# Inspect generated Python source and its runtime support files.
python3 frogcompile.py examples/fb.frog --emit-python build/fb.py
python3 build/fb.py

# Compile a GUI program.
frogc examples/counter.frog
./examples/counter.frogout

# Run the compatibility and compiler tests. GUI tests need a desktop session.
python3 -m unittest -q
```

`-o` specifies the output file. The default is `<source>.frogout`, beside its
source. `--standalone` selects a directory bundle; `--onefile` explicitly selects
the default single-file format. `--jobs 4` limits parallel C compilation jobs.

## Layout

```text
frogcompile/
├── frogcompile.py       # Compiler CLI; native build is the default
├── compiler.py          # Frog AST to generated control flow
├── frog_frontend.py     # Compile-time grammar snapshot
├── frog_runtime.py      # Dynamic values, calls, globals, and built-ins
├── frog_stdlib.py       # Existing library implementations
├── frog_help.py         # Built-in documentation
├── frog.py              # Development/test compatibility runner
├── examples/            # Existing examples plus compiler smoke checks
├── assets/              # Frog GUI icon
├── tests/               # Original behavioral tests and compiler tests
├── dist/                # Generated standalone applications
└── third_party/         # Runtime license notices
```

The old interpreter is neither overwritten nor installed by this project. Its
grammar and library implementations are copied as a snapshot, so future changes
to the interpreted edition must be ported and retested explicitly.

This edition uses the same filename-based entry: `hello.frog` runs `File hello { deffunc main() { ... } }`.
Frog file/line diagnostics and Ctrl+C handling are retained. Interpreter-only
installation tests are excluded; language and standard-library tests are reused.

Licensed under [MIT](LICENSE). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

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
