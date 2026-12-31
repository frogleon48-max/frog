#!/usr/bin/env python3
"""Frog language: lexer, recursive-descent parser, and tree-walking interpreter."""

from __future__ import annotations
from collections import ChainMap

import argparse
from dataclasses import dataclass, field
import os
from pathlib import Path
import sys

from frog_stdlib import Factory, InputNamespace, Namespace, load_module, path_member
from frog_help import OVERVIEW, TOPICS, VERSION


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


def tokenize(source):
    tokens = []
    i, line, column = 0, 1, 1

    def advance():
        nonlocal i, line, column
        char = source[i]
        i += 1
        if char == '\n':
            line, column = line + 1, 1
        else:
            column += 1
        return char

    while i < len(source):
        char = source[i]
        start = Token('', '', line, column)
        if char in ' \t\r':
            advance()
        elif char == '\n':
            tokens.append(Token('NEWLINE', advance(), start.line, start.column))
        elif char == '#' or source.startswith('//', i):
            while i < len(source) and source[i] != '\n':
                advance()
        elif source.startswith('/*', i):
            advance()
            advance()
            while i < len(source) and not source.startswith('*/', i):
                if source[i] == '\n':
                    tokens.append(Token('NEWLINE', '\n', line, column))
                advance()
            if i == len(source):
                fail(start, '块注释没有结束，缺少 */')
            advance()
            advance()
        elif char in '\"\'':
            quote = advance()
            value = ''
            escapes = {'n': '\n', 't': '\t', 'r': '\r', '\\': '\\', '"': '"', "'": "'"}
            while i < len(source) and source[i] != quote:
                if source[i] == '\n':
                    fail(start, '字符串没有结束')
                c = advance()
                if c == '\\':
                    if i == len(source):
                        fail(start, '字符串没有结束')
                    c = advance()
                    if c not in escapes:
                        fail(start, f'不支持的转义字符：\\{c}')
                    c = escapes[c]
                value += c
            if i == len(source):
                fail(start, '字符串没有结束')
            advance()
            tokens.append(Token('STRING', value, start.line, start.column))
        elif char.isdigit():
            begin = i
            while i < len(source) and source[i].isdigit():
                advance()
            if i + 1 < len(source) and source[i] == '.' and source[i + 1].isdigit():
                advance()
                while i < len(source) and source[i].isdigit():
                    advance()
            number = source[begin:i]
            tokens.append(Token('NUMBER', float(number) if '.' in number else int(number), start.line, start.column))
        elif char.isalpha() or char == '_':
            begin = i
            while i < len(source) and (source[i].isalnum() or source[i] == '_'):
                advance()
            tokens.append(Token('NAME', source[begin:i], start.line, start.column))
        else:
            pair = source[i:i + 2]
            if pair in ('++', '--', '+=', '-=', '*=', '/=', '%=', '==', '!=', '<=', '>=', '&&', '||'):
                advance()
                advance()
                tokens.append(Token(pair, pair, start.line, start.column))
            elif char in '{}[]();,.+-*/%=<>!':
                advance()
                tokens.append(Token(char, char, start.line, start.column))
            else:
                fail(start, f'无法识别的字符：{char!r}')
    tokens.append(Token('EOF', '', line, column))
    return tokens


class Program(dict):
    def __init__(self):
        super().__init__()
        self.imports = []
        self.files = {}
        self.sources = {}
        self.entry_file = None
        self.root_files = []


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


