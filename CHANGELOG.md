# Frog 2.0.1

- Ordinary feature tests now use File entries, matching the Version 2 documentation.
- CLI tests use a File name matching the actual `.frog` filename.
- Legacy `classobj Main` entrance coverage is isolated in `tests/test_legacy_compat.py`.
- Object and nested-class tests retain `classobj` for real classes.
- Both editions include English and Chinese test guides; compiler source packages include them.
- Language behavior and the original keyword colors remain unchanged.
- Version commands and the VS Code package report 2.0.1.

# Frog 2.0.0

## Highlights

- File modules with functions, initialization, globals, and nested classes.
- Filename-based entry: `hello.frog` executes `File hello` → `main()`.
- `import` / `imports` load `.frog` sources relative to the importing source;
  aliases and `from ... import ...` are supported. Dependencies are linked into native programs.
- Matching syntax in the interpreter and native compiler, including GUI, JSON,
  time, pathlib, OS commands, input, type inspection, global declarations, and tail calls.
- `thisobj` binds instance methods and initializers.

## Added for this release

- `range(stop)`, `range(start, stop)`, and `range(start, stop, step)`.
  Sequences are lazy, support indexing and `len`, and exclude the stop value.
- `frog --version`, `frogc --version`, and `frog.version`, all reporting `2.0.0`.
- VS Code extension 2.0.0 with range highlighting and the Frog Green dark/light green theme, retaining red/purple keyword colors.
- Updated examples, including `funnystupid.frog` and `v2_smoke.frog`.
- Versioned download names, explicit source packages, and SHA-256 checksums.

## Migration

1. Name an entry File after its source, preserving case and omitting `.frog`.
   For `counter.frog`, use `File counter { deffunc main() { ... } }`.
   Keep a valid Frog identifier as the source filename. Other File blocks are libraries;
   importing them does not call their `main()`. An unrelated `File main` is not a fallback.
2. Use `thisobj`, replacing the former implicit receiver `self`.
   `self` remains an ordinary parameter. File blocks are modules, so object state
   belongs in a `classobj` inside or outside the File.
3. Import built-in libraries explicitly: `import os`, `import gui`, `import json`.
   For a local source sharing a built-in name, use a quoted path:
   `import "json.frog" as custom`.
4. Legacy programs without File blocks can still use `classobj Main`.
5. Recompile existing `.frogout` files with Frog Compile 2.0.0.

## Distribution and validation

The interpreter ZIP contains a ready-to-run executable for the OS/architecture
in its filename, the macOS app where applicable, the VS Code extension, examples,
licenses, and rebuildable source. End users do not need Python for that executable.
The compiler source ZIP requires Python, Nuitka, and the system C build tools to
build native programs; the generated `.frogout` programs bundle their runtime.
Native builds must be performed on the target system. The local binary was built
and tested on macOS ARM64; no Windows or Linux binary is claimed by this release.

Run `python3 -m unittest -q` in either edition. `v2_smoke.frog` exercises version
reporting, source imports, a File containing a class, globals, types, and range loops.
