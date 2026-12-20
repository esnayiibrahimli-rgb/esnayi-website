(() => {
  const tr = document.documentElement.lang === 'tr';
  const pairs = {
    'ana-sayfa':'home', hakkimda:'about', 'online-terapi':'online-therapy',
    'calisma-alanlarim':'areas', hizmetler:'services', blog:'blog', iletisim:'contact'
  };
  const translations = tr ? pairs : Object.fromEntries(Object.entries(pairs).map(([a,b]) => [b,a]));
  const panel = document.querySelector('#mobilePanel');
  const toggle = document.querySelector('#menuToggle');
  const language = document.querySelector('.language');
  const sections = document.querySelectorAll('.page-section');
  const header = document.querySelector('header');
  const links = document.querySelectorAll('.nav-links a, .nav-cta, #mobilePanel a, .footer-links a');
  const title = document.title;
  const name = document.querySelector('h1').textContent;

  new ResizeObserver(() => {
    document.documentElement.style.setProperty('--header', header.offsetHeight + 'px');
  }).observe(header);
  toggle.onclick = () => {
    toggle.focus();
    panel.showModal();
    toggle.setAttribute('aria-expanded', 'true');
  };
  document.querySelector('#closePanel').onclick = () => panel.close();
  panel.addEventListener('click', event => {
    if (event.target !== panel) return;
    const bounds = panel.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right) panel.close();
  });
  panel.onclose = () => toggle.setAttribute('aria-expanded', 'false');
  matchMedia('(min-width: 1101px)').onchange = e => {
    if (e.matches && panel.open) panel.close();
  };

  function display(target, focus) {
    if (panel.open) panel.close();
    const current = target.closest('.page-section');
    sections.forEach(section => section.classList.toggle('active', section === current));
    links.forEach(link => {
      if (link.hash === '#' + current.id) link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    });
    const translated = translations[current.id];
    language.href = (tr ? '/en/' : '/') + (translated && current !== sections[0] ? '#' + translated : '');
    const label = panel.querySelector('[aria-current]')?.textContent || current.querySelector('.eyebrow')?.textContent;
    document.title = current === sections[0] || !label ? title : label + ' | ' + name;
    if (focus) {
      target.tabIndex = -1;
      target.focus({preventScroll:true});
    }
    if (target === current) window.scrollTo(0,0);
    else target.scrollIntoView({block:'start'});
  }

  function restore() {
    const target = document.getElementById(location.hash.slice(1));
    display(target?.closest('.page-section') ? target : sections[0], true);
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const target = link.classList.contains('skip') ? document.querySelector('.page-section.active') : document.getElementById(link.hash.slice(1));
    if (!target?.closest('.page-section')) return;
    event.preventDefault();
    if (!link.classList.contains('skip') && location.hash !== link.hash) history.pushState(null,'',link.hash);
    display(target,true);
  });
  window.addEventListener('hashchange',restore);
  if (location.hash) restore();
  else display(sections[0],false);
})();
