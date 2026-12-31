"""Installs the app from app/ready/ like a person does, starts it, and looks if
it works. It is for GitHub: don't run it on your own computer, because it
replaces your Movent. See attempt.py for what happens in the app.

    python app/check.py FOLDER_FOR_PICTURES
"""
import json
import os
import pathlib
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time

READY = pathlib.Path(__file__).resolve().parent / 'ready'


def install():
    """Returns the command that starts it"""
    if sys.platform == 'darwin':
        place = pathlib.Path('/Volumes/Movent')
        subprocess.run(['hdiutil', 'attach', '-nobrowse', '-mountpoint', place,
                        READY / 'Movent-Mac.dmg'], check=True)
        app = pathlib.Path('/Applications/Movent.app')
        shutil.rmtree(app, ignore_errors=True)
        subprocess.run(['ditto', place / 'Movent.app', app], check=True)
        subprocess.run(['hdiutil', 'detach', place], check=True)
        subprocess.run(['codesign', '--verify', '--deep', '--strict', app],
                       check=True)
        return [app / 'Contents/MacOS/movent']
    if sys.platform == 'win32':
        subprocess.run([READY / 'Movent-Windows.exe', '/VERYSILENT',
                        '/SUPPRESSMSGBOXES', '/NORESTART'], check=True,
                       timeout=300)
        return [pathlib.Path(os.environ['LOCALAPPDATA'])
                / 'Programs/Movent/Movent.exe']
    arm = platform.machine() == 'aarch64'
    file = READY / ('Movent-Linux-ARM.AppImage' if arm else
                    'Movent-Linux.AppImage')
    file.chmod(0o755)       # GitHub forgets that it is a program
    return [file]


def attempt(command, place, **more):
    done = subprocess.run(command, timeout=180, env={
        **os.environ, **more, 'MOVENT_TRY': str(place),
        'MOVENT_BEGAN': str(time.time())})
    file = place / 'result.json'
    if not file.exists():
        sys.exit(f'The app did not start. It ended with {done.returncode}.')
    result = json.loads(file.read_text('utf-8'))
    if not result['ok']:
        sys.exit(f'The app does not work:\n{result["error"]}')
    print('The app works.')


def main(place):
    place = pathlib.Path(place).resolve()
    shutil.rmtree(place, ignore_errors=True)
    command = install()
    attempt(command, place)
    if sys.platform.startswith('linux'):
        # Again, with a sound server that takes the call and never says a word
        with tempfile.TemporaryDirectory() as folder, socket.socket(
                socket.AF_UNIX) as server:
            server.bind(f'{folder}/pulse')
            server.listen()
            attempt(command, place / 'without_sound',
                    PULSE_SERVER=f'unix:{folder}/pulse')


if __name__ == '__main__':
    main(sys.argv[1])