def function_scope(body, params=(), module=False):
    declared, used, bound = set(), set(), set(params)

    def expression(node):
        if isinstance(node, tuple):
            if node and node[0] == 'name':
                used.add(node[2])
            else:
                for part in node:
                    expression(part)
        elif isinstance(node, list):
            for part in node:
                expression(part)
        elif isinstance(node, dict):
            for part in node.values():
                expression(part)

    def statements(nodes, in_loop=False):
        for kind, token, *parts in nodes:
            if module and kind == 'return':
                fail(token, 'return 只能用在函数中')
            if module and kind in ('break', 'continue') and not in_loop:
                fail(token, f'{kind} 只能用在循环中')
            if kind == 'global':
                for name in parts[0]:
                    if name in params:
                        fail(token, f'参数 {name} 不能声明为 global')
                    if name in used:
                        fail(token, f'变量 {name} 在 global 声明前已使用')
                    if name in bound:
                        fail(token, f'变量 {name} 在 global 声明前已赋值')
                    declared.add(name)
            elif kind == 'assign':
                target, value = parts
                if target[0] == 'name':
                    bound.add(target[2])
                else:
                    expression(target[2])
                expression(value)
            elif kind == 'import':
                bound.add(parts[2])
            elif kind == 'if':
                expression(parts[0])
                statements(parts[1], in_loop)
                statements(parts[2], in_loop)
            elif kind == 'while':
                expression(parts[0])
                statements(parts[1], True)
            elif kind == 'for':
                init, condition, step, loop_body = parts
                statements([init] if init else [])
                expression(condition)
                statements([step] if step else [])
                statements(loop_body, True)
            elif kind == 'foreach':
                bound.add(parts[0])
                expression(parts[1])
                statements(parts[2], True)
            else:
                expression(parts)

    statements(body)
    return FunctionBody(body, declared, bound - declared)


