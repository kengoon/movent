/* Which computer is this? The page then shows the right download first. Nothing
   is sent anywhere: the browser only looks at its own name. */
'use strict';

function whichComputer(browser = navigator) {
  const says = `${browser.userAgentData?.platform || ''} ${browser.userAgent}`;
  // An iPad says that it is a Mac, but no Mac has a touch screen
  if (/Android|iPhone|iPad|iPod|Mobile/.test(says)
      || (/Mac/.test(says) && browser.maxTouchPoints > 1)) return 'phone';
  if (/Windows/.test(says)) return 'windows';
  if (/Mac/.test(says)) return 'mac';
  if (/Linux|X11/.test(says) && !/CrOS|Chrom(e|ium) OS/.test(says)) return 'linux';
  return '';
}

(() => {
  const computer = whichComputer();
  // The big buttons on the other pages
  for (const button of document.querySelectorAll('.button[data-mac]')) {
    if (!button.dataset[computer]) continue;
    button.href = button.dataset[computer];
    button.textContent = `Download for ${{mac: 'Mac', windows: 'Windows', linux: 'Linux'}[computer]}`;
  }

  const page = document.querySelector('#download');
  if (!page) return;
  const parts = [...page.querySelectorAll('.get')];
  const chips = [...page.querySelectorAll('[data-choose]')];
  const choose = system => {
    parts.forEach(part => { part.hidden = part.dataset.system !== system; });
    chips.forEach(chip => chip.setAttribute(
      'aria-pressed', chip.dataset.choose === system));
  };
  chips.forEach(chip => chip.addEventListener('click', () => choose(chip.dataset.choose)));
  if (computer === 'phone') page.querySelector('[data-for="phone"]').hidden = false;
  // If it isn't clear which computer this is, all of them are shown
  if (parts.some(part => part.dataset.system === computer)) {
    page.querySelector('.others').hidden = false;
    choose(computer);
  }
  // Only some browsers tell which chip a Mac has
  if (computer === 'mac')
    navigator.userAgentData?.getHighEntropyValues?.(['architecture']).then(({architecture}) => {
      if (architecture === 'x86') page.querySelector('#old-mac').hidden = false;
    }).catch(() => {});
})();
