# Frog 测试

普通功能测试使用新版 `File` 入口。内存中的源码片段通常使用 `File demo`；
需要创建 `.frog` 文件的测试使用同名 File，例如 `forever.frog` 对应 `File forever`。

`test_legacy_compat.py` 专门保留旧的 `classobj Main` 入口，用来验证向后兼容。
其他 `classobj` 声明是在测试真正的类和嵌套类；File 是模块，并不替代类关键字。

在对应版本的项目目录运行：

```sh
python3 -m unittest -q
```