class Parser:
    PRECEDENCE = {'||': 1, '&&': 2, '==': 3, '!=': 3, '<': 4, '>': 4, '<=': 4, '>=': 4,
                  '+': 5, '-': 5, '*': 6, '/': 6, '%': 6}

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    @property
    def current(self):
        return self.tokens[self.pos]

    def is_at(self, value):
        return self.current.kind == value or (self.current.kind == 'NAME' and self.current.value == value)

    def accept(self, value):
        if self.is_at(value):
            result = self.current
            self.pos += 1
            return result
        return None

    def expect(self, value):
        token = self.accept(value)
        if token is None:
            fail(self.current, f'需要 {value}，实际为 {self.current.value!r}')
        return token

    def newlines(self):
        while self.accept('NEWLINE'):
            pass

    def separators(self):
        while self.accept('NEWLINE') or self.accept(';'):
            pass

    def parse(self):
        classes = Program()
        self.separators()
        while not self.is_at('EOF'):
            if self.is_at('File'):
                self.file_definition(classes)
            elif self.is_at('classobj'):
                self.class_definition(classes)
            else:
                classes.imports.append(self.statement())
            self.separators()
        function_scope(classes.imports, module=True)
        return classes

    def file_definition(self, classes):
        self.expect('File')
        name = self.expect('NAME')
        if name.value in classes:
            fail(name, f'重复的 File 或类：{name.value}')
        classes.files[name.value] = []
        self.class_definition(classes, file_name=name)
        function_scope(classes.files[name.value], module=True)

    def class_definition(self, classes, parent='', file_name=None):
        if file_name is None:
            self.expect('classobj')
        name = file_name or self.expect('NAME')
        qualified = f'{parent}.{name.value}' if parent else name.value
        if qualified in classes:
            fail(name, f'重复的类：{qualified}')
        if parent and name.value in classes[parent]:
            fail(name, f'类与函数重名：{qualified}')
        self.newlines()
        self.expect('{')
        methods = {}
        classes[qualified] = methods
        self.separators()
        while not self.is_at('}'):
            if self.is_at('EOF'):
                fail(self.current, '类没有结束，缺少 }')
            if self.is_at('classobj'):
                self.class_definition(classes, qualified)
                self.separators()
                continue
            if file_name is not None and not self.is_at('deffunc'):
                classes.files[qualified].append(self.statement())
                self.separators()
                continue
            self.expect('deffunc')
            method = self.expect('NAME')
            self.expect('(')
            params = []
            self.newlines()
            if not self.is_at(')'):
                while True:
                    param = self.expect('NAME')
                    if param.value in params:
                        fail(param, '重复的参数名')
                    params.append(param.value)
                    self.newlines()
                    if not self.accept(','):
                        break
                    self.newlines()
            self.expect(')')
            body = self.block()
            if method.value in methods:
                fail(method, f'重复的函数：{method.value}')
            if f'{qualified}.{method.value}' in classes:
                fail(method, f'类与函数重名：{qualified}.{method.value}')
            methods[method.value] = (params, function_scope(body, params), method)
            self.separators()
        self.expect('}')

    def block(self):
        self.newlines()
        self.expect('{')
        body = []
        self.separators()
        while not self.is_at('}'):
            if self.is_at('EOF'):
                fail(self.current, '代码块没有结束，缺少 }')
            body.append(self.statement())
            self.separators()
        self.expect('}')
        return body

    def end_statement(self):
        if not (self.accept(';') or self.accept('NEWLINE') or self.is_at('}') or self.is_at('EOF')):
            fail(self.current, '语句后需要分号或换行')

    def import_statement(self):
        token = self.current
        selected = None
        if self.accept('from'):
            module = self.import_name()
            self.expect('import')
            selected = self.expect('NAME').value
        else:
            if not self.accept('imports'):
                self.expect('import')
            module = self.import_name()
        alias = selected or Path(module).stem
        if self.accept('as'):
            alias = self.expect('NAME').value
        self.end_statement()
        return ('import', token, module, selected, alias)

    def import_name(self):
        if self.current.kind == 'STRING':
            token = self.current
            self.pos += 1
            return token.value
        return self.expect('NAME').value

    def condition(self):
        result = self.expression()
        self.newlines()
        while self.is_at(','):
            comma = self.expect(',')
            self.newlines()
            right = self.expression()
            operator = Token('&&', '&&', comma.line, comma.column)
            result = ('binary', operator, result, right)
            self.newlines()
        return result

    def statement(self):
        token = self.current
        if self.accept('global'):
            names = [self.expect('NAME').value]
            while self.accept(','):
                names.append(self.expect('NAME').value)
            self.end_statement()
            return ('global', token, names)
        if self.is_at('import') or self.is_at('imports') or self.is_at('from'):
            return self.import_statement()
        if self.accept('for'):
            self.expect('(')
            self.newlines()
            if self.current.kind == 'NAME' and self.tokens[self.pos + 1].value == 'in':
                variable = self.expect('NAME').value
                self.expect('in')
                iterable = self.expression()
                self.newlines()
                self.expect(')')
                return ('foreach', token, variable, iterable, self.block())
            init = None if self.is_at(';') else self.simple()
            self.expect(';')
            self.newlines()
            condition = ('literal', token, True) if self.is_at(';') else self.condition()
            self.expect(';')
            self.newlines()
            step = None if self.is_at(')') else self.simple()
            self.expect(')')
            return ('for', token, init, condition, step, self.block())
        if self.accept('while') or self.accept('if'):
            self.expect('(')
            self.newlines()
            condition = self.condition()
            self.newlines()
            self.expect(')')
            body = self.block()
            if token.value == 'while':
                return ('while', token, condition, body)
            self.newlines()
            other = []
            if self.accept('else'):
                self.newlines()
                other = [self.statement()] if self.is_at('if') else self.block()
            return ('if', token, condition, body, other)
        if self.accept('return'):
            expr = None if self.current.kind in (';', 'NEWLINE', '}') else self.expression()
            self.end_statement()
            return ('return', token, expr)
        if self.accept('break') or self.accept('continue'):
            self.end_statement()
            return (token.value, token)
        result = self.simple()
        self.end_statement()
        return result

    def simple(self):
        expr = self.expression()
        if self.current.kind in ('=', '+=', '-=', '*=', '/=', '%=', '++', '--'):
            op = self.current
            self.pos += 1
            if expr[0] not in ('name', 'member'):
                fail(op, '赋值或自增的左侧必须是变量名或对象属性')
            value = ('literal', op, 1) if op.kind in ('++', '--') else self.expression()
            return ('assign', op, expr, value)
        return ('expr', expr[1], expr)

    def expression(self, minimum=1):
        token = self.current
        if self.accept('!') or self.accept('-') or self.accept('+'):
            left = ('unary', token, self.expression(7))
        elif self.accept('('):
            self.newlines()
            left = self.expression()
            self.newlines()
            self.expect(')')
        elif self.accept('NUMBER') or self.accept('STRING'):
            left = ('literal', token, token.value)
        elif self.accept('NAME'):
            if token.value in ('true', 'false', 'null'):
                left = ('literal', token, {'true': True, 'false': False, 'null': None}[token.value])
            else:
                left = ('name', token, token.value)
        else:
            fail(token, f'需要表达式，实际为 {token.value!r}')
        while self.current.kind in ('.', '(', '['):
            if self.accept('.'):
                member = self.expect('NAME')
                left = ('member', member, left, member.value)
            elif self.accept('['):
                index = self.expression()
                self.expect(']')
                left = ('index', token, left, index)
            else:
                self.expect('(')
                args, kwargs = [], {}
                self.newlines()
                if not self.is_at(')'):
                    while True:
                        if self.current.kind == 'NAME' and self.tokens[self.pos + 1].kind == '=':
                            key = self.expect('NAME')
                            self.expect('=')
                            if key.value in kwargs:
                                fail(key, f'重复的关键字参数：{key.value}')
                            kwargs[key.value] = self.expression()
                        else:
                            if kwargs:
                                fail(self.current, '位置参数必须放在关键字参数之前')
                            args.append(self.expression())
                        self.newlines()
                        if not self.accept(','):
                            break
                        self.newlines()
                        if self.is_at(')'):
                            break
                self.expect(')')
                left = ('invoke', token, left, args, kwargs)
        while self.PRECEDENCE.get(self.current.kind, 0) >= minimum:
            op = self.current
            self.pos += 1
            self.newlines()
            right = self.expression(self.PRECEDENCE[op.kind] + 1)
            left = ('binary', op, left, right)
        return left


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



