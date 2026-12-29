/* The menu, the colors, the search, and the buttons that copy code */
'use strict';

const root = document.documentElement.dataset.root;
const $ = (what, where = document) => where.querySelector(what);

// Light or dark
$('#look').addEventListener('click', () => {
  const now = document.documentElement.dataset.look === 'light' ? 'dark' : 'light';
  document.documentElement.dataset.look = now;
  try { localStorage.setItem('look', now); } catch {}
});

// The menus on a phone
for (const [button, target] of [['#menu', '#nav'], ['#docs-menu', '#side']]) {
  const one = $(button), other = $(target);
  one?.addEventListener('click', () => {
    const open = other.classList.toggle('open');
    one.setAttribute('aria-expanded', open);
  });
}

// Copy the code
for (const box of document.querySelectorAll('.code')) {
  const button = document.createElement('button');
  button.className = 'copy';
  button.textContent = 'Copy';
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText($('pre', box).innerText.trimEnd());
      button.textContent = 'Copied';
    } catch {
      button.textContent = 'Select it, please';
    }
    setTimeout(() => { button.textContent = 'Copy'; }, 1600);
  });
  box.append(button);
}

// Which part of the page you are reading
const links = [...document.querySelectorAll('#toc a')];
if (links.length) {
  const look = () => {
    let now = links[0];
    for (const link of links) {
      const part = document.getElementById(decodeURIComponent(link.hash.slice(1)));
      if (part && part.getBoundingClientRect().top < 140) now = link;
    }
    links.forEach(link => link.classList.toggle('now', link === now));
  };
  addEventListener('scroll', look, {passive: true});
  look();
}

// Search
const dialog = $('#search'), field = $('#search input'), list = $('#found');
let pages;

async function openSearch() {
  dialog.showModal();
  field.select();
  pages ||= await fetch(`${root}static/search.json`).then(answer => answer.json());
  search();
}

function search() {
  const words = field.value.toLowerCase().split(/\s+/).filter(Boolean);
  list.replaceChildren();
  if (!pages || !words.length) return;
  const found = pages.map(page => {
    let points = 0;
    for (const word of words) {
      const here = (page.t.toLowerCase().includes(word) ? 12 : 0)
        + (page.h.some(one => one.toLowerCase().includes(word)) ? 5 : 0)
        + (page.d.toLowerCase().includes(word) ? 3 : 0)
        + Math.min(page.w.toLowerCase().split(word).length - 1, 4);
      if (!here) return [0, page];
      points += here;
    }
    return [points, page];
  }).filter(([points]) => points).sort((a, b) => b[0] - a[0]).slice(0, 8);
  if (!found.length) {
    const none = document.createElement('p');
    none.textContent = 'Nothing found. Try another word.';
    list.append(none);
  }
  for (const [, page] of found) {
    const link = document.createElement('a');
    link.href = root + page.a;
    const at = page.w.toLowerCase().indexOf(words[0]);
    const text = at < 0 ? page.d : (at > 40 ? '... ' : '')
      + page.w.slice(Math.max(at - 40, 0), at + 90) + ' ...';
    for (const [tag, inside] of [['small', page.g], ['b', page.t], ['span', text]]) {
      const one = document.createElement(tag);
      one.textContent = inside;
      link.append(one);
    }
    list.append(link);
  }
}

document.querySelectorAll('.open-search').forEach(one =>
  one.addEventListener('click', openSearch));
field.addEventListener('input', search);
field.addEventListener('keydown', event => {
  if (event.key === 'Enter') $('a', list)?.click();
});
dialog.addEventListener('click', event => {
  if (event.target === dialog) dialog.close();
});
addEventListener('keydown', event => {
  const typing = /INPUT|TEXTAREA/.test(document.activeElement.tagName);
  if ((event.key === '/' && !typing) || (event.key === 'k' && (event.metaKey || event.ctrlKey))) {
    event.preventDefault();
    if (!dialog.open) openSearch();
  }
});

// People who don't like movement decide themselves when a video plays
if (matchMedia('(prefers-reduced-motion: reduce)').matches)
  document.querySelectorAll('video[autoplay]').forEach(video => {
    video.removeAttribute('autoplay');
    video.controls = true;
    video.pause();
  });

window.Movent?.startHero(root);
window.Movent?.startDemos(root);
