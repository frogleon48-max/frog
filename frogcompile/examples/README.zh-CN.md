# Frog 示例

每个可执行示例使用与源码文件名相同的 File 作为入口：
例如 `shili.frog` 对应 `File shili { deffunc main() { ... } }`。
源码包含多个 File 时只调用与文件名同名的 File；导入源码不会自动调用其 main()。
在项目目录运行：

```sh
frog examples/shili.frog
frog examples/module_main.frog
frog examples/input.frog
frog examples/counter.frog
```

编译版：

```sh
frogc examples/module_main.frog
./examples/module_main.frogout
```

| 示例 | 内容 |
| --- | --- |
| `v2_smoke.frog` | 综合验证 Version 2 功能 |
| `funnystupid.frog` | File 内的嵌套类、thisobj 和 range |
| `shili.frog` | 函数、循环、条件、对象和库导入 |
| `module_main.frog` + `modules.frog` | 导入其他源码、一个源码包含多个 File、别名，以及 File 内定义类 |
| `input.frog` | 用户输入 |
| `global.frog` | 属于当前 File 的全局变量 |
| `objects.frog`、`thisobj.frog` | 从同名 File 入口调用对象初始化和 thisobj 方法 |
| `nested_classes.frog` | 嵌套类 |
| `types.frog` | 查看类型 |
| `json.frog`、`path_time.frog` | 内置库 |
| `counter.frog`、`gui.frog`、`gui_simple.frog`、`gui_self.frog`、`likefrog.frog` | 图形界面 |
| `fb.frog` | 斐波那契数列 |
| `help.frog` | 内置帮助 |
| `zizhi.frog` | 故意无限递归，按 Ctrl+C 停止 |

`modules.frog` 是被导入的库，请运行 `module_main.frog`。
GUI 示例会打开窗口，`input.frog` 会等待输入。
源码更新后，已有的 `.frogout` 需要重新编译。
