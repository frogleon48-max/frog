# Frog Language for VS Code

English | [简体中文](README.zh-CN.md)

Syntax highlighting, bracket completion, comment shortcuts, and indentation support for `.frog` files.

Install `frog-language-2.0.1.vsix` using **Install from VSIX...** in the extensions panel's `…` menu. Reopen a `.frog` file and make sure the language mode is **Frog**.

**Frog Green** combines a deep green background (`#10231A`) with soft light green text (`#D8ECDD`). Keywords use `#FF7C72`; control flow and imports use `#C586C0`. Strings, functions, classes, comments, tabs, the sidebar, and the terminal use complementary greens.

Choose **Preferences → Color Theme → Frog Green**, or set:

```json
"workbench.colorTheme": "Frog Green"
```

Keywords retain the original red/purple colors. If theme colors do not appear, check user or workspace `editor.tokenColorCustomizations` for conflicting rules.

Frog uses `deffunc` to define a function, corresponding to Python's `def`. The extension provides editor features; it is not required to run Frog programs.

The extension and language file icons use the project's `frog.png` artwork. If your file icon theme overrides language-provided icons, configure that theme to use the Frog icon for `.frog` files.

`File` blocks define modules containing functions and classes. `import` (or `imports`) can load another `.frog` source; `from ... import ... as ...` selects members.

Version 2.0.1 supports filename-based File entries and highlights `range`.
