"""The start of the installed app, see build.py"""
import os
import sys

os.environ['MOVENT_APP'] = '1'
os.environ.setdefault('KIVY_NO_ARGS', '1')

import places  # noqa: E402

places.prepare()

from editor import EditorApp  # noqa: E402

if 'MOVENT_TRY' in os.environ:
    import attempt
    attempt.start(EditorApp)
else:
    EditorApp(*sys.argv[1:3]).run()
