"""The website finds out which computer you have, and shows the right download"""
import json
import os
import pathlib
import shutil
import subprocess

import pytest

FILE = pathlib.Path(__file__).parents[1] / 'website/static/download.js'
RUN = '''
const fs = require('fs'), vm = require('vm');
const {code, browsers} = JSON.parse(fs.readFileSync(0, 'utf8'));
const page = {navigator: {userAgent: ''},
  document: {querySelector: () => null, querySelectorAll: () => []}};
vm.createContext(page);
vm.runInContext(code + ';this.found = whichComputer; this.arm = hasArm;', page);
console.log(JSON.stringify(browsers.map(
  one => [page.found(one), page.arm(one)])));
'''
SAFARI = 'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Safari/605.1.15'
CHROME = 'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36'
MAC = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
BROWSERS = [
    ('mac', f'{MAC} {SAFARI}', {}),
    ('mac', f'{MAC} {CHROME}', {'userAgentData': {'platform': 'macOS'}}),
    ('mac', 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:145.0) '
            'Gecko/20100101 Firefox/145.0', {}),
    ('windows', f'Mozilla/5.0 (Windows NT 10.0; Win64; x64) {CHROME}',
     {'userAgentData': {'platform': 'Windows'}}),
    ('windows', f'Mozilla/5.0 (Windows NT 10.0; Win64; x64) {CHROME}',
     {'maxTouchPoints': 10}),
    ('linux', f'Mozilla/5.0 (X11; Linux x86_64) {CHROME}',
     {'userAgentData': {'platform': 'Linux'}}),
    ('linux', 'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:145.0) '
              'Gecko/20100101 Firefox/145.0', {}),
    ('linux', 'Mozilla/5.0 (X11; Linux aarch64; rv:145.0) '
              'Gecko/20100101 Firefox/145.0', {}),
    ('phone', f'Mozilla/5.0 (Linux; Android 10; K) {CHROME}', {}),
    ('phone', 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) '
              f'{SAFARI}', {'maxTouchPoints': 5}),
    # An iPad says that it is a Mac
    ('phone', f'{MAC} {SAFARI}', {'maxTouchPoints': 5}),
    ('', f'Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) {CHROME}', {}),
    ('', 'Something else', {})]


def test_the_website_knows_the_computer():
    node = shutil.which('node')
    if not node:
        assert not os.environ.get('CI'), 'Node is missing'
        pytest.skip('This test needs Node, see nodejs.org')
    done = subprocess.run(
        [node, '-e', RUN], capture_output=True, encoding='utf-8', timeout=60,
        input=json.dumps({
            'code': FILE.read_text('utf-8'),
            'browsers': [{'userAgent': name, 'maxTouchPoints': 0, **more}
                         for _, name, more in BROWSERS]}))
    assert not done.returncode, done.stderr
    assert json.loads(done.stdout) == [
        [right, 'aarch64' in name] for right, name, _ in BROWSERS]
