# Frog Language for VS Code

[English](README.md) | 简体中文

为 `.frog` 文件提供语法高亮、括号补全、注释快捷键和缩进支持。

安装 `frog-language-0.1.10.vsix`：在 VS Code 扩展面板右上角 `…` 选择
**Install from VSIX... / 从 VSIX 安装...**，然后选择安装包。
重新打开 `.frog` 文件，右下角的语言模式应为 **Frog**。

`if`、`while`、`import`、`from`、`as` 使用 `#C586C0`；`classobj`、`deffunc` 等其他关键字使用 `#FF7C72`。
其他项目可选择扩展附带的 **Frog Dark** 主题，或添加 VS Code 设置：

```json
"editor.tokenColorCustomizations": {
    "textMateRules": [
        { "scope": "keyword.control.frog", "settings": { "foreground": "#FF7C72" } },
        { "scope": ["keyword.control.if.frog", "keyword.control.while.frog", "keyword.control.import.frog"], "settings": { "foreground": "#C586C0" } }
    ]
}
```

Frog 定义函数的关键字是 `deffunc`，对应 Python 的 `def`。
颜色属于编辑器功能，运行 `.frog` 程序无需安装此扩展。

扩展图标和 Frog 语言文件图标均使用项目的 `frog.png`。文件图标主题如果覆盖语言图标，需在该主题中为 `.frog` 配置图标。
