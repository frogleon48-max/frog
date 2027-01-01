# Frog 编译版

当前版本 **2.0.1** · [更新日志与迁移说明](CHANGELOG.zh-CN.md)

使用 `frog --version` 或 `frogc --version` 查看已安装版本。

[English](README.md) | 简体中文

这是独立目录中的 Frog 编译版，保留原来的解释版。
支持相同的 `.frog` 语法：类和嵌套类、`init`、`thisobj`、`global`、循环、
关键字参数、回调、尾调用，以及原有的 GUI、JSON、time、pathlib、os 和帮助接口。

流程为 **Frog 源码 → 直接执行的生成代码 → Nuitka 生成 C → 原生二进制**。
生成程序运行时不解析 `.frog`，也不遍历 Frog 语法树。
生成的单个程序包含 CPython 和 Tk 运行库，使用者不需要安装 Python。
它保留 Frog 的动态类型运行时，并不是完全不依赖运行库的纯 C 实现。

## 编译和运行

在本目录安装一次全局命令：

```sh
python3 install_local.py
```

编译一个文件，然后直接运行生成的 `.frogout`：

```sh
frogc file.frog
./file.frogout
```

Windows 的命令写法为 `frogc file.frog`，然后 `.\file.frogout`。
必须在目标系统上构建；本次验证的二进制适用于 macOS ARM64。

默认在**源码旁边**生成一个原生可执行文件：`examples/fb.frog` 会生成
`examples/fb.frogout`。构建文件和专用 Nuitka 缓存放在临时目录中，编译成功后会自动删除。
分享时发送 `.frogout` 文件即可，它包含运行库，无需原来的源码、编译器或外部 Python。
用 `-o` 可以指定其他输出路径。

```sh
frogc examples/fb.frog
./examples/fb.frogout
```

单文件程序会在启动时解压配套运行库。如果需要以前的独立文件夹模式，使用 `--standalone`：

```sh
frogc examples/fb.frog --standalone -o dist/fb
./dist/fb.dist/fb
```

`--standalone` 模式分享时仍需发送整个 `.dist` 文件夹。
之前预编译的 `dist/fb.dist/fb` 可以继续使用。
`frogc run 程序名` 快捷方式也保留，并支持查找 `.frogout` 文件。
修改源码后重新编译即可。原来的 `python3 frogcompile.py ...` 入口也可以继续使用。

## 编译所需环境

编译机器需要 Python、Nuitka、受支持的 C 编译器；GUI 需要带 Tk 的 Python。
当前验证环境为 Python 3.14、Nuitka 4.4.3、Apple Clang、macOS ARM64。

```sh
python3 -m pip install -r requirements-build.txt
```

默认在编译成功后自动清理构建文件和缓存；删除它们不影响 `.frogout` 运行。
如果需要保留文件，使用 `frogc file.frog --keep-build`，会保留输出旁的
`.frog-build/` 和 `.nuitka-cache/`。编译失败时会保留临时目录，并显示其路径，方便排错。
通过 `NUITKA_CACHE_DIR` 自定义的缓存不会被自动删除。
使用 `--standalone` 时仍需保留 `.dist` 文件夹，因为其中有程序和运行库。
其他系统需要在相应系统上重新构建；本次没有验证 Windows/Linux 的构建。

## 当前对象 thisobj

当前对象参数已从 `self` 改为 `thisobj`。旧 Frog 源码需要改名，已有的 `.frogout` 需要重新编译。`self` 现在只是普通参数，不再自动绑定实例。示例见 `examples/thisobj.frog`。

## 用户输入 input

`input()` 无需导入，可以传入提示文字，提示中支持 `\n` 换行：

```text
classobj Main {
    deffunc main() {
        i = input("输入：\n")
        output.print("你好，" + i)
    }
}
```

返回值是去掉末尾换行的字符串。需要整数时可写 `int(input(...))`。
输入空行会返回空字符串；输入流结束时会报告 Frog 错误。
原来的 `input.read(...)` 也继续支持。示例见 `examples/input.frog`。

## 其他命令

