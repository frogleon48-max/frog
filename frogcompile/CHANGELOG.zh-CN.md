# Frog 2.0.1

- 普通功能测试改用 File 入口，与 Version 2 文档保持一致。
- 命令行测试使用与真实 `.frog` 文件名相同的 File。
- 旧 `classobj Main` 入口的兼容性检查集中到 `tests/test_legacy_compat.py`。
- 测试真正的类和嵌套类时仍使用 classobj。
- 两个版本新增中英文测试说明，编译器源码包也包含这些说明。
- 语言行为和原来的关键字配色保持不变。
- 版本命令和 VS Code 扩展版本更新为 2.0.1。

# Frog 2.0.0

## 主要功能

- File 模块可以包含函数、初始化语句、全局变量和嵌套类。
- 以源码文件名选择入口：`hello.frog` 执行 `File hello` 的 `main()`。
- `import` / `imports` 可以按导入者所在目录加载 `.frog` 源码；支持别名和 from 导入。
  编译版会把源码依赖一起编入程序。
- 解释版和编译版保持相同语法，支持 GUI、JSON、time、pathlib、os、input、type、global 和尾调用。
- `thisobj` 用于对象方法和初始化函数。

## 本次新增

- `range(stop)`、`range(start, stop)`、`range(start, stop, step)`。
  惰性生成整数序列，支持索引和 len，不包含结束值。
- `frog --version`、`frogc --version`、`frog.version`，统一报告 `2.0.0`。
- VS Code 扩展更新为 2.0.0，新增 range 高亮，以及深绿与浅绿组合的 Frog Green 主题；关键字保留原有红色和紫色。
- 更新全部示例，包含 `funnystupid.frog` 和 `v2_smoke.frog`。
- 带版本和平台的下载包名称、独立编译器源码包，以及 SHA-256 校验文件。

## 从旧版迁移

1. 入口 File 与源码文件名相同，不含 `.frog`，区分大小写。
   `counter.frog` 使用 `File counter { deffunc main() { ... } }`。
   源码文件名应使用有效的 Frog 标识符。其他 File 可以作为库；
   导入时不会自动调用其 main()。名称不符时不会退回 File main。
2. 原来的隐式对象参数 `self` 改用 `thisobj`；self 现在只是普通参数。
   File 是模块，对象状态应放在 File 内外的 `classobj` 中。
3. 内置库需明确导入，例如 `import os`、`import gui`、`import json`。
   本地源码与内置库重名时使用路径：`import "json.frog" as custom`。
4. 没有 File 块的旧程序仍可使用 `classobj Main` 入口。
5. 已有 `.frogout` 请用 Frog Compile 2.0.0 重新编译。

## 发布和验证

解释器 ZIP 包含文件名所标注平台的独立程序、macOS 应用（适用时）、VS Code 扩展、
示例、许可证和可重新构建的源码。运行该独立解释器不需要 Python。
编译器源码 ZIP 在构建程序时需要 Python、Nuitka 和系统 C 构建工具；
生成的 `.frogout` 包含运行库。原生程序必须在目标系统构建。
当前本机二进制在 macOS ARM64 构建并测试，本次没有声称提供 Windows 或 Linux 二进制。

两个版本都可运行 `python3 -m unittest -q`。`v2_smoke.frog` 覆盖版本信息、源码导入、
File 内定义类、全局变量、类型和 range 循环。
