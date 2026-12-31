"""Gate interpreter releases on tests, metadata, and all public Frog examples."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from frog import link_source
from frog_help import VERSION
from scripts.build_release import public_file


def main():
    extension = json.loads((ROOT / 'editor/vscode/package.json').read_text())
    if extension['version'] != VERSION:
        raise RuntimeError('Language and VS Code versions differ')
    subprocess.run([sys.executable, '-m', 'unittest', '-q'], cwd=ROOT, check=True)
    checked = 0
    for path in sorted((ROOT / 'examples').rglob('*.frog')):
        if not public_file(path):
            continue
        program = link_source(path.read_text(encoding='utf-8-sig'), path)
        if any('main' in program[name] for name in program.root_files):
            if program.entry_file not in program.root_files or 'main' not in program[program.entry_file]:
                raise RuntimeError(f'{path.name}: entry File does not match source filename')
        checked += 1
    print(f'Frog {VERSION}: tests and {checked} public examples passed')


if __name__ == '__main__':
    main()
