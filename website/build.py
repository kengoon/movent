"""Builds the website of Movent.

    python -m pip install -r website/requirements.txt
    python website/build.py             # Into website/_site
    python website/build.py --serve     # And shows it at http://localhost:8000

The pages are in docs/, tutorials/ and blog/ (Markdown), and templates/ (HTML).
"""
import argparse
import datetime
import functools
import html
import http.server
import json
import os
import pathlib
import re
import shutil
import sys
import urllib.request
from html.parser import HTMLParser

import jinja2
import markdown

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
GAME = ROOT / 'examples/fighter_game'
URL = 'https://kengoon.github.io/movent/'
REPO = 'https://github.com/kengoon/movent'
# The files of a release, see app/build.py
APPS = {'mac': 'Movent-Mac.dmg', 'windows': 'Movent-Windows.exe',
        'linux': 'Movent-Linux.AppImage',
        'linux-arm': 'Movent-Linux-ARM.AppImage'}

# The pages of the docs, in the order of the list on the left
DOCS = [
    ('Getting started', ['index', 'installation', 'quick-start']),
    ('The window', ['the-window', 'start-screen', 'moves', 'the-fighter',
                    'timeline', 'settings', 'the-hit', 'moves-in-a-row',
                    'pictures-that-change', 'touch-areas', 'photo-or-video',
                    'saving', 'gif-or-video', 'colors-and-menus', 'shortcuts']),
    ('Rigby2D', ['rigby2d', 'send-to-the-game',
                 'what-works']),
    ('KivEnt', ['in-your-game', 'skeleton-system', 'hits-in-your-game']),
    ('Your own character', ['your-character', 'file-formats']),
    ('Help', ['troubleshooting', 'questions', 'privacy', 'developers'])]
TUTORIALS = [
    'open-movent', 'jump-kick', 'make-it-hit', 'a-move-without-end',
    'swing-the-sword', 'copy-a-video', 'play-it-in-kivent',
    'from-rigby2d-to-your-game']
# Pages that are written in HTML: template, address, title, description
PAGES = [
    ('home', '', 'Movent: make your KivEnt fighters move',
     'Movent is a free pose editor for the KivEnt game engine. Drag dots, and '
     'your fighter punches, kicks and jumps.'),
    ('features', 'features/', 'Features',
     'Everything Movent can do, with pictures.'),
    ('download', 'download/', 'Download Movent',
     'The free app for Mac, Windows and Linux.'),
    ('demos', 'demos/', 'Demos',
     'Play the moves of the example fighter in your browser, and drag her '
     'arms and legs.'),
    ('works-with', 'works-with/', 'Works with',
     'The game engine and the rig editors that Movent works with: KivEnt and '
     'Rigby2D.'),
    ('compare', 'compare/', 'Movent and Rigby2D',
     'What Movent does, what Rigby2D does, and how they work together.'),
    ('roadmap', 'roadmap/', 'Roadmap', 'What Movent can do, and what comes '
     'next.'),
    ('brand', 'brand/', 'Name, icon and colors',
     'The icon and the colors of Movent.')]


class Words(HTMLParser):
    """The text of a page, for the search"""

    def __init__(self):
        super().__init__()
        self.found, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ('script', 'style')

    def handle_endtag(self, tag):
        self.skip -= tag in ('script', 'style')

    def handle_data(self, data):
        if not self.skip:
            self.found.append(data)


def words(text):
    parser = Words()
    parser.feed(re.sub(r'<a class="headerlink".*?</a>', '', text))
    return ' '.join(' '.join(parser.found).split())


def picture(match):
    """![text](name) with a video or a picture of media/"""
    text, name = match.groups()
    alt = html.escape(text, quote=True)
    file = HERE / 'media' / name
    if not file.exists():
        sys.exit(f'There is no picture {name}')
    if name.endswith('.mp4'):
        inner = (f'<video src="{{root}}media/{name}" autoplay loop muted '
                 f'playsinline controls aria-label="{alt}"></video>')
    else:
        from PIL import Image
        with Image.open(file) as image:
            w, h = image.size
        # Small parts of the window aren't made bigger
        style = f' style="max-width:{w // 2}px"' if w < 1100 else ''
        inner = (f'<img src="{{root}}media/{name}" width="{w}" height="{h}" '
                 f'loading="lazy" alt="{alt}"{style}>')
    return f'<figure>{inner}<figcaption>{alt}</figcaption></figure>'


