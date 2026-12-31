"""Asks the computer if it is in light or dark mode: macOS, Windows, Linux."""
import subprocess
import sys


def ask(*command):
    """What a command answers. '' if it ends with an error, and None if there is
    no such command, or if it takes too long."""
    try:
        answer = subprocess.run(
            command, capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    return answer.stdout.strip() if answer.returncode == 0 else ''


def mac():
    # In light mode there is no such setting, and the command ends with an
    # error
    answer = ask('defaults', 'read', '-g', 'AppleInterfaceStyle')
    if answer is None:
        return None
    return 'dark' if answer.lower() == 'dark' else 'light'


def windows():
    import winreg
    try:
        with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r'Software\Microsoft\Windows\CurrentVersion\Themes'
                r'\Personalize') as key:
            light, _ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
    except OSError:     # Older than Windows 10
        return None
    return 'light' if light else 'dark'


def linux():
    # All newer desktops (GNOME, KDE and others) answer this one
    answer = ask(
        'gdbus', 'call', '--session', '--timeout', '1',
        '--dest', 'org.freedesktop.portal.Desktop',
        '--object-path', '/org/freedesktop/portal/desktop',
        '--method', 'org.freedesktop.portal.Settings.Read',
        'org.freedesktop.appearance', 'color-scheme')
    if answer and 'uint32 1' in answer:
        return 'dark'
    if answer and 'uint32 2' in answer:
        return 'light'
    # 0 means: the person has not chosen. Then ask GNOME itself.
    known = bool(answer and 'uint32 0' in answer)
    for name in 'color-scheme', 'gtk-theme':
        answer = ask('gsettings', 'get', 'org.gnome.desktop.interface', name)
        if answer and 'dark' in answer.lower():
            return 'dark'
        if answer and 'light' in answer.lower():
            return 'light'
        known = known or bool(answer)
    # Ubuntu never says 'light'. Its light mode is called 'default'.
    return 'light' if known else None


def wanted():
    """'dark' or 'light', or None if the computer doesn't say it"""
    if sys.platform == 'darwin':
        return mac()
    if sys.platform == 'win32':
        return windows()
    if sys.platform.startswith('linux'):
        return linux()
    return None
