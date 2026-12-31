"""Write SHA-256 checksums for the current version's public download files."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = next(line.split('=', 1)[1].strip().strip("'\"") for line in
               (ROOT / 'frog_help.py').read_text().splitlines() if line.startswith('VERSION ='))


def main():
    releases = ROOT / 'releases'
    files = sorted(path for path in releases.iterdir()
                   if path.is_file() and VERSION in path.name
                   and path.suffix in {'.zip', '.vsix', '.frogout'})
    if not files:
        raise RuntimeError('Build the versioned release files first')
    lines = []
    for path in files:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        lines.append(f'{digest.hexdigest()}  {path.name}')
    destination = releases / 'SHA256SUMS.txt'
    destination.write_text('\n'.join(lines) + '\n')
    print(destination)


if __name__ == '__main__':
    main()
