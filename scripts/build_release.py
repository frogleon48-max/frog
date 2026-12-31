"""Build the interpreter, VS Code extension, and user download ZIP."""

import json
import platform
import shutil
from pathlib import Path
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
LOCAL_DRAFTS = {'examples/new.frog'}
VERSION = next(line.split('=', 1)[1].strip().strip("'\"") for line in
               (ROOT / 'frog_help.py').read_text().splitlines() if line.startswith('VERSION ='))


def public_file(path):
    relative = path.relative_to(ROOT)
    return (path.is_file() and not path.is_symlink()
            and relative.as_posix() not in LOCAL_DRAFTS
            and not any(part.startswith('.') or part in ('__pycache__', 'secrets', 'credentials', 'venv', 'env')
                        for part in relative.parts if part != '.vscode')
            and path.stem.lower() not in ('secrets', 'credentials')
            and (path.name == 'LICENSE'
                 or path.suffix in ('.py', '.frog', '.json', '.md', '.txt', '.png', '.ico', '.icns')))


def main():
    subprocess.run([sys.executable, str(ROOT / 'scripts/validate_release.py')], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(ROOT / 'scripts/build_icons.py')], check=True)
    subprocess.run([
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile',
        '--name', 'frog', '--distpath', str(ROOT / 'dist'),
        '--icon', str(ROOT / 'assets/frog.ico' if sys.platform == 'win32' else ROOT / 'assets/frog.icns'),
        '--add-data', str(ROOT / 'assets/frog.png') + ':assets',
        '--workpath', str(ROOT / 'build/pyinstaller'),
        '--specpath', str(ROOT / 'build'), str(ROOT / 'frog.py'),
    ], cwd=ROOT, check=True)
    if sys.platform == 'darwin':
        subprocess.run([sys.executable, str(ROOT / 'scripts/build_macos_app.py')], check=True)
    subprocess.run([sys.executable, str(ROOT / 'editor/package_vscode.py')], cwd=ROOT, check=True)
    metadata = json.loads((ROOT / 'editor/vscode/package.json').read_text())
    extension = ROOT / 'releases' / f"{metadata['name']}-{metadata['version']}.vsix"
    binary = ROOT / 'dist' / ('frog.exe' if sys.platform == 'win32' else 'frog')
    output = ROOT / 'releases/frog.zip'
    pending = output.with_suffix('.zip.pending')
    # A fresh ZIP prevents previous extension versions from accumulating.
    with zipfile.ZipFile(pending, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.write(binary, binary.name)
        archive.write(ROOT / 'frog.png', 'frog.png')
        for path in sorted((ROOT / 'assets').glob('frog.*')):
            archive.write(path, path.relative_to(ROOT).as_posix())
        if sys.platform == 'darwin':
            for path in sorted((ROOT / 'dist/frog.app').rglob('*')):
                if path.is_file():
                    archive.write(path, path.relative_to(ROOT / 'dist').as_posix())
        archive.write(extension, extension.name)
        archive.write(ROOT / 'README.md', 'README.md')
        archive.write(ROOT / 'README.zh-CN.md', 'README.zh-CN.md')
        for name in ('CHANGELOG.md', 'CHANGELOG.zh-CN.md'):
            archive.write(ROOT / name, name)
        archive.write(ROOT / 'LICENSE', 'LICENSE')
        archive.write(ROOT / 'THIRD_PARTY_NOTICES.md', 'THIRD_PARTY_NOTICES.md')
        for path in sorted((ROOT / 'third_party').glob('*.txt')):
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.write(ROOT / '.vscode/settings.json', '.vscode/settings.json')
        archive.write(ROOT / 'examples/shili.frog', 'shili.frog')
        for path in sorted((ROOT / 'examples').rglob('*')):
            if public_file(path) and path.suffix in ('.frog', '.md'):
                archive.write(path, path.relative_to(ROOT).as_posix())
        # Keep a complete, rebuildable source tree alongside the ready-to-run files.
        sources = [ROOT / name for name in
                   ('frog.py', 'frog_stdlib.py', 'frog_help.py', 'frog.png', 'README.md', 'README.zh-CN.md', 'CHANGELOG.md', 'CHANGELOG.zh-CN.md',
                    '.gitignore', 'requirements-build.txt', 'LICENSE', 'THIRD_PARTY_NOTICES.md')]
        for name in ('scripts', 'tests', 'editor', 'assets', 'examples', '.vscode', 'third_party'):
            sources.extend(path for path in (ROOT / name).rglob('*')
                           if public_file(path))
        for path in sorted(sources):
            archive.write(path, 'source/' + path.relative_to(ROOT).as_posix())
        archive.writestr('START_HERE.txt', '''Frog Version 2 — Quick start / 使用方法

macOS / Linux:
  ./frog --version
  ./frog examples/v2_smoke.frog

The entry File must match the source filename: hello.frog uses File hello.
See CHANGELOG.md for migration notes and the supported platform.

Frog 使用方法

先解压整个 ZIP，在解压后的目录中打开终端。

macOS / Linux:
  ./frog shili.frog
  ./frog examples/gui.frog

Windows PowerShell:
  .\\frog.exe shili.frog
  .\\frog.exe examples\\gui.frog

无需安装 Python。可执行程序只适用于打包时的操作系统和处理器架构。
macOS：也可以将 frog.app 拖到“应用程序”，双击选择 .frog 文件运行，
或将 .frog 文件拖到 frog.app 上。首次运行时允许它控制终端。
Finder 图标：选中 .frog 文件 → 显示简介 → 打开方式选择 Frog → 全部更改。
VS Code 语法高亮：在扩展面板的 … 菜单中选择“从 VSIX 安装”，
选择同目录的 frog-language 安装包。

source/ 包含解释器、内置库、示例、测试、图标和构建脚本的完整源码。
仅使用二进制程序时无需安装 Python 或任何库。
从源码重新打包（需要 Python 和对应平台的构建环境）：
  cd source
  python3 -m pip install -r requirements-build.txt
  python3 scripts/build_release.py
''')
    with zipfile.ZipFile(pending) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f'ZIP integrity check failed: {bad}')
    pending.replace(output)
    system = 'macos' if sys.platform == 'darwin' else platform.system().lower()
    versioned = output.with_name(f'frog-v{VERSION}-{system}-{platform.machine().lower()}.zip')
    shutil.copy2(output, versioned)
    print(f'Versioned download: {versioned}')
    print(f'独立二进制：{binary}')
    print(f'发布包：{output}')


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
