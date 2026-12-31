# Frog 语言

当前版本 **2.0.0** · [更新日志与迁移说明](CHANGELOG.zh-CN.md)

使用 `frog --version` 或 `frogc --version` 查看已安装版本。

[English](README.md) | 简体中文

![Frog 图标](assets/frog.png)

一个用 Python 实现的解释型语言。需要 Python 3.9 或更新版本，只使用标准库，无需安装第三方库。

项目采用 [MIT 许可证](LICENSE) 开源。安装包可从 [GitHub Releases](https://github.com/frogleon48-max/frog/releases/latest) 下载；当前二进制支持 macOS Apple Silicon（ARM64），无需安装 Python。

## 文件结构

```text
frog/
├── frog.py                 # 解释器入口、语法解析与执行
├── frog_stdlib.py          # 内置库
├── README.md               # 运行与语法说明
├── examples/               # Frog 示例程序
├── tests/                  # 自动化测试
├── editor/                 # VS Code 扩展源码与打包工具
├── scripts/                # 一键发布脚本
├── dist/                   # 当前可执行解释器
├── releases/               # 最新 ZIP 和 VSIX，用户下载这里的文件
│   └── archive/            # 历史扩展和旧解释器
├── build/                  # PyInstaller 构建中间文件
└── .vscode/                # 当前项目的语法颜色设置
```

## 运行

在本目录执行：

```sh
python3 frog.py examples/shili.frog
```

也可以从任意目录运行：

```sh
frog /path/to/your/program.frog
```

当前示例的输出：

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

只检查语法：`python3 frog.py --check examples/shili.frog`。
运行测试：`python3 -m unittest -v`。
错误会显示文件名、行号和列号，并返回非零退出码。

## 安装本机全局命令

本机已安装 Python 时，在项目目录执行：

```sh
python3 scripts/install_local.py
```

脚本将解释器源码复制到当前 Python 的 `lib/frog-language/`，并在 Python 命令所在的
目录安装 `frog` 启动脚本。该目录在 `PATH` 中时，即可在任意目录执行 `frog 文件.frog`。
安装后的命令使用独立的源码副本；移动项目不会影响它。修改解释器源码后，重新执行安装命令更新。
此安装脚本适用于 macOS/Linux，需要当前 Python 可用且安装目录可写。

这种启动方式免去 PyInstaller 单文件程序每次启动时的解压开销。
`releases/frog.zip` 中的程序适合没有安装 Python 的用户。

## 编译与完整发布包

```sh
python3 -m pip install -r requirements-build.txt
python3 scripts/build_release.py
```

生成独立可执行程序 `dist/frog`（Windows 为 `dist/frog.exe`）和完整发布包 `releases/frog.zip`。
ZIP 包含二进制程序、macOS 的 `frog.app`、图标、全部 `.frog` 示例、VS Code 扩展以及 `source/` 中的完整项目源码和构建脚本。
使用二进制程序无需安装 Python。二进制只适用于构建时的系统和处理器架构；当前构建为 macOS Apple Silicon（ARM64）。
发布包包含开源许可证及第三方运行库的许可声明；本地草稿、缓存、构建日志和环境配置不在公开包中。

## 语法

程序从与源码文件名同名的 File 中的 `main()` 开始执行，例如 `hello.frog` 对应 `File hello`。类使用 `classobj`，函数使用 `deffunc`，代码块使用大括号。
语句用分号或换行结束，右大括号前的最后一个分号可省略。`for` 的三部分之间必须使用分号。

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

- 变量直接赋值创建，属于当前函数，代码块共用该函数的变量；函数调用有独立变量。
- 支持整数、小数、单双引号字符串、`true`、`false` 和 `null`；标识符支持中文。
- 运算符：`+ - * / %`、`== != < <= > >=`、`&& || !`，以及分组括号。`/` 为普通除法；`&&`、`||` 短路求值并返回布尔值。
- 支持 `=`、`+= -= *= /= %=`，以及独立语句形式的 `i++`、`i--`。
- 支持 `for`、`while`、`if / else if / else`、`break`、`continue` 和 `return`。
- 支持尾调用优化：函数末尾的 `main()` 或 `return other(...)` 不会随调用次数增加 Python 调用栈。末尾无限调用 `main()` 可以持续运行，按 Ctrl+C 中断；也支持方法和相互尾递归。普通非尾递归（例如 `return 1 + f()`）仍使用调用栈。
- `while`、`if` 和 `for` 中的条件可以用逗号分隔，表示所有条件都满足，并从左到右短路求值。例如 `while(a<1000,b<1000)` 等同于 `while((a<1000) && (b<1000))`。函数调用中的逗号仍表示参数分隔。
- 同类函数使用 `square(3)` 调用，其他类的函数使用 `Math.square(3)` 调用；支持递归。
- `output.print(a, b)`：用空格分隔参数并换行；布尔值显示为 `true` / `false`，空值显示为 `null`。
- `input()` 或 `input("提示：")`：读取一行字符串；原来的 `input.read(...)` 继续支持。
- `os.run("命令")`：需要先 `import os`；与 Python 的 `os.system` 一样，通过系统 shell 同步执行命令，直接显示输出并返回系统状态值。支持 shell 的管道、重定向等语法；工作目录与解释器启动时相同。macOS/Linux 返回编码后的等待状态（例如 `exit 7` 返回 `1792`），Windows 返回 shell 的状态值。
- `int(x)`、`float(x)`、`str(x)`、`bool(x)`、`len(x)`：类型转换和字符串长度。
- `type(x)`：返回类型对象，支持打印、比较和读取 `__name__`，见下文。
- 注释：`// 注释`、`# 注释`、`/* 块注释 */`。
- 字符串转义：`\n`、`\t`、`\r`、`\\`、`\"`、`\'`。

## 全局变量 global

在文件顶层赋值可以初始化全局变量。函数可以直接读取全局变量；需要修改时，先声明 `global`：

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

支持 `global a, b` 同时声明多个变量，声明作用于整个函数，包括写在条件或循环中的声明。
赋值可以创建此前不存在的全局变量。不写 `global` 的赋值会创建局部变量，局部变量在赋值前读取会报错。
`global` 必须写在该变量的使用或赋值之前，也不能与函数参数同名。其他函数会立即读到全局修改，包括递归调用。
完整示例见 `examples/global.frog`。

## 内置帮助 frog.help

`frog` 无需导入，在 `main()` 或其他函数中使用：

```text
frog.help()              // 帮助概览
frog.help("global")      // 语言功能说明
frog.help("topics")      // 所有帮助主题
frog.help("json.load")   // 库函数说明
frog.help(Person)        // 类和方法参数
frog.help(Person.method) // 函数参数
```

也接受导入的库、库函数、实例和类型，例如 `frog.help(json)`、`frog.help(int)`。
帮助会打印到终端并返回 `null`，不会进入 Python 的交互式帮助分页器。示例见 `examples/help.frog`。

## type 类型查询

`type(x)` 返回类型对象，行为与 Python 的单参数 `type(x)` 一致：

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

在 `classobj Person` 中创建的对象 `p` 可以用 `type(p) == Person` 判断类型。
`type(p)` 显示 `<class '__main__.Person'>`，`type(p).__name__` 返回 `Person`，
`type(p).__module__` 返回 `__main__`。类型结果也能赋值和调用：
例如 `T = type(p)` 后执行 `T(...)`，会创建同类对象并调用 `init`。
内置的 `int`、`float`、`str`、`bool`、`type` 同样是类型对象。

当前支持一个位置参数的 `type(x)`，暂不支持 Python 的三参数动态创建类形式，
类型比较使用 `==` / `!=`。完整示例：`python3 frog.py examples/types.frog`。

## 创建对象

使用 `类名()` 创建对象，再使用 `变量名.函数名(...)` 调用方法：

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

这段代码输出一行 `a`。变量名可以和类名相同；`a()` 创建对象，
不会自动调用同名的 `deffunc a()`，方法在执行 `a.a()` 时才运行。
没有定义 `init` 的类创建对象时不接受参数；定义后可传入构造参数。对象可以赋值给其他变量、
传给函数或从函数返回。已有的 `类名.函数名(...)` 调用方式也继续支持。

### 嵌套类

可以在 `classobj` 中继续定义 `classobj`，支持多层嵌套：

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

内层类同样支持 `init`、`thisobj`、方法和属性。通过 `a.b()` 或外层实例的 `obj.b()` 创建，
不会自动绑定外层对象。类名也可以赋值给变量，例如 `B = a.b; item = B()`。
在外层类及其内层类的方法中可以直接使用内层类名 `b()`；外部使用完整名称 `a.b()`。
不同外层类可以各自定义同名内层类，但同一个类中的函数与内层类不能重名。
`type(obj).__name__` 为 `b`，`type(obj).__qualname__` 为 `a.b`。示例见 `examples/nested_classes.frog`。

### init 和 thisobj

当前对象参数已从 `self` 改为 `thisobj`。旧 Frog 源码需要改名，已有的 `.frogout` 需要重新编译。`self` 现在只是普通参数，不再自动绑定实例。示例见 `examples/thisobj.frog`。


`init` 对应 Python 的 `__init__`，创建对象时自动调用一次。
实例方法的第一个参数写 `thisobj`，通过对象调用时会自动传入该对象，无需手动传入。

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
        person = Person("小明")
        person.birthday()
        person.name = "小红"
        person.birthday()
    }
}
```

输出 `小明 1` 和 `小红 2`。每个对象保存独立属性，支持 `thisobj.x`、`obj.x`、
`thisobj.x += 1`、`thisobj.x++`、嵌套对象属性，以及 `thisobj.other_method()`。
`init` 可以用 `return` 或 `return null` 提前结束，不能返回其他值。
构造函数和普通 Frog 函数均支持关键字参数，例如 `Person(name="小明")`。

方法可以保存为回调，例如 `callback = person.birthday` 后执行 `callback()`；
GUI 中可以写 `command=thisobj.clicked`。通过类显式调用时可写 `Person.birthday(person)`。
不带首参数 `thisobj` 的旧方法保留原有调用方式；旧的 classobj Main 入口也支持 `main(thisobj)`，
此时会先创建 `Main` 对象并调用它的无参构造函数。

运行示例：`python3 frog.py examples/objects.frog`；
GUI 计数器：`python3 frog.py examples/gui_self.frog`。

当前版本暂不支持继承和数组字面量。
解释器按上述语法自行解析、执行，不使用 Python 的 `eval` 或 `exec`。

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

## 导入库

支持内置库 `gui`、`time`、`pathlib`、`os`、`json`，可以在文件顶层或函数内导入：

```text
import time
import pathlib as paths
from pathlib import Path
from time import sleep as pause
```

顶层导入的名字在所有函数中可用；函数内导入的名字只在该次调用中可用。
`gui`、`time`、`pathlib`、`os`、`json` 均需要显式导入；`output`、`input`、`frog` 可直接使用。
例如执行系统命令前先写 `import os`，再调用 `os.run("echo hello")`。
目前不支持导入其他 `.frog` 文件、任意 Python 模块或第三方 Python 库。

## json 库

```text
import json
classobj Main {
    deffunc main() {
        data = json.loads('{"name":"Frog","numbers":[1,2,3],"ready":true}')
        output.print(data["name"], data["numbers"][0], data["ready"])
        // 读取文件：data = json.load("data.json")
    }
}
```

`json.loads(text)` 解析 JSON 文本；`json.load(path, encoding="utf-8")` 直接读取文件，
路径可以是字符串或 pathlib 的 `Path`。相对路径以运行命令时的工作目录为准。
也支持 `from json import load` 和导入别名。
对象通过 `data["键"]` 取值，数组通过 `data[0]` 取值，也可以用 `for` 遍历数组。
JSON 的 `true`、`false`、`null` 会转换成 Frog 对应的值。文件或 JSON 格式错误会报告源代码位置。

## time 库

```text
import time
classobj Main {
    deffunc main() {
        start = time.perf_counter()
        time.sleep(0.1)
        output.print(time.strftime("%Y-%m-%d %H:%M:%S"))
        output.print("耗时：", time.perf_counter() - start)
    }
}
```

支持 `sleep`（秒）、`time`（Unix 时间戳）、`monotonic`、`perf_counter`、
`strftime`、`localtime`、`gmtime`、`ctime`，参数和 Python 对应函数一致。
例如 `time.strftime("%Y", time.gmtime(0))` 返回 `1970`。

## pathlib 库

```text
from pathlib import Path
classobj Main {
    deffunc main() {
        folder = Path("data")
        folder.mkdir(parents=true, exist_ok=true)
        file = folder / "hello.txt"
        file.write_text("你好 Frog", encoding="utf-8")
        output.print(file.read_text())
        output.print(file.name, file.parent, file.stat().st_size)
        for(item in folder.glob("*.txt")) {
            output.print(item.resolve())
        }
    }
}
```

支持 `Path(...)`、`Path.cwd()`、`Path.home()`，`/` 拼接路径，链式调用、关键字参数，
以及 `for(item in 路径列表)` 遍历和 `路径列表[0]` 索引。
相对路径以启动解释器时的工作目录为准。

- 属性：`name`、`stem`、`suffix`、`suffixes`、`parent`、`parents`、`parts`、`anchor`。
- 查询：`exists()`、`is_file()`、`is_dir()`、`is_absolute()`、`stat()`。
- 转换：`resolve()`、`absolute()`、`expanduser()`、`joinpath()`、`with_name()`、`with_suffix()`、`relative_to()`、`as_posix()`。
- 读写：`read_text()`、`write_text()` 默认 UTF-8，也支持 `encoding`；另有 `read_bytes()`、`write_bytes()`。
- 文件操作：`mkdir()`、`touch()`、`unlink()`、`rmdir()`、`rename()`、`replace()`。
- 遍历：`iterdir()`、`glob()`、`rglob()`，返回可遍历的路径列表。
- `stat()` 属性：`st_size`、`st_mtime`、`st_atime`、`st_ctime`、`st_mode`。

这是 pathlib 常用接口的子集，未列出的 Python 接口暂不支持。

## GUI 库

GUI 基于 Tk，支持窗口、标签、按钮、输入框、容器和消息框。
运行完整示例：

```sh
./dist/frog examples/gui.frog
# 或运行源码：
python3 frog.py examples/gui.frog
```

```text
import gui
classobj Main {
    deffunc clicked() {
        gui.showinfo("提示", "你好！")
    }
    deffunc main() {
        window = gui.Window("Frog", 480, 320)
        label = gui.Label(window, "欢迎使用 Frog")
        label.pack(pady=20)
        button = gui.Button(window, "点我", command=clicked)
        button.pack()
        window.mainloop()
    }
}
```

- 创建：`gui.Window(title, width, height)`、`gui.Label(parent, text)`、`gui.Button(parent, text, command=函数名)`、`gui.Entry(parent)`、`gui.Frame(parent)`。
- 布局：控件的 `pack(...)`、`grid(...)`、`place(...)`，可用 `pady`、`padx`、`row`、`column` 等 Tk 关键字参数。
- 窗口和控件的 `columnconfigure(column, weight=1)`、`rowconfigure(row, weight=1)` 可设置网格随窗口缩放；完整计数器见 `examples/counter.frog`。
- 标签/按钮：`set_text(text)`；输入框：`get()`、`set(text)`、`insert(index, text)`、`delete(first, last)`。
- 通用方法：`config(...)` / `configure(...)`、`destroy()`、`update()`、`after(毫秒, 函数名)`。
- 窗口：`title(text)`、`geometry("480x320")`、`mainloop()`、`close()`、`quit()`、`withdraw()`。
- 按钮：`invoke()` 主动触发回调。
- 消息框：`gui.showinfo(title, message)`、`gui.showerror(title, message)`、`gui.askyesno(title, message)`。
- 也可用 `gui.run()` 进入事件循环。回调传函数本身，例如 `command=clicked`，不加 `()`。

GUI 回调中长时间 `time.sleep` 会暂停界面响应；定时操作可使用 `window.after(1000, 函数名)`。
源码运行需要带 Tk 的 Python；发布 ZIP 已包含 Tk，用户无需安装 Python 或其他库。

## 打包发布

在项目目录执行（需要安装 PyInstaller）：

```sh
python3 scripts/build_release.py
```

脚本会生成 `dist/frog`（Windows 为 `dist/frog.exe`）、最新 VS Code 扩展和
`releases/frog.zip`。用户下载 ZIP，解压后进入解压目录，执行
`./frog shili.frog` 或 `./frog examples/gui.frog`；Windows 使用 `.\frog.exe shili.frog`。
当前发布包适用于 macOS Apple 芯片；其他系统/架构需要分别打包。

## VS Code 语法高亮

安装 `releases/frog-language-2.0.0.vsix`：在 VS Code 扩展面板的 `…` 菜单选择
**从 VSIX 安装...**。重新打开 `.frog` 文件即可自动识别 Frog 语言。
Frog Green 使用深绿背景 `#10231A` 和浅绿文字 `#D8ECDD`。
`if`、`while`、`import`、`from` 和 `as` 使用 `#C586C0`；`deffunc`、`classobj`、`return` 等其他关键字使用 `#FF7C72`。
在其他项目中可以选择扩展提供的 **Frog Green** 颜色主题。
字符串、注释、数字、函数名和类名也有对应高亮，并支持括号补全和注释快捷键。

