"""Build a clean, rebuildable compiler source ZIP; no local caches or archives."""
from pathlib import Path
import subprocess
import sys
import zipfile

from frog_help import VERSION
from compiler import Compiler

ROOT = Path(__file__).resolve().parent
FILES = ('frogcompile.py', 'compiler.py', 'frog.py', 'frog_frontend.py',
         'frog_runtime.py', 'frog_stdlib.py', 'frog_help.py', 'install_local.py',
         'build_release.py', 'README.md', 'README.zh-CN.md', 'CHANGELOG.md',
         'CHANGELOG.zh-CN.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md', 'requirements-build.txt')


def source_files():
    for name in FILES:
        yield ROOT / name
    for folder, suffixes in [('tests', {'.py', '.md'}), ('examples', {'.frog', '.md'}),
                             ('assets', {'.png', '.ico', '.icns'}), ('third_party', {'.txt'})]:
        for path in sorted((ROOT / folder).rglob('*')):
            relative = path.relative_to(ROOT)
            if (path.is_file() and not path.is_symlink() and path.suffix in suffixes
                    and not any(part.startswith('.') or part in {'__pycache__', 'secrets', 'credentials'}
                                for part in relative.parts)
                    and path.name != 'new.frog'):
                yield path


def main():
    subprocess.run([sys.executable, '-m', 'unittest', '-q'], cwd=ROOT, check=True)
    paths = list(source_files())
    for path in paths:
        if path.suffix == '.frog':
            Compiler().compile(path.read_text(encoding='utf-8-sig'), path)
    destination = ROOT / 'releases' / f'frog-compile-v{VERSION}-source.zip'
    destination.parent.mkdir(exist_ok=True)
    pending = destination.with_suffix('.zip.pending')
    with zipfile.ZipFile(pending, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr('START_HERE.txt', '''Frog Compile 2 — source distribution

Build requirements: Python with Tk support, Nuitka, and system C build tools.

  python3 -m pip install -r requirements-build.txt
  python3 install_local.py
  frogc --version
  frogc examples/v2_smoke.frog
  ./examples/v2_smoke.frogout

Windows: use python frogcompile.py in place of frogc; run .\\examples\\v2_smoke.frogout.
Install the compiler on the target OS. Only generated executables bundle Python.
See README.md and CHANGELOG.md; Chinese versions are also included.
''')
    with zipfile.ZipFile(pending) as archive:
        if archive.testzip():
            raise RuntimeError('ZIP integrity check failed')
    pending.replace(destination)
    print(destination)


if __name__ == '__main__':
    main()