def link_source(source, filename='<source>'):
    """Resolve source dependencies once, before execution or native code generation."""
    result = Program()
    loaded, pending = {}, []
    builtins = {'gui', 'json', 'os', 'pathlib', 'time', 'output', 'input', 'frog'}

    def scan(value, base):
        if isinstance(value, tuple):
            if value and value[0] == 'import':
                pending.append((value, base))
            else:
                for part in value:
                    scan(part, base)
        elif isinstance(value, (list, dict)):
            for part in (value.values() if isinstance(value, dict) else value):
                scan(part, base)

    def load(text, path):
        key = str(path.resolve())
        if key in loaded:
            return loaded[key]
        namespace = f'$source{len(loaded)}'
        loaded[key] = namespace
        try:
            program = Parser(tokenize(text)).parse()
        except FrogError as error:
            raise FrogError(f'{path.name}: {error}') from error
        exports = list(program.files) + [name for name in program if '.' not in name and name not in program.files]
        result.sources[namespace] = exports
        for name, methods in program.items():
            if name in result:
                raise FrogError(f'{path.name}: 重复的 File 或类：{name}')
            result[name] = methods
        result.files.update(program.files)
        result.imports.extend(program.imports)
        scan(program.imports, path.parent)
        scan(program.files, path.parent)
        for methods in program.values():
            for _, body, _ in methods.values():
                scan(body, path.parent)
        return namespace

    root = Path(filename) if filename != '<source>' else Path.cwd() / '<source>'
    root_namespace = load(source, root)
    result.root_files = [name for name in result.sources[root_namespace] if name in result.files]
    if result.root_files:
        if filename != '<source>':
            result.entry_file = root.stem
        else:
            # Source-string APIs have no filename: use the sole entry candidate.
            candidates = [name for name in result.root_files if 'main' in result[name]]
            result.entry_file = (candidates[0] if len(candidates) == 1 else
                                 'main' if 'main' in result.root_files else result.root_files[0])
    # Discover dependencies until no new source remains. Logical File imports may
    # refer to blocks declared in sources discovered by a later import.
    resolved = {}
    index = 0
    while index < len(pending):
        node, base = pending[index]
        index += 1
        module = node[2]
        if module in result.files or module in builtins:
            continue
        path = base / module
        if path.suffix != '.frog':
            path = path.with_name(path.name + '.frog')
        if path.is_file():
            namespace = load(path.read_text(encoding='utf-8-sig'), path)
            resolved[id(node)] = '$file:' + path.stem if path.stem in result.files and path.stem in result.sources[namespace] else namespace
        elif '/' in module or module.endswith('.frog'):
            fail(node[1], f'找不到源码文件：{module}')
    for node, _ in pending:
        if node[2] not in result.files and node[2] not in builtins and id(node) not in resolved:
            fail(node[1], f'未知模块，找不到 File 或源码文件：{node[2]}')

    def patch(value):
        if isinstance(value, tuple):
            if value and value[0] == 'import' and id(value) in resolved:
                return (*value[:2], resolved[id(value)], *value[3:])
            return tuple(patch(part) for part in value)
        if isinstance(value, FunctionBody):
            return FunctionBody([patch(part) for part in value], value.global_names, value.local_names)
        if isinstance(value, list):
            return [patch(part) for part in value]
        return value
    result.imports = patch(result.imports)
    result.files = {name: patch(body) for name, body in result.files.items()}
    for methods in result.values():
        for name, (params, body, token) in list(methods.items()):
            methods[name] = (params, patch(body), token)
    return result


