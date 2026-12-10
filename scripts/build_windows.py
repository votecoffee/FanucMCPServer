"""Build a self-contained Windows x64 desktop executable and portable ZIP."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def third_party_notices():
    parts = ["FanucMCPServer Windows desktop: third-party notices\n",
             "Application source: https://github.com/votecoffee/FanucMCPServer\n",
             "Qt/PySide: https://www.qt.io/licensing/ and https://code.qt.io/\n",
             "The application is MIT licensed. Dependencies retain their own licenses.\n",
             "The build environment inventory follows, including build-time tools.\n"]
    inventory = {}
    python_license = Path(sys.base_prefix) / 'LICENSE.txt'
    if python_license.is_file():
        parts.extend(['\nPython ' + sys.version + '\n', python_license.read_text(encoding='utf-8'), '\n'])
    for dist in sorted(importlib.metadata.distributions(), key=lambda d: d.metadata['Name'].lower()):
        name = dist.metadata['Name']
        if name.lower().replace('_', '-') == 'fanuc-mcp-server':
            continue  # Application license/version are carried separately.
        inventory[name] = dist.version
        parts.append(f"\n{'=' * 72}\n{name} {dist.version}\n")
        parts.append(f"License metadata: {dist.metadata.get('License-Expression') or dist.metadata.get('License') or 'See bundled license texts'}\n")
        for url in dist.metadata.get_all('Project-URL', []):
            parts.append(url + '\n')
        for relative in dist.files or []:
            if any(token in relative.name.upper() for token in ('LICENSE', 'COPYING', 'NOTICE')):
                path = Path(dist.locate_file(relative))
                if path.is_file() and path.suffix.lower() not in ('.py', '.pyc', '.dll', '.pyd'):
                    try:
                        text = path.read_text(encoding='utf-8')
                    except (UnicodeError, OSError):
                        continue
                    parts.extend([f"\n--- {relative} ---\n", text, '\n'])
    return '\n'.join(parts), inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New retained release directory')
    parser.add_argument('--work', required=True, type=Path, help='New disposable build directory')
    args = parser.parse_args()
    if sys.platform != 'win32' or sys.maxsize <= 2**32 or platform.machine().lower() not in ('amd64', 'x86_64'):
        parser.error('Build on 64-bit Windows with 64-bit Python')
    output, work = args.output.resolve(), args.work.resolve()
    if output.exists() or work.exists() or output == work or output.is_relative_to(work) or work.is_relative_to(output):
        parser.error('Use two new, separate output and work directories')
    release = runpy.run_path(str(ROOT / 'fanuc_workbench/version.py'))['release_metadata']()
    version = release['display_version']
    output.mkdir(parents=True)
    work.mkdir(parents=True)
    notices, inventory = third_party_notices()
    (output / 'THIRD_PARTY_NOTICES.txt').write_text(notices, encoding='utf-8')
    shutil.copy2(ROOT / 'LICENSE', output / 'LICENSE.txt')
    exe_name = f'FanucMCPServer-{version}-windows-x64'
    fields = tuple(map(int, release['windows_file_version'].split('.')))
    version_file = work / 'version.txt'
    version_file.write_text(
        "VSVersionInfo(ffi=FixedFileInfo(filevers=" + repr(fields) + ", prodvers=" + repr(fields) +
        ", mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)), "
        "kids=[StringFileInfo([StringTable('040904B0', ["
        "StringStruct('CompanyName', 'votecoffee'), StringStruct('FileDescription', 'FanucMCPServer desktop'), "
        f"StringStruct('ProductName', 'FanucMCPServer'), StringStruct('ProductVersion', '{version}'), "
        f"StringStruct('FileVersion', '{release['windows_file_version']}'), "
        "StringStruct('LegalCopyright', 'Copyright (c) 2026 votecoffee; MIT license')])]), "
        "VarFileInfo([VarStruct('Translation', [1033, 1200])])])", encoding='utf-8')
    demo_stage = work / 'demo'
    for path in (ROOT / 'examples/demo').rglob('*'):
        if path.is_file() and path.suffix.lower() in ('.ls', '.md'):
            target = demo_stage / path.relative_to(ROOT / 'examples/demo')
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    command = [sys.executable, '-B', '-m', 'PyInstaller', '--noconfirm', '--clean', '--onefile',
               '--windowed', '--name', exe_name, '--distpath', str(output),
               '--workpath', str(work / 'build'), '--specpath', str(work),
               '--paths', str(ROOT), '--paths', str(ROOT / 'scripts'),
               '--icon', str(ROOT / 'fanuc_workbench/resources/fanuc_mcp_server.ico'),
               '--version-file', str(version_file), '--collect-data', 'fanuc_workbench',
               '--add-data', f'{demo_stage};examples/demo',
               '--add-data', f'{ROOT / "LICENSE"};.',
               '--add-data', f'{output / "THIRD_PARTY_NOTICES.txt"};.',
               '--exclude-module', 'tkinter', '--exclude-module', 'pytest',
               str(ROOT / 'packaging/windows/desktop_entry.py')]
    with (output / 'build.log').open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    executable = output / (exe_name + '.exe')
    instructions = (
        f'FanucMCPServer {version} - Windows x64 desktop\n\n'
        f'Extract this ZIP and double-click {executable.name}. Python is bundled.\n'
        'Open examples/demo/current through Workspace > Open backup/workspace.\n'
        'See examples/demo/README.md for the saved-file analysis walkthrough.\n'
        'Source, MCP/plugin setup, native prerequisites and limitations:\n'
        'https://github.com/votecoffee/FanucMCPServer\n\n'
        'This build is unsigned. Native FANUC software is licensed separately.\n'
        'The desktop does not install or activate an MCP plugin.\n'
        'See LICENSE.txt and THIRD_PARTY_NOTICES.txt for license terms.\n')
    (output / 'README.txt').write_text(instructions, encoding='utf-8')
    zip_path = output / (exe_name + '-portable.zip')
    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in (executable, output / 'LICENSE.txt', output / 'THIRD_PARTY_NOTICES.txt', output / 'README.txt'):
            archive.write(path, path.name)
        for path in sorted((ROOT / 'examples/demo').rglob('*')):
            if path.is_file() and path.suffix.lower() in ('.ls', '.md'):
                archive.write(path, path.relative_to(ROOT).as_posix())
    artifacts = [executable, zip_path, output / 'LICENSE.txt', output / 'THIRD_PARTY_NOTICES.txt']
    checksums = {p.name: hashlib.file_digest(p.open('rb'), 'sha256').hexdigest() for p in artifacts}
    (output / 'SHA256SUMS.txt').write_text(''.join(f'{value}  {name}\n' for name, value in checksums.items()), encoding='utf-8')
    report = {'release': release, 'artifacts': checksums, 'build_environment': inventory,
              'scope': 'Desktop GUI; bundled Python; no MCP installation or vendor libraries',
              'signed': False}
    (output / 'build-receipt.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'version': version, 'executable': str(executable), 'portable_zip': str(zip_path)}))


if __name__ == '__main__':
    main()
