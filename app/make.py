"""
Makes Movent.app, which you can double-click. It needs a Mac with Xcode.

    .venv/bin/python app/make.py

The app is small, because it starts the editor of this folder with the Python of
this folder. So a change in the code is there at once. Make it again only if you
move this folder, or change the icon or Python. It works only on this Mac.
"""
import json
import pathlib
import plistlib
import shutil
import subprocess
import sys
import sysconfig
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
APP = ROOT / 'Movent.app'
OLDEST = '11.0'


def run(*command):
    done = subprocess.run([str(one) for one in command], capture_output=True,
                          text=True)
    if done.returncode:
        sys.exit(f'{command[0]} says: {done.stdout}{done.stderr}')
    return done.stdout


def make(app):
    contents = app / 'Contents'
    for folder in 'MacOS', 'Resources':
        (contents / folder).mkdir(parents=True)
    # The icon: Assets.car has the layers, and Movent.icns is for older Macs
    with tempfile.TemporaryDirectory() as extra:
        extra = pathlib.Path(extra) / 'icon.plist'
        run('xcrun', 'actool', ROOT / 'icon/Movent.icon', '--compile',
            contents / 'Resources', '--app-icon', 'Movent',
            '--output-partial-info-plist', extra, '--platform', 'macosx',
            '--minimum-deployment-target', OLDEST, '--target-device', 'mac')
        info = plistlib.loads(extra.read_bytes())
    info |= {
        'CFBundleName': 'Movent', 'CFBundleDisplayName': 'Movent',
        'CFBundleExecutable': 'Movent', 'CFBundleIdentifier': 'local.movent',
        'CFBundlePackageType': 'APPL', 'CFBundleVersion': '1',
        'CFBundleShortVersionString': '1.0',
        'LSMinimumSystemVersion': OLDEST, 'NSHighResolutionCapable': True,
        'LSApplicationCategoryType': 'public.app-category.developer-tools',
        'NSHumanReadableCopyright': 'The pose editor for KivEnt'}
    (contents / 'Info.plist').write_bytes(plistlib.dumps(info))
    library = pathlib.Path(sys.base_prefix) / 'lib' / (
        f'libpython{sysconfig.get_python_version()}.dylib')
    if not library.exists():
        sys.exit(f'This Python has no {library}')
    values = {'PYTHON_LIBRARY': library, 'PYTHON': ROOT / '.venv/bin/python',
              'EDITOR': ROOT / 'editor.py'}
    run('xcrun', 'clang', '-O2', '-Wall', f'-mmacosx-version-min={OLDEST}',
        *(f'-D{name}={json.dumps(str(path), ensure_ascii=False)}'
          for name, path in values.items()),
        HERE / 'start.c', '-framework', 'CoreFoundation',
        '-o', contents / 'MacOS/Movent')
    run('codesign', '--force', '--sign', '-', app)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        new = pathlib.Path(folder) / 'Movent.app'
        make(new)
        if APP.exists():
            shutil.rmtree(APP)
        new.rename(APP)
    print(f'{APP} is ready')
