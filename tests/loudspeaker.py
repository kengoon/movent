"""A loudspeaker for a Linux computer that has none, like those of GitHub. It is
a real PulseAudio, but nobody hears it. Without it, the tests would never see a
problem with the sound."""
import contextlib
import os
import pathlib
import shutil
import subprocess
import tempfile
import time

here = bool(shutil.which('pulseaudio'))


@contextlib.contextmanager
def loudspeaker():
    """Gives back what a program needs in its environment to find it"""
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder, 'loudspeaker')
        server = subprocess.Popen(
            ['pulseaudio', '-n', '--daemonize=no', '--use-pid-file=no',
             '--exit-idle-time=-1', '--load=module-null-sink',
             f'--load=module-native-protocol-unix auth-anonymous=1 '
             f'socket={path}'],
            env={**os.environ, 'HOME': folder, 'XDG_RUNTIME_DIR': folder},
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            end = time.monotonic() + 20
            while not path.exists():
                assert server.poll() is None, 'PulseAudio has stopped'
                assert time.monotonic() < end, 'PulseAudio did not start'
                time.sleep(.05)
            yield {'PULSE_SERVER': f'unix:{path}',
                   'SDL_AUDIODRIVER': 'pulseaudio'}
        finally:
            server.kill()
            server.wait()
