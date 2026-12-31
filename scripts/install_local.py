"""Install a fast global Frog command using this machine's Python."""

from pathlib import Path
import os
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
VERSION = next(line.split('=', 1)[1].strip().strip("'\"") for line in
               (ROOT / 'frog_help.py').read_text().splitlines() if line.startswith('VERSION ='))


def build_macos_runtime(interpreter, library):
    """Use a real bundle so Dock sees frog instead of Python.app."""
    contents = library / 'runtime/frog.app/Contents'
    (contents / 'MacOS').mkdir(parents=True, exist_ok=True)
    (contents / 'Resources').mkdir(exist_ok=True)
    # The framework's bin/python3 is a launcher that reexecutes Python.app.
    # Copy its actual interpreter, never a symlink back into Python.app.
    source = Path(sys.base_prefix) / 'Resources/Python.app/Contents/MacOS/Python'
    if not source.exists():
        source = interpreter.resolve()
    destination = contents / 'MacOS/frog'
    shutil.copy2(source, destination)
    shutil.copy2(ROOT / 'assets/frog.icns', contents / 'Resources/frog.icns')
    info = {
        'CFBundleIdentifier': 'org.frog-lang.runtime',
        'CFBundleName': 'frog', 'CFBundleDisplayName': 'frog',
        'CFBundleExecutable': 'frog', 'CFBundlePackageType': 'APPL',
        'CFBundleVersion': VERSION, 'CFBundleShortVersionString': VERSION,
        'CFBundleIconFile': 'frog.icns',
        'NSHighResolutionCapable': True,
    }
    (contents / 'Info.plist').write_bytes(plistlib.dumps(info))
    subprocess.run(['codesign', '--force', '--sign', '-', str(contents.parent)], check=True)
    return destination


def main():
    if os.name == 'nt':
        raise SystemExit('此安装脚本适用于 macOS/Linux；Windows 请使用发布包中的 frog.exe。')
    interpreter = Path(sys.executable).absolute()
    destination = interpreter.parent / 'frog'
    library = Path(sys.prefix) / 'lib' / 'frog-language'
    library.mkdir(parents=True, exist_ok=True)
    for name in ('frog.py', 'frog_stdlib.py', 'frog_help.py'):
        shutil.copy2(ROOT / name, library / name)
    (library / 'assets').mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'assets/frog.png', library / 'assets/frog.png')
    runtime = build_macos_runtime(interpreter, library) if sys.platform == 'darwin' else interpreter
    launcher = ('#!/bin/sh\n# Frog local launcher: installed source snapshot\n'
                f'exec {shlex.quote(str(runtime))} '
                f'{shlex.quote(str(library / "frog.py"))} "$@"\n')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                                         dir=destination.parent, prefix='.frog-install-',
                                         delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(launcher)
        temporary.chmod(0o755)
        temporary.replace(destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    print(f'命令：{destination}')
    print(f'源码副本：{library}')
    print('已安装。可以在任意目录执行 frog 文件.frog。')


if __name__ == '__main__':
    main()