def read(file):
    """A page in Markdown. The first lines are its title and description."""
    head, text = file.read_text('utf-8').split('\n---\n', 1)
    page = dict(line.split(': ', 1) for line in head.strip().splitlines())
    # << my_game.py shows the whole file from code/
    text = re.sub(r'^<< (\S+)$', lambda match: '```python\n' + (
        HERE / 'code' / match[1]).read_text('utf-8') + '```', text,
        flags=re.M)
    text = re.sub(r'^!\[(.*?)\]\(([\w.-]+)\)$', picture, text, flags=re.M)
    maker = markdown.Markdown(
        extensions=['tables', 'fenced_code', 'codehilite', 'toc',
                    'admonition', 'attr_list', 'md_in_html', 'sane_lists'],
        extension_configs={
            'codehilite': {'guess_lang': False, 'css_class': 'code'},
            'toc': {'permalink': '#', 'toc_depth': '2-3'}})
    page['html'] = maker.convert(text)
    page['toc'] = [
        (item['id'], html.unescape(item['name']))
        for item in maker.toc_tokens]
    page['name'] = file.stem
    # Tables can be wider than a phone
    page['html'] = page['html'].replace(
        '<table>', '<div class="table"><table>').replace(
        '</table>', '</table></div>')
    return page


class Site:
    def __init__(self, target, url, release):
        self.target, self.url, self.release = target, url, release
        self.jinja = jinja2.Environment(
            loader=jinja2.FileSystemLoader(HERE / 'templates'),
            autoescape=False, undefined=jinja2.StrictUndefined,
            trim_blocks=True, lstrip_blocks=True)
        self.addresses, self.search = [], []

    def write(self, address, template, title, description, text='', **more):
        """address: '' is the first page, and 'docs/' a folder"""
        depth = address.count('/')
        root = '../' * depth or './'
        made = self.jinja.get_template(f'{template}.html').render(
            root=root, title=title, description=description, repo=REPO,
            url=self.url, address=address, year=datetime.date.today().year,
            text=text, release=self.release, **more)
        # In Markdown, {root} is the first page
        made = made.replace('{root}', root)
        file = self.target / address
        file = file / 'index.html' if not address.endswith('.html') else file
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(made, 'utf-8')
        if address != '404.html':
            self.addresses.append(address)
        return made

    def find(self, address, group, page):
        self.search.append({
            'a': address, 'g': group, 't': page['title'],
            'd': page['description'],
            'h': [name for _, name in page['toc']],
            'w': words(page['html'])})


def fighter():
    """What the player in the browser needs: the files of the example game"""
    def load(file):
        return json.loads(file.read_text('utf-8'))
    pages = load(GAME / 'assets/fighter.atlas')
    return {'skeleton': load(GAME / 'assets/fighter.json'),
            'atlas': pages['fighter.png'],
            'moves': {file.stem: load(file)
                      for file in sorted((GAME / 'moves').glob('*.json'))}}


def newest():
    """The newest release on GitHub that has the app for every computer. None if
    there is none yet, or if this computer is offline."""
    ask = urllib.request.Request(
        REPO.replace('github.com', 'api.github.com/repos') + '/releases',
        headers={'Accept': 'application/vnd.github+json'})
    if os.environ.get('GITHUB_TOKEN'):
        ask.add_header('Authorization', f'Bearer {os.environ["GITHUB_TOKEN"]}')
    try:
        with urllib.request.urlopen(ask, timeout=20) as answer:
            releases = json.load(answer)
    except (OSError, ValueError) as error:
        if 'CI' in os.environ:      # Better no new website than no downloads
            sys.exit(f'GitHub does not tell the releases: {error}')
        print(f'The releases are not known: {error}')
        return None
    for one in releases:
        files = {file['name']: file for file in one['assets']}
        # Right after a release, its apps are still being built
        if not (one['draft'] or one['prerelease']) and all(
                name in files for name in APPS.values()):
            return {'version': one['tag_name'].removeprefix('v'),
                    'page': one['html_url'], 'apps': {
                        system: {
                            'link': files[name]['browser_download_url'],
                            'size': f'{files[name]["size"] / 1e6:.0f} MB'}
                        for system, name in APPS.items()}}
    return None


