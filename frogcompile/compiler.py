"""Ahead-of-time compiler: Frog AST -> direct control flow -> Nuitka C/native."""

from pathlib import Path

from frog_frontend import Parser, tokenize, link_source


class Compiler:
    def __init__(self):
        self.lines = []
        self.tokens = {}
        self.serial = 0

    def line(self, level, text):
        self.lines.append('    ' * level + text)

    def token(self, token):
        key = (token.kind, token.value, token.line, token.column)
        if key not in self.tokens:
            self.tokens[key] = len(self.tokens)
        return f'_TOKENS[{self.tokens[key]}]'

    def expression(self, node, owner, tail=False, discard=False):
        kind, token, *parts = node
        loc = self.token(token)
        if kind == 'literal':
            return repr(parts[0])
        if kind == 'name':
            return f'_rt.name({parts[0]!r}, _env, {owner!r}, {loc})'
        if kind == 'member':
            return f'_rt.attribute({self.expression(parts[0], owner)}, {parts[1]!r}, {loc})'
        if kind == 'index':
            return f'_rt.index({self.expression(parts[0], owner)}, {self.expression(parts[1], owner)}, {loc})'
        if kind == 'unary':
            return f'_rt.unary({self.expression(parts[0], owner)}, {loc})'
        if kind == 'invoke':
            target, arguments, keywords = parts
            args = '[' + ', '.join(self.expression(arg, owner) for arg in arguments) + ']'
            kwargs = '{' + ', '.join(repr(key) + ': ' + self.expression(arg, owner)
                                     for key, arg in keywords.items()) + '}'
            # Frog evaluates argument expressions before resolving the target.
            if target[0] == 'name':
                return f'_rt.invoke_named({args}, {kwargs}, {target[2]!r}, {loc}, _env, {owner!r}, {tail}, {discard})'
            return f'_rt.invoke({args}, {kwargs}, {self.expression(target, owner)}, {loc}, _env, {tail}, {discard})'
        left, right = (self.expression(part, owner) for part in parts)
        if token.kind in ('&&', '||'):
            operator = 'and' if token.kind == '&&' else 'or'
            return f'(bool({left}) {operator} bool({right}))'
        return f'_rt.operation({left}, {right}, {loc})'

    def statements(self, body, owner, level, tail=False):
        if not body:
            self.line(level, 'pass')
        for index, (kind, token, *parts) in enumerate(body):
            last = tail and index == len(body) - 1
            loc = self.token(token)
            if kind == 'global':
                self.line(level, 'pass  # global binding is fixed at compile time')
            elif kind == 'import':
                module, selected, alias = parts
                self.line(level, f'_rt.import_module({module!r}, {selected!r}, {alias!r}, _env, {loc})')
            elif kind == 'assign':
                target, value = parts
                if target[0] == 'name':
                    storage, key, field = '_env', target[2], False
                else:
                    self.serial += 1
                    storage = f'_storage_{self.serial}'
                    self.line(level, f'{storage} = _rt.field_storage({self.expression(target[2], owner)}, {loc})')
                    key, field = target[3], True
                self.line(level, f'_rt.assign({storage}, {key!r}, {self.expression(value, owner)}, {loc}, {field})')
            elif kind == 'expr':
                self.line(level, self.expression(parts[0], owner, tail=last, discard=True))
            elif kind == 'return':
                value = self.expression(parts[0], owner, tail=True) if parts[0] else 'None'
                self.line(level, 'return ' + value)
            elif kind in ('break', 'continue'):
                self.line(level, f'raise Flow({kind!r}, {loc})')
            elif kind == 'if':
                condition, yes, no = parts
                self.line(level, f'if {self.expression(condition, owner)}:')
                self.statements(yes, owner, level + 1, tail=last)
                if no:
                    self.line(level, 'else:')
                    self.statements(no, owner, level + 1, tail=last)
            else:
                if kind == 'foreach':
                    name, iterable, loop = parts
                    self.serial += 1
                    variable = f'_item_{self.serial}'
                    self.line(level, f'for {variable} in _rt.iterable({self.expression(iterable, owner)}, {loc}):')
                    self.line(level + 1, f'_env[{name!r}] = {variable}')
                    step = None
                else:
                    if kind == 'for':
                        init, condition, step, loop = parts
                        if init:
                            self.statements([init], owner, level)
                    else:
                        condition, loop = parts
                        step = None
                    self.line(level, f'while {self.expression(condition, owner)}:')
                self.line(level + 1, 'try:')
                self.statements(loop, owner, level + 2)
                self.line(level + 1, 'except Flow as _flow:')
                self.line(level + 2, "if _flow.kind == 'break':")
                self.line(level + 3, 'break')
                self.line(level + 2, "if _flow.kind != 'continue':")
                self.line(level + 3, 'raise')
                if step:
                    self.statements([step], owner, level + 1)

    def compile(self, source, filename='<source>'):
        # A Compiler instance is reusable; no source state survives a compilation.
        self.lines, self.tokens, self.serial = [], {}, 0
        program = link_source(source, filename)
        records = []
        for class_name, methods in program.items():
            for method, (params, body, definition) in methods.items():
                function = f'_function_{len(records)}'
                self.line(0, f'def {function}(_rt, _env):')
                self.statements(body, class_name, 1, tail=True)
                self.line(1, 'return None')
                records.append((class_name, method, params, body, definition, function))
                self.line(0, '')
        file_initializers = {}
        for index, (name, body) in enumerate(program.files.items()):
            function = f'_file_{index}'
            file_initializers[name] = function
            self.line(0, f'def {function}(_rt, _env):')
            self.statements(body, name, 1)
            self.line(0, '')
        self.line(0, 'def _initialize(_rt, _env):')
        self.statements(program.imports, 'Main', 1)
        self.line(0, '')
        self.line(0, '_CLASSES = ' + repr({name: {} for name in program}))
        for owner, method, params, body, definition, function in records:
            self.line(0, f'_CLASSES[{owner!r}][{method!r}] = ({params!r}, '
                      f'CompiledBody({function}, frozenset({sorted(body.global_names)!r}), '
                      f'frozenset({sorted(body.local_names)!r})), {self.token(definition)})')
        self.line(0, '')
        self.line(0, 'def run_program():')
        initializers = '{' + ', '.join(repr(name) + ': ' + function for name, function in file_initializers.items()) + '}'
        self.line(1, f'Runtime(_CLASSES).run(_initialize, {initializers}, {program.sources!r}, {program.entry_file!r}, {program.root_files!r})')
        self.line(0, '')
        self.line(0, "if __name__ == '__main__':")
        self.line(1, f'raise SystemExit(program_main(run_program, {Path(filename).name!r}))')
        tokens = ',\n    '.join('Token(' + ', '.join(repr(value) for value in key) + ')' for key in self.tokens)
        header = ('# Generated from Frog source. Execution contains no parser or AST interpreter.\n'
                  'from frog_runtime import Runtime, Token, CompiledBody, Flow, program_main\n\n'
                  '_TOKENS = [\n    ' + tokens + '\n]\n\n')
        return header + '\n'.join(self.lines) + '\n'


def run_source(source, filename='<source>'):
    """Development mode: run the generated control flow with CPython."""
    namespace = {'__name__': '_frog_generated_'}
    generated = Compiler().compile(source, filename)
    exec(compile(generated, '<frog-compiled>', 'exec'), namespace)
    namespace['run_program']()
