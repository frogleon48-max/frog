"""Build a Finder application that runs Frog files in Terminal."""

from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = next(line.split('=', 1)[1].strip().strip("'\"") for line in
               (ROOT / 'frog_help.py').read_text().splitlines() if line.startswith('VERSION ='))

SOURCE = '''on run
    try
        set frogFile to choose file with prompt "选择要运行的 .frog 文件"
        my runFiles({frogFile})
    on error number -128
        return
    end try
end run

on open frogFiles
    my runFiles(frogFiles)
end open

on runFiles(frogFiles)
    set executablePath to (POSIX path of (path to me)) & "Contents/MacOS/frog"
    repeat with frogFile in frogFiles
        set filePath to POSIX path of frogFile
        set folderPath to do shell script ("/usr/bin/dirname " & quoted form of filePath)
        set shellCommand to "cd " & quoted form of folderPath & " && " & quoted form of executablePath & " " & quoted form of filePath
        tell application "Terminal"
            activate
            do script shellCommand
        end tell
    end repeat
end runFiles
'''


def main():
    destination = ROOT / 'dist/frog.app'
    # Compile into a temporary directory so unrelated bundles are never removed.
    with tempfile.TemporaryDirectory(prefix='frog-app-') as directory:
        source = Path(directory) / 'launcher.applescript'
        source.write_text(SOURCE)
        app = Path(directory) / 'frog.app'
        subprocess.run(['osacompile', '-o', str(app), str(source)], check=True)
        contents = app / 'Contents'
        shutil.copy2(ROOT / 'dist/frog', contents / 'MacOS/frog')
        shutil.copy2(ROOT / 'assets/frog.icns', contents / 'Resources/frog.icns')
        info_path = contents / 'Info.plist'
        info = plistlib.loads(info_path.read_bytes())
        info.update(CFBundleIdentifier='org.frog-lang.Frog', CFBundleName='frog',
                    CFBundleDisplayName='frog', CFBundleIconFile='frog.icns',
                    CFBundleShortVersionString=VERSION, CFBundleVersion=VERSION,
                    NSAppleEventsUsageDescription='在终端中运行所选的 Frog 程序。')
        info['CFBundleDocumentTypes'] = [{
            'CFBundleTypeName': 'Frog source', 'CFBundleTypeRole': 'Viewer',
            'LSHandlerRank': 'Owner', 'LSItemContentTypes': ['org.frog-lang.source'],
            'CFBundleTypeIconFile': 'frog.icns', 'CFBundleTypeExtensions': ['frog'],
        }]
        info['UTExportedTypeDeclarations'] = [{
            'UTTypeIdentifier': 'org.frog-lang.source',
            'UTTypeDescription': 'Frog source code',
            'UTTypeConformsTo': ['public.plain-text'], 'UTTypeIconFile': 'frog.icns',
            'UTTypeTagSpecification': {'public.filename-extension': ['frog']},
        }]
        info_path.write_bytes(plistlib.dumps(info))
        subprocess.run(['codesign', '--force', '--deep', '--sign', '-', str(app)], check=True)
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(app, destination)
    print(f'macOS 应用：{destination}')


if __name__ == '__main__':
    main()
