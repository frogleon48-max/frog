"""Frog syntax snapshot shared with the interpreted edition; compile-time only."""
from __future__ import annotations
from pathlib import Path
from dataclasses import dataclass

from frog_runtime import FrogError,Token,fail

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

