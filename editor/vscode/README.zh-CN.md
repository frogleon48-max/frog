# Frog Language for VS Code

[English](README.md) | 简体中文

为 `.frog` 文件提供语法高亮、括号补全、注释快捷键和缩进支持。

安装 `frog-language-2.0.1.vsix`：在 VS Code 扩展面板右上角 `…` 选择
**Install from VSIX... / 从 VSIX 安装...**，然后选择安装包。
重新打开 `.frog` 文件，右下角的语言模式应为 **Frog**。

**Frog Green** 使用深绿背景（`#10231A`）和柔和浅绿文字（`#D8ECDD`）。关键字为 `#FF7C72`，条件、循环和导入为 `#C586C0`；字符串、函数、类、注释、标签页、侧边栏和终端也使用协调的绿色。

在 **首选项 → 颜色主题** 中选择 **Frog Green**，或设置：

```json
"workbench.colorTheme": "Frog Green"
```

关键字保留原有红色和紫色。如果主题配色未生效，请检查用户或工作区中的 `editor.tokenColorCustomizations` 是否存在冲突。

Frog 定义函数的关键字是 `deffunc`，对应 Python 的 `def`。
颜色属于编辑器功能，运行 `.frog` 程序无需安装此扩展。

扩展图标和 Frog 语言文件图标均使用项目的 `frog.png`。文件图标主题如果覆盖语言图标，需在该主题中为 `.frog` 配置图标。

`File` 定义可包含函数和类的模块；`import` 或 `imports` 可加载其他 `.frog` 源码，也支持 `from ... import ... as ...`。

2.0.1 支持以文件名作为 File 入口，并为 `range` 添加高亮。
