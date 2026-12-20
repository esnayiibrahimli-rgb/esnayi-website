(() => {
  // Preserve inbound links from the former single-page site.
  function legacyRoute() {
    if (!['/', '/en/'].includes(location.pathname)) return;
    const id = location.hash.slice(1);
    if (!id) return;
    const routes = JSON.parse(document.getElementById('legacy-routes').textContent);
    if (!Object.prototype.hasOwnProperty.call(routes, id)) return;
    const url = new URL(routes[id], location.origin);
    url.search = location.search;
    location.replace(url.href);
  }
  window.addEventListener('hashchange', legacyRoute);
  legacyRoute();

  const panel = document.querySelector('#mobilePanel');
  const toggle = document.querySelector('#menuToggle');
  const header = document.querySelector('header');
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
  new ResizeObserver(() => {
    if (panel.open && !toggle.offsetWidth) panel.close();
  }).observe(toggle);

  window.addEventListener('pageshow', () => {
    if (panel.open) panel.close();
  });
})();
