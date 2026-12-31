#!/usr/bin/env python3
"""Compile a .frog program into a standalone native executable."""

import argparse
from contextlib import contextmanager
import errno
import importlib.util
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

from compiler import Compiler, run_source
from frog_frontend import Parser, tokenize, link_source
from frog_runtime import FrogError, program_main
from frog_help import VERSION

ROOT = Path(__file__).resolve().parent
RUNTIME_FILES = ('frog_runtime.py', 'frog_stdlib.py', 'frog_help.py')


def prepare_generated(source, filename, destination):
    generated = Compiler().compile(source, filename)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(generated, encoding='utf-8')
    for name in RUNTIME_FILES:
        target = destination.parent / name
        if (ROOT / name).resolve() != target.resolve():
            shutil.copy2(ROOT / name, target)
    assets = destination.parent / 'assets'
    assets.mkdir(exist_ok=True)
    if (ROOT / 'assets/frog.png').resolve() != (assets / 'frog.png').resolve():
        shutil.copy2(ROOT / 'assets/frog.png', assets / 'frog.png')
    return destination


@contextmanager
def build_workspace(output, keep=False):
    if keep:
        yield output.parent / '.frog-build' / output.stem, output.parent / '.nuitka-cache'
        return
    directory = Path(tempfile.mkdtemp(prefix='frogc-build-'))
    try:
        yield directory, directory / '.nuitka-cache'
    except BaseException:
        print(f'Build files kept for diagnostics: {directory}', file=sys.stderr)
        raise
    else:
        try:
            shutil.rmtree(directory)
        except OSError as error:
            print(f'Program built successfully, but temporary cleanup failed: {directory}: {error}',
                  file=sys.stderr)


def publish_file(source, destination):
    try:
        source.replace(destination)
    except OSError as error:
        if error.errno != errno.EXDEV:
            raise
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(prefix='.' + destination.name + '-',
                                             dir=destination.parent, delete=False) as stream:
                temporary = Path(stream.name)
            shutil.copy2(source, temporary)
            temporary.replace(destination)
            source.unlink()
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()


def native_command(generated, output, onefile=False, jobs=None, keep_build=False):
    build_directory = generated.parent / 'native' if onefile else output.parent
    args = [sys.executable, '-m', 'nuitka', '--mode=' + ('onefile' if onefile else 'standalone'),
            '--enable-plugin=tk-inter', '--update-check=never', '--no-progressbar',
            '--disable-ccache', '--output-dir=' + str(build_directory),
            '--output-filename=' + output.name,
            '--include-data-files=' + str(generated.parent / 'assets/frog.png') + '=assets/frog.png']
    if not keep_build:
        args.append('--remove-output')
    if jobs:
        args.append('--jobs=' + str(jobs))
    args.append(str(generated))
    return args


def run_hint(executable):
    try:
        relative = os.path.relpath(executable, Path.cwd())
    except ValueError:
        relative = str(executable)
    if sys.platform == 'win32':
        if not Path(relative).is_absolute() and not relative.startswith('.'):
            relative = '.\\' + relative
        return subprocess.list2cmdline([relative])
    if not Path(relative).is_absolute() and not relative.startswith('.'):
        relative = './' + relative
    return shlex.quote(relative)


