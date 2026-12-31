"""Runtime services for generated Frog programs; no lexer, parser, or AST evaluator."""
from __future__ import annotations
from collections import ChainMap
from dataclasses import dataclass,field
from pathlib import Path
import os
import sys
from frog_stdlib import Factory,InputNamespace,Namespace,load_module,path_member
from frog_help import OVERVIEW,TOPICS,VERSION

RECEIVER_NAME = 'thisobj'


class FrogError(Exception):
    pass

@dataclass(frozen=True)
class Token:
    kind: str
    value: object
    line: int
    column: int

def fail(token, message):
    raise FrogError(f"第 {token.line} 行，第 {token.column} 列：{message}")

class FunctionBody(list):
    def __init__(self, statements, global_names, local_names):
        super().__init__(statements)
        self.global_names = global_names
        self.local_names = local_names

class Environment(dict):
    """Function locals with live global lookup and explicit global writes."""

    def __init__(self, globals, body):
        super().__init__()
        self.globals = globals
        self.global_names = body.global_names
        self.local_names = body.local_names

    def __contains__(self, name):
        if name in self.global_names:
            return name in self.globals
        return (dict.__contains__(self, name)
                or (name not in self.local_names and name in self.globals))

    def __getitem__(self, name):
        if name in self.global_names:
            return self.globals[name]
        if dict.__contains__(self, name):
            return dict.__getitem__(self, name)
        if name in self.local_names:
            raise KeyError(name)
        return self.globals[name]

    def __setitem__(self, name, value):
        if name in self.global_names:
            self.globals[name] = value
        else:
            dict.__setitem__(self, name, value)

class Flow(Exception):
    def __init__(self, kind, token, value=None):
        self.kind, self.token, self.value = kind, token, value

def display(value):
    if isinstance(value, Instance):
        return f'<{value.class_name} 对象>'
    if value is True:
        return 'true'
    if value is False:
        return 'false'
    if value is None:
        return 'null'
    return str(value)

@dataclass(eq=False)
class Instance:
    class_name: str
    fields: dict = field(default_factory=dict)

@dataclass
class ClassReference:
    interpreter: object
    class_name: str
    token: Token = field(compare=False)

    def __call__(self, *args, **kwargs):
        return self.interpreter.construct(self.class_name, list(args), kwargs, self.token)

    def __str__(self):
        return f"<class '__main__.{self.class_name}'>"

@dataclass(frozen=True)
class TypeReference:
    name: str
    module: str = 'builtins'
    constructor: object = field(default=None, compare=False, repr=False)

    def __str__(self):
        qualified = self.name if self.module == 'builtins' else f'{self.module}.{self.name}'
        return f"<class '{qualified}'>"

    def __call__(self, *args, **kwargs):
        if self.constructor is None:
            raise TypeError(f'不能直接创建 {self.name} 类型')
        return self.constructor(*args, **kwargs)

@dataclass
class FunctionReference:
    interpreter: object
    owner: str
    name: str
    token: Token
    receiver: object = None

    def __call__(self, *args, **kwargs):
        return self.interpreter.call(self.owner, self.name, list(args), self.token,
                                     receiver=self.receiver, kwargs=kwargs)

class TailCall(Exception):
    def __init__(self, function, arguments, keywords, token, environment, discard):
        super().__init__()
        self.function = function
        self.arguments = arguments
        self.keywords = keywords
        self.token = token
        self.environment = environment
        self.discard = discard

@dataclass
class CompiledBody:
    function: object
    global_names: frozenset
    local_names: frozenset


