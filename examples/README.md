# Frog examples

Each executable example uses a File named after its source: `shili.frog`
uses `File shili { deffunc main() { ... } }`. Only the File matching the
source filename is the entry; imported sources do not call their main().
Run these commands from the project directory:

```sh
frog examples/shili.frog
frog examples/module_main.frog
frog examples/input.frog
frog examples/counter.frog
```

With the compiled edition:

```sh
frogc examples/module_main.frog
./examples/module_main.frogout
```

| Example | Feature |
| --- | --- |
| `v2_smoke.frog` | Version 2 features in one executable example |
| `funnystupid.frog` | File containing nested classes, thisobj, and range |
| `shili.frog` | Functions, loops, conditions, objects, and library imports |
| `module_main.frog` + `modules.frog` | Import another source, multiple File blocks, aliases, and classes inside a File |
| `input.frog` | Console input |
| `global.frog` | Globals belonging to a File |
| `objects.frog`, `thisobj.frog` | Object initialization and thisobj methods, called from the File entry |
| `nested_classes.frog` | Nested classes |
| `types.frog` | Type inspection |
| `json.frog`, `path_time.frog` | Built-in libraries |
| `counter.frog`, `gui.frog`, `gui_simple.frog`, `gui_self.frog`, `likefrog.frog` | GUI programs |
| `fb.frog` | Fibonacci numbers |
| `help.frog` | Built-in help |
| `zizhi.frog` | Deliberately endless recursive calls; stop with Ctrl+C |

`modules.frog` is an imported library, so run `module_main.frog` as its entry.
GUI examples open windows; `input.frog` waits for input.
Any native `.frogout` files must be recompiled after their source changes.