def run_native(argv):
    parser = argparse.ArgumentParser(prog='frogc run', description='Run an already compiled native program')
    parser.add_argument('program', help='Program name, such as fb, or a path to its executable')
    parser.add_argument('arguments', nargs=argparse.REMAINDER, help='Arguments passed to the program')
    args = parser.parse_args(argv)
    requested = Path(args.program).expanduser()
    name = requested.stem if requested.suffix == '.frog' else requested.name
    directory_name = Path(name).stem if Path(name).suffix == '.exe' else name
    candidates = []
    if requested.suffix != '.frog':
        if requested.is_dir() and requested.name.endswith('.dist'):
            candidates.append(requested / requested.name[:-5])
        candidates.extend([requested, requested.parent / (directory_name + '.dist') / name])
    candidates.append(requested.with_suffix('.frogout'))
    candidates.append(Path('dist') / (directory_name + '.dist') / name)
    candidates.append(Path('dist') / name)
    if sys.platform == 'win32':
        candidates += [path.with_suffix('.exe') for path in candidates if path.suffix != '.exe']
    executable = next((path.resolve() for path in candidates
                       if path.is_file() and os.access(path, os.X_OK)), None)
    if executable is None:
        print(f'找不到已编译的程序：{args.program}。请先执行 frogc 文件.frog 编译。', file=sys.stderr)
        return 1
    try:
        arguments = args.arguments[1:] if args.arguments[:1] == ['--'] else args.arguments
        result = subprocess.run([str(executable), *arguments])
        return result.returncode if result.returncode >= 0 else 128 - result.returncode
    except OSError as error:
        print(f'{executable}: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ['run']:
        return run_native(argv[1:])
    if argv[:1] == ['compile']:
        argv = argv[1:]
    parser = argparse.ArgumentParser(prog='frogc', description='Frog Compile: .frog -> C -> native executable',
                                     epilog='Compile: frogc file.frog | Run: ./file.frogout (Windows: .\\file.frogout)')
    parser.add_argument('--version', action='version', version='Frog Compile ' + VERSION)
    parser.add_argument('file', type=Path, help='Frog source file (same syntax as the interpreted edition)')
    parser.add_argument('-o', '--output', type=Path, help='Output path; defaults to <source>.frogout beside the source')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Check syntax only')
    mode.add_argument('--run', action='store_true', help='Preview generated code using Python (not a native build)')
    mode.add_argument('--emit-python', type=Path, metavar='FILE', help='Write generated code and runtime support')
    packaging = parser.add_mutually_exclusive_group()
    packaging.add_argument('--onefile', dest='onefile', action='store_true',
                           help='Bundle into one executable (default)')
    packaging.add_argument('--standalone', dest='onefile', action='store_false',
                           help='Keep the runtime in a .dist directory instead of a single file')
    parser.set_defaults(onefile=True)
    parser.add_argument('--jobs', type=int, help='Number of native C compilation jobs')
    parser.add_argument('--keep-build', action='store_true',
                        help='Keep build files and the Nuitka cache after success (default: clean automatically)')
    args = parser.parse_args(argv)
    try:
        source = args.file.read_text(encoding='utf-8-sig')
        if args.check:
            link_source(source, args.file)
            print('语法检查通过')
            return 0
        if args.run:
            return program_main(lambda: run_source(source, args.file), args.file)
        if args.emit_python:
            destination = prepare_generated(source, args.file, args.emit_python.resolve())
            print(f'Generated source: {destination}')
            return 0
        if importlib.util.find_spec('nuitka') is None:
            parser.error('Native builds require Nuitka: python3 -m pip install -r requirements-build.txt')
        output = (args.output or args.file.with_suffix('.frogout')).resolve()
        if output == args.file.resolve():
            parser.error('The output must not overwrite the Frog source file')
        if args.jobs is not None and args.jobs < 1:
            parser.error('--jobs must be positive')
        entry_name = '__frog_program' if args.onefile else output.stem
        output.parent.mkdir(parents=True, exist_ok=True)
        with build_workspace(output, args.keep_build) as (workspace, cache):
            generated = workspace / (entry_name + '.py')
            prepare_generated(source, args.file, generated)
            environment = dict(os.environ)
            environment.setdefault('NUITKA_CACHE_DIR', str(cache))
            subprocess.run(native_command(generated, output, args.onefile, args.jobs, args.keep_build),
                           env=environment, check=True)
            actual = (generated.parent / 'native' / output.name if args.onefile
                      else output.parent / (output.stem + '.dist') / output.name)
            if sys.platform == 'win32' and not actual.exists():
                actual = next((candidate for candidate in (actual.with_name(actual.name + '.exe'),
                                                           actual.with_suffix('.exe')) if candidate.is_file()), actual)
            if not actual.is_file():
                raise FrogError('Native compiler completed but the output was not found: ' + str(actual))
            if args.onefile:
                publish_file(actual, output)
                actual = output
        print(f'Native executable: {actual}')
        print('Run: ' + run_hint(actual))
        if not args.onefile:
            print('Distribute the entire ' + actual.parent.name + ' directory, not just the executable.')
        return 0
    except subprocess.CalledProcessError as error:
        return error.returncode
    except (FrogError, OSError, UnicodeError) as error:
        print(f'{args.file}: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Compilation interrupted.', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