def program_main(run, filename):
    try:
        run()
    except (FrogError, OSError, UnicodeError) as error:
        print(f'{filename}: {error}', file=sys.stderr)
        return 1
    except RecursionError:
        print(f'{filename}: 递归层数过深，请为递归调用设置停止条件', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('运行已中断', file=sys.stderr)
        return 130
    return 0


class Runtime:
    def run(self, initialize, files=None, sources=None, entry_file=None, root_files=None):
        self.setup_files(files or {}, sources or {})
        initialize(self, self.globals)
        if entry_file is not None:
            self.run_file_entry(entry_file, root_files if root_files is not None else list(self.file_bodies))
            return
        if 'Main' not in self.classes or 'main' not in self.classes['Main']:
            raise FrogError('找不到入口：请定义 classobj Main { deffunc main() { ... } }')
        params, _, token = self.classes['Main']['main']
        receiver = self.construct('Main', [], {}, token) if params and params[0] == RECEIVER_NAME else None
        self.call('Main', 'main', [], token, receiver=receiver)

    def name(self, name, env, owner, token):
        if name in env:
            return env[name]
        class_name = self.resolve_class(name, owner)
        if class_name is not None:
            return ClassReference(self, class_name, token)
        if isinstance(env, Environment) and name in env.local_names:
            fail(token, f'局部变量 {name} 在赋值前被使用')
        if name in self.classes.get(owner, {}) or name in ('int', 'float', 'str', 'len'):
            return FunctionReference(self, owner, name, token)
        fail(token, f'未定义的变量：{name}')

    def invoke_named(self, args, kwargs, name, token, env, owner, tail=False, discard=False):
        class_name = self.resolve_class(name, owner)
        if class_name is not None:
            return self.construct(class_name, args, kwargs, token)
        return self.invoke(args, kwargs, self.name(name, env, owner, token), token, env, tail, discard)

    def invoke(self, args, kwargs, function, token, env, tail=False, discard=False):
        try:
            if isinstance(function, InputNamespace):
                function = function.function
            if not callable(function):
                fail(token, '该值不可调用')
            if isinstance(function, FunctionReference):
                if tail and function.name in self.classes.get(function.owner, {}):
                    raise TailCall(function, args, kwargs, token, env, discard)
                return self.call(function.owner, function.name, args, token, env,
                                 receiver=function.receiver, kwargs=kwargs)
            if isinstance(function, TypeReference) and isinstance(function.constructor, FunctionReference):
                constructor = function.constructor
                return self.call(constructor.owner, constructor.name, args, token, env, kwargs=kwargs)
            return function(*args, **kwargs)
        except RecursionError:
            raise
        except (TypeError, ValueError, ZeroDivisionError, OverflowError, OSError, LookupError, RuntimeError) as error:
            fail(token, f'运算失败：{error}')

    def attribute(self, value, name, token):
        try:
            return self.member(value, name, token)
        except (TypeError, ValueError, OSError, LookupError, RuntimeError) as error:
            fail(token, f'运算失败：{error}')

    @staticmethod
    def index(value, key, token):
        try:
            return value[key]
        except (TypeError, ValueError, OSError, LookupError, RuntimeError) as error:
            fail(token, f'运算失败：{error}')

    @staticmethod
    def unary(value, token):
        try:
            return not value if token.kind == '!' else (-value if token.kind == '-' else +value)
        except (TypeError, ValueError, OverflowError) as error:
            fail(token, f'运算失败：{error}')

    def operation(self, left, right, token):
        try:
            return self.binary(token, left, right)
        except (TypeError, ValueError, ZeroDivisionError, OverflowError, OSError, LookupError, RuntimeError) as error:
            fail(token, f'运算失败：{error}')

    @staticmethod
    def field_storage(value, token):
        if not isinstance(value, Instance):
            fail(token, '只能给 Frog 对象设置属性')
        return value.fields

    def assign(self, storage, name, value, token, field=False):
        if token.kind != '=':
            if name not in storage:
                fail(token, f'未定义的属性：{name}' if field else f'未定义的变量：{name}')
            kind = '+' if token.kind == '++' else '-' if token.kind == '--' else token.kind[0]
            value = self.operation(storage[name], value, Token(kind, kind, token.line, token.column))
        storage[name] = value

    def run_file_entry(self, name, root_files):
        if name not in root_files:
            raise FrogError(f'找不到入口：请在当前源码中定义与文件名同名的 File {name} {{ deffunc main() {{ ... }} }}')
        if 'main' not in self.classes[name]:
            raise FrogError(f'File {name} 需要定义 deffunc main()')
        self.initialize_file(name)
        self.call(name, 'main', [], self.classes[name]['main'][2])

    def setup_files(self, files, sources):
        self.file_bodies = files
        self.file_states = {}
        self.file_globals = {}
        self.file_modules = {}
        for name in files:
            namespace = ChainMap({}, self.globals)
            for method, (_, _, token) in self.classes[name].items():
                namespace[method] = FunctionReference(self, name, method, token)
            for child in self.classes:
                if child.rpartition('.')[0] == name:
                    namespace[child.rpartition('.')[2]] = ClassReference(self, child, Token('NAME', child, 1, 1))
            self.file_globals[name] = namespace
            self.file_modules[name] = Namespace(namespace)
            self.modules['$file:' + name] = self.file_modules[name]
            if name not in {'gui', 'json', 'os', 'pathlib', 'time', 'output', 'input', 'frog'}:
                self.modules[name] = self.file_modules[name]
        for key, exports in sources.items():
            self.modules[key] = Namespace({name: self.file_modules[name] if name in files else
                ClassReference(self, name, Token('NAME', name, 1, 1)) for name in exports})
            # A file whose stem matches its File block exposes that block directly
            # through the normal logical import path.
        self.source_exports = sources

    def module_globals(self, owner):
        scope = owner.split('.', 1)[0]
        if scope in self.file_globals:
            self.initialize_file(scope)
            return self.file_globals[scope]
        return self.globals

    def initialize_file(self, name):
        if name not in self.file_bodies or self.file_states.get(name) == 'ready':
            return
        if self.file_states.get(name) == 'loading':
            return  # declarations exist already, allowing mutually imported modules
        self.file_states[name] = 'loading'
        try:
            self.execute_file(name)
        except BaseException:
            self.file_states.pop(name, None)
            raise
        self.file_states[name] = 'ready'

    def import_module(self, module, selected, alias, env, token):
        try:
            if module in self.source_exports:
                for name in self.source_exports[module]:
                    self.initialize_file(name)
            if module.startswith('$file:'):
                self.initialize_file(module[6:])
            elif module not in {'gui', 'json', 'os', 'pathlib', 'time', 'output', 'input', 'frog'}:
                self.initialize_file(module)
            if module not in self.modules:
                self.modules[module] = load_module(module)
            value = self.modules[module]
            env[alias] = self.member(value, selected, token) if selected else value
        except (ImportError, RuntimeError) as error:
            fail(token, str(error))

    def execute_file(self, name):
        self.file_bodies[name](self, self.file_globals[name])

    @staticmethod
    def iterable(value, token):
        try:
            return iter(value)
        except TypeError:
            fail(token, 'for in 需要可遍历的值')

    def __init__(self, classes):
            self.classes = classes
            self.modules = {}
            self.globals = {}
            self.type_cache = {}
            for name in ('int', 'float', 'str', 'bool', 'type', 'range'):
                constructor = FunctionReference(self, '', name, Token('NAME', name, 1, 1))
                reference = TypeReference(name, constructor=constructor)
                self.globals[name] = reference
                self.type_cache[('builtins', name)] = reference
            for name in ('output', 'input', 'os', 'frog'):
                self.modules[name] = Namespace({
                    member: FunctionReference(self, '', f'{name}.{member}', Token('NAME', name, 1, 1))
                    for member in {'output': ['print'], 'input': ['read'], 'os': ['run'], 'frog': ['help']}[name]
                })
                if name == 'input':
                    self.modules[name] = InputNamespace(
                        FunctionReference(self, '', 'input', Token('NAME', 'input', 1, 1)),
                        self.modules[name].members['read'])
                if name == 'frog':
                    self.modules[name].members['version'] = VERSION
                if name != 'os':
                    self.globals[name] = self.modules[name]

    def type_of(self, value, token):
            if isinstance(value, Instance):
                return ClassReference(self, value.class_name, token)
            if isinstance(value, (ClassReference, TypeReference, Factory)):
                return self.type_cache[('builtins', 'type')]
            if isinstance(value, FunctionReference):
                name = 'method' if value.receiver is not None else (
                    'builtin_function_or_method' if value.name in ('len', 'output.print', 'input', 'input.read', 'os.run', 'frog.help') else 'function')
                module, constructor = 'builtins', None
            elif isinstance(value, Namespace):
                if value.native_type is not None or '_widget' in value.members:
                    native_type = value.native_type or type(value.members['_widget'])
                    name, module, constructor = native_type.__name__, native_type.__module__, None
                else:
                    name, module, constructor = 'module', 'builtins', None
            else:
                native_type = type(value)
                name, module, constructor = native_type.__name__, native_type.__module__, native_type
            key = (module, name)
            if key not in self.type_cache:
                self.type_cache[key] = TypeReference(name, module, constructor)
            return self.type_cache[key]

    def member(self, value, name, token):
            if isinstance(value, (ClassReference, TypeReference)) and name in ('__name__', '__qualname__', '__module__'):
                if isinstance(value, ClassReference):
                    if name == '__module__':
                        return '__main__'
                    return value.class_name.rsplit('.', 1)[-1] if name == '__name__' else value.class_name
                return value.module if name == '__module__' else value.name
            if isinstance(value, (Instance, ClassReference)):
                if isinstance(value, Instance) and name in value.fields:
                    return value.fields[name]
                nested = f'{value.class_name}.{name}'
                if nested in self.classes:
                    return ClassReference(self, nested, token)
                if name not in self.classes[value.class_name]:
                    fail(token, f'未定义的函数或属性：{value.class_name}.{name}')
                receiver = value if isinstance(value, Instance) else None
                return FunctionReference(self, value.class_name, name, token, receiver)
            if name.startswith('_'):
                fail(token, f'无法访问内部成员：{name}')
            if isinstance(value, Namespace):
                if name not in value.members:
                    fail(token, f'没有成员：{name}')
                return value.members[name]
            if isinstance(value, Path):
                return path_member(value, name)
            fail(token, f'该值不是对象，无法访问成员 {name}')

    def help_text(self, value):
            if isinstance(value, str):
                if value == 'topics':
                    return 'Frog help topics:\n' + '\n'.join(sorted(TOPICS))
                if value in TOPICS:
                    return TOPICS[value]
                if value in self.classes:
                    value = ClassReference(self, value, Token('NAME', value, 1, 1))
                else:
                    owner, _, method = value.rpartition('.')
                    if method in self.classes.get(owner, {}):
                        value = FunctionReference(self, owner, method, Token('NAME', method, 1, 1))
                    else:
                        return f'No help found for {value!r}. Use frog.help("topics").'
            if isinstance(value, Instance):
                value = ClassReference(self, value.class_name, Token('NAME', value.class_name, 1, 1))
            if isinstance(value, ClassReference):
                name = value.class_name
                lines = [f'Help on class {name}:']
                for method, (params, _, _) in self.classes[name].items():
                    lines.append(f'  {method}({", ".join(params)})')
                children = [key for key in self.classes if key.rpartition('.')[0] == name]
                if children:
                    lines.append('  Nested classes: ' + ', '.join(children))
                return '\n'.join(lines)
            if isinstance(value, FunctionReference):
                if value.name in TOPICS:
                    return TOPICS[value.name]
                params, _, _ = self.classes[value.owner][value.name]
                return f'Help on function {value.owner}.{value.name}({", ".join(params)}):'
            if isinstance(value, TypeReference):
                return TOPICS.get(value.name, f'Help on type {value.name}.')
            for module, namespace in self.modules.items():
                if value is namespace:
                    return TOPICS.get(module, f'Help on module {module}.')
                for member, target in namespace.members.items():
                    if value is target:
                        name = f'{module}.{member}'
                        return TOPICS.get(name, f'Help on {name}:\n' + TOPICS.get(module, ''))
            if isinstance(value, Namespace):
                return 'Available members:\n' + '\n'.join(sorted(k for k in value.members if not k.startswith('_')))
            return TOPICS.get(type(value).__name__, f'Help on value of type {type(value).__name__}.')

    def construct(self, name, args, kwargs, token):
            instance = Instance(name)
            if 'init' in self.classes[name]:
                result = self.call(name, 'init', args, token, receiver=instance, kwargs=kwargs)
                if result is not None:
                    fail(token, f'{name}.init 不能返回非 null 的值')
            elif args or kwargs:
                fail(token, f'{name} 没有 init，创建对象时不接受参数')
            return instance

    def call(self, owner, name, args, token, env=None, receiver=None, kwargs=None):
            discard_result = False
            while True:
                try:
                    result = self.call_once(owner, name, args, token, env, receiver, kwargs)
                    return None if discard_result else result
                except TailCall as pending:
                    function = pending.function
                    owner, name = function.owner, function.name
                    args, kwargs = pending.arguments, pending.keywords
                    token, env = pending.token, pending.environment
                    receiver = function.receiver
                    discard_result = discard_result or pending.discard

    def call_once(self, owner, name, args, token, env=None, receiver=None, kwargs=None):
            kwargs = kwargs or {}
            if kwargs and name in ('os.run', 'output.print', 'input', 'input.read', 'frog.help', 'int', 'float', 'str', 'bool', 'type', 'len', 'range'):
                fail(token, f'{name} 不接受关键字参数')
            if name == 'frog.help':
                if len(args) > 1:
                    fail(token, 'frog.help 最多接受一个参数')
                print(self.help_text(args[0]) if args else OVERVIEW)
                return None
            if name == 'os.run':
                if len(args) != 1 or not isinstance(args[0], str):
                    fail(token, 'os.run 需要一个字符串参数：os.run("命令")')
                sys.stdout.flush()
                sys.stderr.flush()
                try:
                    return os.system(args[0])
                except (OSError, ValueError) as error:
                    fail(token, f'os.run 执行失败：{error}')
            if name == 'output.print':
                print(*(display(arg) for arg in args))
                return None
            if name in ('input', 'input.read'):
                if len(args) > 1:
                    fail(token, f'{name} 最多接受一个提示字符串')
                try:
                    return input(display(args[0]) if args else '')
                except EOFError:
                    fail(token, '输入已结束')
            if name == 'range':
                if not 1 <= len(args) <= 3:
                    fail(token, 'range 需要 1 到 3 个整数参数')
                try:
                    return range(*args)
                except (TypeError, ValueError) as error:
                    fail(token, f'range 参数错误：{error}')
            if name == 'type':
                if len(args) != 1:
                    fail(token, f'type 需要一个参数，实际传入 {len(args)} 个')
                return self.type_of(args[0], token)
            if name in ('int', 'float', 'str', 'bool', 'len'):
                if len(args) != 1:
                    fail(token, f'{name} 需要一个参数')
                return {'int': int, 'float': float, 'str': display, 'bool': bool, 'len': len}[name](args[0])
            if '.' in name:
                owner, name = name.split('.', 1)
                if env is not None and owner in env:
                    instance = env[owner]
                    if not isinstance(instance, Instance):
                        fail(token, f'变量 {owner} 不是对象，无法调用方法 {name}')
                    owner = instance.class_name
            methods = self.classes.get(owner, {})
            if name not in methods:
                fail(token, f'未定义的函数：{owner}.{name}')
            params, body, definition = methods[name]
            local = Environment(self.module_globals(owner), body)
            if receiver is not None and params and params[0] == RECEIVER_NAME:
                local[RECEIVER_NAME] = receiver
                params = params[1:]
            if not kwargs and len(params) != len(args):
                fail(token, f'{owner}.{name} 需要 {len(params)} 个参数，实际传入 {len(args)} 个')
            if len(args) > len(params):
                fail(token, f'{owner}.{name} 位置参数过多')
            bound = dict(zip(params, args))
            for key, value in kwargs.items():
                if key not in params:
                    fail(token, f'{owner}.{name} 没有参数：{key}')
                if key in bound:
                    fail(token, f'参数重复传入：{key}')
                bound[key] = value
            missing = [param for param in params if param not in bound]
            if missing:
                fail(token, f'{owner}.{name} 缺少参数：{", ".join(missing)}')
            local.update(bound)
            try:
                return body.function(self, local)
            except Flow as flow:
                if flow.kind == 'return':
                    return flow.value
                fail(flow.token, f'{flow.kind} 只能用在循环中')
            return None

    def resolve_class(self, name, owner):
            scope = owner
            while scope:
                qualified = f'{scope}.{name}'
                if qualified in self.classes and qualified not in getattr(self, 'file_bodies', {}):
                    return qualified
                scope = scope.rpartition('.')[0]
            return name if name in self.classes and name not in getattr(self, 'file_bodies', {}) else None

    @staticmethod
    def binary(token, left, right):
            op = token.kind
            if op == '+': return left + right
            if op == '-': return left - right
            if op == '*': return left * right
            if op == '/': return left / right
            if op == '%': return left % right
            if op == '==': return left == right
            if op == '!=': return left != right
            if op == '<': return left < right
            if op == '>': return left > right
            if op == '<=': return left <= right
            if op == '>=': return left >= right
            fail(token, f'未知运算符：{op}')
