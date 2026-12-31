"""The start of the installed app, see build.py"""
import os

from movent import start

if 'MOVENT_TRY' in os.environ:
    app = start.app()
    import attempt
    attempt.start(app)
else:
    start.main()
