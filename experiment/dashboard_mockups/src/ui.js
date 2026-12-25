// Shared by all three pages: draws the logo and icons, theme switch, tab pills.
{
  for (const el of document.querySelectorAll('.mark')) el.innerHTML = `<svg viewBox="80 80 352 352" aria-hidden="true">${LOGO}</svg>`;
  for (const el of document.querySelectorAll('[data-ico]')) {
    el.classList.add('ico');
    el.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[el.dataset.ico]}</svg>`;
  }
  const root = document.documentElement;
  const sw = document.getElementById('theme');
  const show = () => sw?.setAttribute('aria-pressed', root.dataset.theme === 'dark');
  show();
  sw?.addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('mock-theme', root.dataset.theme); } catch {}
    show();
    dispatchEvent(new Event('themechange'));
  });
}
const calm = matchMedia('(prefers-reduced-motion: reduce)');
function swap(change) {
  if (document.startViewTransition && !calm.matches) document.startViewTransition(change); else change();
}
function tabs(list, onPick) {
  const all = [...list.querySelectorAll('[role=tab]')];
  const pick = (t, focus) => {
    if (focus) t.focus();
    if (t.getAttribute('aria-selected') === 'true') return;
    swap(() => {
      for (const x of all) { x.setAttribute('aria-selected', x === t); x.tabIndex = x === t ? 0 : -1; }
      onPick(t.dataset.tab);
    });
    t.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  };
  for (const t of all) t.addEventListener('click', () => pick(t));
  list.addEventListener('keydown', e => {
    const i = all.indexOf(document.activeElement), n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: all.length - 1 }[e.key];
    if (n === undefined) return;
    e.preventDefault(); pick(all[(n + all.length) % all.length], true);
  });
}
