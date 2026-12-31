"""Light or dark: the answers of macOS, Windows and Linux are played here"""
import sys
import time
import types

import pytest

from widgets import system


@pytest.fixture
def answers(monkeypatch):
    """The last word of a command -> what it answers"""
    found = {}
    monkeypatch.setattr(system, 'ask', lambda *command: found.get(command[-1]))
    return found


@pytest.mark.parametrize('answer, mode', [
    ({'AppleInterfaceStyle': 'Dark'}, 'dark'),
    ({'AppleInterfaceStyle': ''}, 'light'),
    ({}, None)])
def test_mac(monkeypatch, answers, answer, mode):
    monkeypatch.setattr(sys, 'platform', 'darwin')
    answers.update(answer)
    assert system.wanted() == mode


@pytest.mark.parametrize('light, mode', [
    (0, 'dark'), (1, 'light'), (None, None)])
def test_windows(monkeypatch, light, mode):
    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    def query(key, name):
        assert name == 'AppsUseLightTheme'
        if light is None:
            raise FileNotFoundError(name)
        return light, 4
    monkeypatch.setitem(sys.modules, 'winreg', types.SimpleNamespace(
        HKEY_CURRENT_USER=1, OpenKey=lambda *_: Key(), QueryValueEx=query))
    monkeypatch.setattr(sys, 'platform', 'win32')
    assert system.wanted() == mode


@pytest.mark.parametrize('portal, scheme, gtk, mode', [
    ('(<<uint32 1>>,)', None, None, 'dark'),
    ('(<<uint32 2>>,)', "'prefer-dark'", None, 'light'),
    ('(<<uint32 0>>,)', "'prefer-dark'", None, 'dark'),
    # Ubuntu in light mode
    ('(<<uint32 0>>,)', "'default'", "'Yaru'", 'light'),
    ('(<<uint32 0>>,)', None, None, 'light'),
    (None, "'default'", "'Yaru'", 'light'),
    (None, "'prefer-light'", None, 'light'),
    (None, "'default'", "'Yaru-dark'", 'dark'),
    (None, None, None, None)])
def test_linux(monkeypatch, portal, scheme, gtk, mode):
    def ask(*command):
        return portal if command[0] == 'gdbus' else (
            scheme if command[-1] == 'color-scheme' else gtk)
    monkeypatch.setattr(sys, 'platform', 'linux')
    monkeypatch.setattr(system, 'ask', ask)
    assert system.wanted() == mode


def test_other_computers(monkeypatch):
    monkeypatch.setattr(sys, 'platform', 'freebsd14')
    assert system.wanted() is None


def test_a_command_that_is_not_there():
    assert system.ask('there-is-no-such-command') is None
    assert system.ask(sys.executable, '-c', 'raise SystemExit(1)') == ''
    assert system.ask(sys.executable, '-c', 'print("hello")') == 'hello'


@pytest.mark.skipif(sys.platform != 'darwin', reason='Only on a Mac')
def test_this_mac_answers_quickly():
    start = time.time()
    assert system.wanted() in ('dark', 'light')
    assert time.time() - start < 1


@pytest.mark.skipif(sys.platform != 'darwin', reason='Only on a Mac')
def test_a_mac_without_the_setting_is_light(monkeypatch):
    # The real command, with a name that no Mac has: like in light mode
    ask = system.ask
    monkeypatch.setattr(system, 'ask', lambda *command: ask(
        *command[:-1], 'ThereIsNoSuchSetting'))
    assert system.wanted() == 'light'
