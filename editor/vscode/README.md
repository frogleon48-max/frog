# Frog Language for VS Code

English | [简体中文](README.zh-CN.md)

Syntax highlighting, bracket completion, comment shortcuts, and indentation support for `.frog` files.

Install `frog-language-0.1.10.vsix` using **Install from VSIX...** in the extensions panel's `…` menu. Reopen a `.frog` file and make sure the language mode is **Frog**.

`if`, `while`, `import`, `from`, and `as` use `#C586C0`. Other keywords, including `classobj` and `deffunc`, use `#FF7C72`.

In other projects, select the included **Frog Dark** theme or add these VS Code settings:

```json
"editor.tokenColorCustomizations": {
    "textMateRules": [
        { "scope": "keyword.control.frog", "settings": { "foreground": "#FF7C72" } },
        { "scope": ["keyword.control.if.frog", "keyword.control.while.frog", "keyword.control.import.frog"], "settings": { "foreground": "#C586C0" } }
    ]
}
```

Frog uses `deffunc` to define a function, corresponding to Python's `def`. The extension provides editor features; it is not required to run Frog programs.

The extension and language file icons use the project's `frog.png` artwork. If your file icon theme overrides language-provided icons, configure that theme to use the Frog icon for `.frog` files.
