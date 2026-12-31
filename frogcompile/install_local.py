"""Install frogc beside Python, using an independent compiler source snapshot."""

import os
from pathlib import Path
import shlex
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FILES = ('frogcompile.py', 'compiler.py', 'frog_frontend.py', 'frog_runtime.py',
         'frog_stdlib.py', 'frog_help.py')


def main():
    if os.name == 'nt':
        raise SystemExit('This installer supports macOS/Linux; use python frogcompile.py on Windows.')
    interpreter = Path(sys.executable).absolute()
    library = Path(sys.prefix) / 'lib/frog-compile'
    library.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copy2(ROOT / name, library / name)
    (library / 'assets').mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'assets/frog.png', library / 'assets/frog.png')
    launcher = interpreter.parent / 'frogc'
    content = ('#!/bin/sh\n# Frog native compiler launcher\n'
               f'exec {shlex.quote(str(interpreter))} '
               f'{shlex.quote(str(library / "frogcompile.py"))} "$@"\n')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', prefix='.frogc-install-',
                                         dir=launcher.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        temporary.chmod(0o755)
        temporary.replace(launcher)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    print(f'已安装：{launcher}')
    print('编译：frogc 文件.frog')
    print('运行：./文件.frogout（macOS/Linux）或 .\\文件.frogout（Windows）')


if __name__ == '__main__':
    main()