```sh
# 只检查语法。
python3 frogcompile.py examples/fb.frog --check

# 用 Python 预览生成代码，不生成原生二进制。
python3 frogcompile.py examples/counter.frog --run

# 查看生成的代码和配套运行库。
python3 frogcompile.py examples/fb.frog --emit-python build/fb.py
python3 build/fb.py

# 编译图形界面程序。
frogc examples/counter.frog
./examples/counter.frogout

# 运行兼容性测试和编译器测试；GUI 测试需要桌面环境。
python3 -m unittest -q
```

`-o` 指定输出路径，默认是源码旁边的 `<名字>.frogout`。
`--standalone` 切换成文件夹模式，`--onefile` 显式选择默认的单文件模式。
可以用 `--jobs 4` 限制并行 C 编译任务数。

## 文件结构

- `frogcompile.py`：编译器命令行，默认生成原生程序。
- `compiler.py`：将 Frog 语法树转换成直接执行的控制流。
- `frog_frontend.py`：编译时使用的语法快照。
- `frog_runtime.py`：对象、函数调用、全局变量和内置功能。
- `frog_stdlib.py`、`frog_help.py`：现有库及帮助说明。
- `frog.py`：测试和开发预览入口。
- `examples/`：原有示例与编译验证示例。
- `tests/`：原版行为测试和新增编译器测试。
- `dist/`：生成的独立程序。

原来的解释器、全局命令和发布包都不会被这个项目覆盖。
编译版使用复制的语法及库快照；将来修改解释版时，需要单独同步和测试编译版。
入口为与源码文件名同名的 File 中的 `main()`，保留 Frog 源文件行列报错和 Ctrl+C 中断处理。
测试复用了原版的语言及标准库测试，不包含解释器专用的本机安装测试。

项目采用 [MIT 许可证](LICENSE)，第三方运行库许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## File 模块与源码导入

入口 File 必须与源码文件名相同（不含 `.frog`，区分大小写）：
`hello.frog` 运行 `File hello { deffunc main() { ... } }`。
一个源码有多个 File 时，只调用同名 File 的 `main()`；名称不符时不会退回 `File main`。
导入其他源码不会自动调用它的 `main()`。没有 File 块的旧源码仍支持 `classobj Main` 入口。
一个 `.frog` 文件可以定义多个 `File`，其中可写函数、`classobj`、导入和初始化语句。
每个 File 拥有独立的全局变量，`global` 修改当前 File 的变量。

保存为 `module_main.frog`：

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

完整例子见 `examples/modules.frog` 和 `examples/module_main.frog`。
`import modules` 优先导入已声明的 `File modules`，否则加载导入语句所在源码旁的
`modules.frog`。还支持 `import "lib/tools.frog" as tools`、
`imports "lib/tools.frog" as tools` 和 `from modules import add as plus`。
内置库仍然使用原来的 import。
源码中有与文件名同名的 File 时，导入直接取得该 File；否则导入的命名空间包含其中
各个 File 和顶层类。例如 bundle.frog 包含 File math，可通过 bundle.math.add() 调用。
每个 File 只初始化一次。循环导入允许引用已声明的函数和类，但不能提前读取尚未初始化的变量。
所有被加载源码的 File 名和类的完整名称必须唯一。导入在运行前解析，函数内的导入也会预先查找依赖。
编译版会将依赖一起编入可执行文件，运行时不需要原来的 `.frog` 源码。

`json`、`gui` 等内置库名在普通 import 中仍表示内置库，
因此 `json.frog` 中的 `File json` 也能正常 `import json`。
导入与内置库重名的本地源码时，请使用明确路径，例如 `import "json.frog" as custom`。

## range 循环（Version 2）

无需导入。保存为 `count.frog`：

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

支持 `range(stop)`、`range(start, stop)`、`range(start, stop, step)`，
与 Python 的整数序列规则相同：不包含结束值，步长不能为 0，支持负步长。
range 惰性生成数值，不会为大序列提前创建列表。支持 len 和索引。
用 `frog.help(range)` 查看帮助，`frog.version` 查看语言版本。
