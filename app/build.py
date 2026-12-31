"""Builds the installed app of Movent for the computer it runs on: a .dmg on a
Mac, a setup file on Windows, and on Linux an AppImage for each processor in
app/pyproject.toml. You find it in app/ready/.

    python -m pip install --extra-index-url \\
        https://kengoon.github.io/kivent/simple/ ".[app]"
    python app/build.py --version 1.0

Python and all packages are in the app, so nothing else has to be installed.
GitHub does this for every release, see .github/workflows/app.yml.
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
READY = HERE / 'ready'
SYSTEM = {'darwin': 'macos', 'win32': 'windows'}.get(sys.platform, 'linux')
KIVENT = 'https://kengoon.github.io/kivent/simple/'
# The processors for Linux, and how their files are called
LINUX = {'x86_64': 'Movent-Linux.AppImage',
         'aarch64': 'Movent-Linux-ARM.AppImage'}


def run(*command, **more):
    print('>', *command, flush=True)
    return subprocess.run([str(one) for one in command], check=True, **more)


def fresh(folder):
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def processors():
    """What app/pyproject.toml wants for Linux"""
    settings = tomllib.loads((HERE / 'pyproject.toml').read_text('utf-8'))
    return settings['tool']['kivy']['linux']['archs']


def collect():
    """What KivyForge starts, and the icon"""
    source = fresh(HERE / 'src')
    for name in 'main.py', 'attempt.py':
        shutil.copy(HERE / name, source)
    shutil.copy(ROOT / 'icon/movent.png', HERE)


def build_movent():
    """Movent as a wheel, the same that pip installs"""
    wheels = fresh(HERE / 'wheels')
    # Files of an older build would stay in the wheel
    shutil.rmtree(ROOT / 'build', ignore_errors=True)
    if SYSTEM == 'linux':
        # In a container with an old Linux, so it runs on many others
        run(sys.executable, '-m', 'cibuildwheel', '--platform', 'linux',
            '--archs', ','.join(processors()), '--output-dir', wheels, ROOT, env={
                **os.environ, 'CIBW_BUILD': 'cp314-manylinux_*',
                'CIBW_MANYLINUX_X86_64_IMAGE': 'manylinux_2_28',
                'CIBW_MANYLINUX_AARCH64_IMAGE': 'manylinux_2_28',
                'CIBW_BEFORE_ALL': 'dnf install -y mesa-libGL-devel',
                'CIBW_BUILD_FRONTEND': 'pip',
                'CIBW_ENVIRONMENT': f'KIVY_NO_ARGS=1 '
                                    f'PIP_EXTRA_INDEX_URL={KIVENT}'})
    else:
        run(sys.executable, '-m', 'pip', 'wheel', '--no-deps',
            '--extra-index-url', KIVENT, '--wheel-dir', wheels, ROOT,
            env={'MACOSX_DEPLOYMENT_TARGET': '11.0', **os.environ})


def forge(verb, *more):
    """Runs KivyForge, and gives back the files that it has made"""
    done = run('kivyforge', verb, '-p', SYSTEM, '--json', *more, cwd=HERE,
               stdout=subprocess.PIPE, text=True)
    answer = json.loads(done.stdout)
    for note in answer['diagnostics']:
        print(note['severity'], note['code'], note['message'], flush=True)
    return [HERE / one['path'] for one in answer['data'].get('artifacts', [])]


def wrap(app, version, processor):
    """One file that everybody knows how to open"""
    if SYSTEM == 'macos':
        folder = fresh(HERE / 'build/dmg')
        run('ditto', app, folder / app.name)
        (folder / 'Applications').symlink_to('/Applications')
        file = READY / 'Movent-Mac.dmg'
        run('hdiutil', 'create', '-volname', 'Movent', '-srcfolder', folder,
            '-ov', '-format', 'UDZO', file)
    elif SYSTEM == 'windows':
        from PIL import Image
        Image.open(HERE / 'movent.png').save(HERE / 'movent.ico', sizes=[
            (size, size) for size in (16, 24, 32, 48, 64, 128, 256)])
        program = shutil.which('iscc') or (
            r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe')
        run(program, f'/DVersion={version}', f'/DFolder={app}',
            f'/O{READY}', HERE / 'setup.iss')
        file = READY / 'Movent-Windows.exe'
    else:
        file = READY / LINUX[processor]
        shutil.copy(app, file)
        file.chmod(0o755)
    return file


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--version', default='0.0.0')
    version = parser.parse_args().version.removeprefix('v')
    collect()
    build_movent()
    forge('lock')
    fresh(READY)
    for processor in processors() if SYSTEM == 'linux' else [None]:
        more = ['--arch', processor] if processor else []
        [app] = forge('package', '--app-version', version, *more)
        file = wrap(app, version, processor)
        print(f'{file} is ready: {file.stat().st_size / 1e6:.0f} MB')


if __name__ == '__main__':
    main()