def build(target, url=URL, release=None):
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    site = Site(target, url, release)
    shutil.copytree(HERE / 'static', target / 'static')
    shutil.copytree(HERE / 'media', target / 'media')
    shutil.copy(ROOT / 'icon/movent.png', target / 'static/icon.png')
    shutil.copy(GAME / 'assets/fighter.png', target / 'static/fighter.png')
    (target / 'static/fighter.json').write_text(
        json.dumps(fighter(), separators=(',', ':')), 'utf-8')
    from pygments.formatters import HtmlFormatter
    (target / 'static/code.css').write_text(
        HtmlFormatter(style='github-dark').get_style_defs('.code'), 'utf-8')

    tutorials = [read(HERE / f'tutorials/{name}.md') for name in TUTORIALS]
    docs = [(group, [read(HERE / f'docs/{name}.md') for name in names])
            for group, names in DOCS]
    posts = sorted((read(file) for file in (HERE / 'blog').glob('*.md')),
                   key=lambda page: page['date'], reverse=True)
    for folder, wanted in (('docs', {n for _, ns in DOCS for n in ns}),
                           ('tutorials', set(TUTORIALS))):
        there = {file.stem for file in (HERE / folder).glob('*.md')}
        if there != wanted:
            sys.exit(f'{folder}/: {there ^ wanted} is not in the list of '
                     'build.py, or has no file')

    for template, address, title, description in PAGES:
        made = site.write(address, template, title, description,
                          tutorials=tutorials, posts=posts)
        site.search.append({'a': address, 'g': 'Movent', 't': title,
                            'd': description, 'h': [],
                            'w': words(made.split('<main', 1)[1].split(
                                '</main>')[0])[:3000]})

    menu = [(group, [(page['title'], '' if page['name'] == 'index'
                      else page['name'] + '/') for page in pages])
            for group, pages in docs]
    flat = [(group, page) for group, pages in docs for page in pages]
    for i, (group, page) in enumerate(flat):
        path = '' if page['name'] == 'index' else page['name'] + '/'
        near = [None if not 0 <= k < len(flat) else (
            flat[k][1]['title'], 'docs/' + (
                '' if flat[k][1]['name'] == 'index'
                else flat[k][1]['name'] + '/')) for k in (i - 1, i + 1)]
        site.write(f'docs/{path}', 'doc', page['title'],
                   page['description'], page['html'], menu=menu, group=group,
                   base='docs/', here=path, toc=page['toc'], near=near,
                   source=f'website/docs/{page["name"]}.md')
        site.find(f'docs/{path}', 'Docs', page)

    site.write('tutorials/', 'tutorials', 'Tutorials',
               'Learn Movent step by step, from the first click to your own '
               'KivEnt game.', tutorials=tutorials)
    menu = [('Tutorials', [(f'{i}. {page["title"]}', page['name'] + '/')
                           for i, page in enumerate(tutorials, 1)])]
    for i, page in enumerate(tutorials):
        near = [None if not 0 <= k < len(tutorials) else (
            tutorials[k]['title'], f'tutorials/{tutorials[k]["name"]}/')
            for k in (i - 1, i + 1)]
        site.write(f'tutorials/{page["name"]}/', 'doc', page['title'],
                   page['description'], page['html'], menu=menu,
                   group=f'Tutorial {i + 1} of {len(tutorials)}',
                   base='tutorials/', here=page['name'] + '/',
                   toc=page['toc'], near=near,
                   source=f'website/tutorials/{page["name"]}.md')
        site.find(f'tutorials/{page["name"]}/', 'Tutorial', page)

    site.write('blog/', 'blog', 'Devlog', 'News about Movent.', posts=posts)
    for page in posts:
        site.write(f'blog/{page["name"]}/', 'post', page['title'],
                   page['description'], page['html'], date=page['date'])
        site.find(f'blog/{page["name"]}/', 'Devlog', page)

    # This page is shown for every wrong address, so its links are whole ones
    made = site.write('404.html', '404', 'This page is not here',
                      'This page is not here.')
    (target / '404.html').write_text(re.sub(
        r'(href|src)="\./', rf'\1="{url}', made).replace(
            'data-root="./"', f'data-root="{url}"'), 'utf-8')
    (target / 'static/search.json').write_text(
        json.dumps(site.search, separators=(',', ':')), 'utf-8')
    (target / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns='
        '"http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
            f'<url><loc>{url}{one}</loc></url>\n' for one in site.addresses)
        + '</urlset>\n', 'utf-8')
    (target / 'robots.txt').write_text(
        f'User-agent: *\nAllow: /\nSitemap: {url}sitemap.xml\n', 'utf-8')
    (target / '.nojekyll').touch()
    return site


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == 'id':
                self.ids.add(value)
            elif key in ('href', 'src', 'poster') and value:
                self.links.append(value)


def check(target, url=URL):
    """Every link inside of the website has to go somewhere"""
    pages, wrong = {}, []
    for file in target.rglob('*.html'):
        pages[file] = Links()
        pages[file].feed(file.read_text('utf-8'))
    for file, page in pages.items():
        for link in page.links:
            if link.startswith(url):
                link, start = link[len(url):], target
            elif re.match(r'[a-z]+:', link):
                continue
            else:
                start = file.parent
            path, _, name = link.partition('#')
            other = (start / path).resolve() if path else file
            if path and other.is_dir():
                other = other / 'index.html'
            if not other.exists():
                wrong.append(f'{file.relative_to(target)}: {link}')
            elif name and other in pages and name not in pages[other].ids:
                wrong.append(f'{file.relative_to(target)}: no #{name} in '
                             f'{link}')
    return wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--out', type=pathlib.Path, default=HERE / '_site')
    args = parser.parse_args()
    site = build(args.out, release=newest())
    wrong = check(args.out.resolve())
    if wrong:
        sys.exit('These links go nowhere:\n' + '\n'.join(sorted(set(wrong))))
    print(f'{len(site.addresses)} pages are in {args.out}, and all links work')
    if args.serve:
        print(f'Look at http://localhost:{args.port}')
        http.server.ThreadingHTTPServer(
            ('127.0.0.1', args.port), functools.partial(
                http.server.SimpleHTTPRequestHandler,
                directory=str(args.out))).serve_forever()


if __name__ == '__main__':
    main()