class Interpreter:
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
        self.execute(self.file_bodies[name], self.file_globals[name], name)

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

    def run(self):
        self.setup_files(getattr(self.classes, 'files', {}), getattr(self.classes, 'sources', {}))
        self.execute(getattr(self.classes, 'imports', []), self.globals, 'Main')
        entry = getattr(self.classes, 'entry_file', None)
        if entry is not None:
            self.run_file_entry(entry, self.classes.root_files)
            return
        if 'Main' not in self.classes or 'main' not in self.classes['Main']:
            raise FrogError('找不到入口：请定义 classobj Main { deffunc main() { ... } }')
        params, _, token = self.classes['Main']['main']
        receiver = self.construct('Main', [], {}, token) if params and params[0] == RECEIVER_NAME else None
        self.call('Main', 'main', [], token, receiver=receiver)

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
            self.execute(body, local, owner, tail=True)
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

    def evaluate(self, node, env, owner, tail=False, discard=False):
        kind, token, *parts = node
        try:
            if kind == 'literal':
                return parts[0]
            if kind == 'name':
                name = parts[0]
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
            if kind == 'member':
                return self.member(self.evaluate(parts[0], env, owner), parts[1], token)
            if kind == 'index':
                return self.evaluate(parts[0], env, owner)[self.evaluate(parts[1], env, owner)]
            if kind == 'invoke':
                target, arguments, keywords = parts
                args = [self.evaluate(arg, env, owner) for arg in arguments]
                kwargs = {key: self.evaluate(arg, env, owner) for key, arg in keywords.items()}
                # Preserve a = a() when the class and a local variable share a name.
                if target[0] == 'name':
                    class_name = self.resolve_class(target[2], owner)
                    if class_name is not None:
                        return self.construct(class_name, args, kwargs, token)
                function = self.evaluate(target, env, owner)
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
            if kind == 'unary':
                value = self.evaluate(parts[0], env, owner)
                if token.kind == '!':
                    return not value
                return -value if token.kind == '-' else +value
            left = self.evaluate(parts[0], env, owner)
            if token.kind == '&&':
                return bool(left) and bool(self.evaluate(parts[1], env, owner))
            if token.kind == '||':
                return bool(left) or bool(self.evaluate(parts[1], env, owner))
            right = self.evaluate(parts[1], env, owner)
            return self.binary(token, left, right)
        except RecursionError:
            raise
        except (TypeError, ValueError, ZeroDivisionError, OverflowError, OSError, LookupError, RuntimeError) as error:
            fail(token, f'运算失败：{error}')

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

    def execute(self, body, env, owner, tail=False):
        for index, node in enumerate(body):
            last = tail and index == len(body) - 1
            kind, token, *parts = node
            if kind == 'global':
                continue
            elif kind == 'import':
                module, selected, alias = parts
                self.import_module(module, selected, alias, env, token)
            elif kind == 'foreach':
                variable, expression, loop_body = parts
                values = self.evaluate(expression, env, owner)
                try:
                    iterator = iter(values)
                except TypeError:
                    fail(token, 'for in 需要可遍历的值')
                for value in iterator:
                    env[variable] = value
                    try:
                        self.execute(loop_body, env, owner)
                    except Flow as flow:
                        if flow.kind == 'break':
                            break
                        if flow.kind != 'continue':
                            raise
            elif kind == 'assign':
                target, expr = parts
                if target[0] == 'name':
                    storage, name = env, target[2]
                    missing = f'未定义的变量：{name}'
                else:
                    instance = self.evaluate(target[2], env, owner)
                    if not isinstance(instance, Instance):
                        fail(token, '只能给 Frog 对象设置属性')
                    storage, name = instance.fields, target[3]
                    missing = f'未定义的属性：{instance.class_name}.{name}'
                value = self.evaluate(expr, env, owner)
                if token.kind != '=':
                    if name not in storage:
                        fail(token, missing)
                    op = '+' if token.kind == '++' else '-' if token.kind == '--' else token.kind[0]
                    try:
                        value = self.binary(Token(op, op, token.line, token.column), storage[name], value)
                    except (TypeError, ValueError, ZeroDivisionError, OverflowError) as error:
                        fail(token, f'运算失败：{error}')
                storage[name] = value
            elif kind == 'expr':
                self.evaluate(parts[0], env, owner, tail=last, discard=True)
            elif kind == 'return':
                raise Flow(kind, token, self.evaluate(parts[0], env, owner, tail=True) if parts[0] else None)
            elif kind in ('break', 'continue'):
                raise Flow(kind, token)
            elif kind == 'if':
                condition, yes, no = parts
                self.execute(yes if self.evaluate(condition, env, owner) else no, env, owner, tail=last)
            else:
                if kind == 'for':
                    init, condition, step, loop_body = parts
                    if init:
                        self.execute([init], env, owner)
                else:
                    condition, loop_body = parts
                    step = None
                while self.evaluate(condition, env, owner):
                    try:
                        self.execute(loop_body, env, owner)
                    except Flow as flow:
                        if flow.kind == 'break':
                            break
                        if flow.kind != 'continue':
                            raise
                    if step:
                        self.execute([step], env, owner)


def run_source(source, filename='<source>'):
    Interpreter(link_source(source, filename)).run()


def main():
    parser = argparse.ArgumentParser(description='Frog 编程语言解释器（Python 3.9+）')
    parser.add_argument('--version', action='version', version='Frog ' + VERSION)
    parser.add_argument('file', type=Path, help='要运行的 .frog 文件')
    parser.add_argument('--check', action='store_true', help='只检查语法，不执行')
    args = parser.parse_args()
    try:
        source = args.file.read_text(encoding='utf-8-sig')
        program = link_source(source, args.file)
        if args.check:
            print('语法检查通过')
        else:
            Interpreter(program).run()
    except (FrogError, OSError, UnicodeError) as error:
        print(f'{args.file}: {error}', file=sys.stderr)
        return 1
    except RecursionError:
        print(f'{args.file}: 递归层数过深，请为递归调用设置停止条件', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('\n运行已中断', file=sys.stderr)
        return 130
    return 0


if __name__ == '__main__':
    sys.exit(main())