扩展安装包可单独分享给 Windows、macOS 和 Linux 的 VS Code 用户，
不影响解释器运行。重新生成安装包：`python3 editor/package_vscode.py`。

## Frog 图标与 macOS 应用

原图为 `frog.png`；扩展使用缩小后的图标。`assets/frog.icns` 用于 macOS，`assets/frog.ico` 用于 Windows。
`gui.Window()` 自动使用 Frog 图标，macOS 的运行时 Dock 图标也使用该图像。
macOS 全局 `frog` 命令使用单独的 `frog.app` 运行环境，确保 Dock 悬停名称为 `frog`。
直接执行 `python3 frog.py` 时，Dock 仍可能按宿主 Python 应用显示名称；请使用 `frog 文件.frog`。
VS Code 扩展带有 Frog 语言文件图标；显示效果也取决于当前文件图标主题是否允许语言图标。

macOS 发布 ZIP 中包含 `frog.app`，拖到“应用程序”即可安装。双击后选择 `.frog` 文件，或将文件拖到应用上，程序会在终端里运行。
首次运行需要允许 Frog 控制终端。Finder 中可通过文件“显示简介 → 打开方式 → Frog → 全部更改”设置默认应用和图标。

图标构建依赖 Pillow：`python3 -m pip install Pillow`；重新生成全部发布文件：`python3 scripts/build_release.py`。用户运行发布包无需安装 Pillow 或 Python。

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
