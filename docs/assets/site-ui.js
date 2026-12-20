/* Apply saved appearance before paint, then mount the shared accessible site shell. */
(() => {
  'use strict';

  const root = document.documentElement;
  const storageKey = 'mac-hermes-site-ui.v1';
  const defaults = { appearance: 'system', accent: 'teal', density: 'comfortable', navCollapsed: false };
  const appearances = ['system', 'light', 'dark'];
  const accents = ['teal', 'blue', 'violet', 'amber'];
  const densities = ['comfortable', 'compact'];
  const systemDark = window.matchMedia('(prefers-color-scheme: dark)');
  const mobile = window.matchMedia('(max-width: 50rem)');
  let settings = readSettings();
  let controls = null;
  let drawerOpen = false;
  let header = null;
  let sidebar = null;
  let content = null;
  let main = null;
  let navToggle = null;
  let appearanceButton = null;
  let appearancePanel = null;
  let backdrop = null;

  function sanitize(candidate) {
    const value = candidate && typeof candidate === 'object' ? candidate : {};
    return {
      appearance: appearances.includes(value.appearance) ? value.appearance : defaults.appearance,
      accent: accents.includes(value.accent) ? value.accent : defaults.accent,
      density: densities.includes(value.density) ? value.density : defaults.density,
      navCollapsed: typeof value.navCollapsed === 'boolean' ? value.navCollapsed : defaults.navCollapsed,
    };
  }

  function readSettings() {
    try {
      return sanitize(JSON.parse(window.localStorage.getItem(storageKey) || '{}'));
    } catch (_) {
      return { ...defaults };
    }
  }

  function saveSettings() {
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(settings));
    } catch (_) {
      // Preferences still apply for this page when storage is unavailable.
    }
  }

  function resolvedTheme() {
    return settings.appearance === 'system' ? (systemDark.matches ? 'dark' : 'light') : settings.appearance;
  }

  function applySettings(notify = true) {
    const theme = resolvedTheme();
    root.dataset.uiTheme = theme;
    root.dataset.uiAppearance = settings.appearance;
    root.dataset.uiAccent = settings.accent;
    root.dataset.uiDensity = settings.density;
    root.dataset.navCollapsed = String(settings.navCollapsed);
    if (controls) {
      controls.appearance.value = settings.appearance;
      controls.accent.value = settings.accent;
      controls.density.value = settings.density;
      syncNavigation();
    }
    if (notify) {
      document.dispatchEvent(new CustomEvent('site-ui:change', {
        detail: { theme, ...settings },
      }));
    }
  }

  function updateSettings(change) {
    settings = sanitize({ ...settings, ...change });
    saveSettings();
    applySettings();
  }

  // This synchronous write runs in the document head before page styles are painted.
  root.dataset.navDrawerOpen = 'false';
  applySettings(false);

  const paths = {
    brand: 'M3 5h18v14H3z M3 10h18 M9 10v9 M15 10v9',
    menu: 'M4 6h16 M4 12h16 M4 18h16',
    panelOpen: 'M3 4h18v16H3z M8 4v16 M12 9l3 3-3 3',
    panelClose: 'M3 4h18v16H3z M8 4v16 M15 9l-3 3 3 3',
    close: 'M6 6l12 12 M18 6L6 18',
    appearance: 'M12 3V1 M12 23v-2 M5 5L3.5 3.5 M20.5 20.5L19 19 M3 12H1 M23 12h-2 M5 19l-1.5 1.5 M20.5 3.5L19 5 M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10Z',
    overview: 'M3 11l9-8 9 8v10H6V10 M10 21v-6h4v6',
    capability: 'M12 2 14.9 8.1 21 11 14.9 13.9 12 20 9.1 13.9 3 11 9.1 8.1Z M20 2v4 M18 4h4',
    sources: 'M4 5h10l6 6v9H4z M14 5v6h6 M8 14h8 M8 17h5',
    dashboard: 'M3 4h18v16H3z M3 9h18 M7 16l3-3 3 2 4-4',
    paired: 'M4 5h7v10H4z M13 9h7v10h-7z M7.5 15v4h5.5 M10 5h7v4',
    thunderbolt: 'M13 2 4 14h7l-1 8 10-12h-7l1-8Z',
    external: 'M13 5h6v6 M19 5l-9 9 M17 13v6H5V7h6',
  };

  function icon(name) {
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('class', 'site-icon');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    const path = document.createElementNS(ns, 'path');
    path.setAttribute('d', paths[name]);
    svg.append(path);
    return svg;
  }

  function make(tag, className, text) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined) item.textContent = text;
    return item;
  }

  function button(className, label, iconName) {
    const item = make('button', className);
    item.type = 'button';
    item.setAttribute('aria-label', label);
    item.title = label;
    item.append(icon(iconName));
    return item;
  }

  function bindMedia(query, callback) {
    if (query.addEventListener) query.addEventListener('change', callback);
    else query.addListener(callback);
  }

  function hrefFor(siteRoot, path, currentHref) {
    return currentHref || `${siteRoot}${path}`;
  }

  const pages = [
    { id: 'overview', label: 'Benchmarks', path: '', icon: 'overview' },
    { id: 'capability-showdown', label: 'Capability comparison', path: 'capability-showdown/', icon: 'capability' },
    { id: 'source-watch', label: 'Source updates', path: 'source-watch/', icon: 'sources' },
    { id: 'fleet-dashboard', label: 'Dashboard lab', path: 'fleet-dashboard/', icon: 'dashboard' },
    { id: 'paired-controls', label: 'Paired controls', path: 'paired-controls/', icon: 'paired' },
    { id: 'dual-tb5', label: 'Dual TB5 throughput', path: 'dual-tb5/', icon: 'thunderbolt' },
  ];

  function buildGlobalNav(current, siteRoot, currentHref) {
    const nav = make('nav', 'site-global-nav');
    nav.setAttribute('aria-label', 'Site navigation');
    const heading = make('div', 'site-sidebar-heading site-nav-heading', 'Pages');
    const list = make('ul', 'site-global-list');
    for (const page of pages) {
      const link = make('a', 'site-global-link');
      link.href = hrefFor(siteRoot, page.path, current === page.id ? currentHref : null);
      link.setAttribute('aria-label', page.label);
      link.title = page.label;
      if (page.id === current) link.setAttribute('aria-current', 'page');
      link.append(icon(page.icon), make('span', 'site-link-label', page.label));
      const entry = make('li');
      entry.append(link);
      list.append(entry);
    }
    nav.append(heading, list);
    return nav;
  }

  function selectControl(label, id, choices, onChange) {
    const wrapper = make('div', 'site-appearance-control');
    const caption = make('label', '', label);
    caption.htmlFor = id;
    const selection = make('select');
    selection.id = id;
    for (const [value, title] of choices) {
      const option = make('option', '', title);
      option.value = value;
      selection.append(option);
    }
    selection.addEventListener('change', () => onChange(selection.value));
    wrapper.append(caption, selection);
    return { wrapper, selection };
  }

  function buildAppearance() {
    const appearance = make('div', 'site-appearance');
    appearanceButton = button('site-appearance-button', 'Appearance', 'appearance');
    appearanceButton.append(make('span', 'site-appearance-label', 'Appearance'));
    appearanceButton.id = 'site-appearance-button';
    appearanceButton.setAttribute('aria-controls', 'site-appearance-panel');
    appearanceButton.setAttribute('aria-expanded', 'false');
    appearancePanel = make('section', 'site-appearance-panel');
    appearancePanel.id = 'site-appearance-panel';
    appearancePanel.hidden = true;
    appearancePanel.setAttribute('aria-labelledby', 'site-appearance-heading');
    const heading = make('h2', '', 'Appearance');
    heading.id = 'site-appearance-heading';
    const theme = selectControl('Theme', 'site-theme-choice', [
      ['system', 'Follow system'], ['light', 'Light'], ['dark', 'Dark'],
    ], (value) => updateSettings({ appearance: value }));
    const accent = selectControl('Accent color', 'site-accent-choice', [
      ['teal', 'Teal'], ['blue', 'Blue'], ['violet', 'Violet'], ['amber', 'Amber'],
    ], (value) => updateSettings({ accent: value }));
    const density = selectControl('Table density', 'site-density-choice', [
      ['comfortable', 'Comfortable'], ['compact', 'Compact'],
    ], (value) => updateSettings({ density: value }));
    const reset = make('button', 'site-appearance-reset', 'Reset appearance');
    reset.type = 'button';
    reset.addEventListener('click', () => updateSettings({
      appearance: defaults.appearance, accent: defaults.accent, density: defaults.density,
    }));
    controls = { appearance: theme.selection, accent: accent.selection, density: density.selection };
    appearancePanel.append(heading, theme.wrapper, accent.wrapper, density.wrapper, reset);
    appearance.append(appearanceButton, appearancePanel);
    appearanceButton.addEventListener('click', () => {
      if (appearancePanel.hidden) openAppearance();
      else closeAppearance(true);
    });
    return appearance;
  }

  function openAppearance() {
    if (drawerOpen) setDrawer(false, false);
    appearancePanel.hidden = false;
    appearanceButton.setAttribute('aria-expanded', 'true');
    controls.appearance.focus();
  }

  function closeAppearance(restoreFocus = false) {
    if (!appearancePanel || appearancePanel.hidden) return;
    appearancePanel.hidden = true;
    appearanceButton.setAttribute('aria-expanded', 'false');
    if (restoreFocus) appearanceButton.focus();
  }

  function syncNavigation() {
    if (!navToggle || !sidebar) return;
    const expanded = mobile.matches ? drawerOpen : !settings.navCollapsed;
    root.dataset.navDrawerOpen = String(mobile.matches && drawerOpen);
    navToggle.setAttribute('aria-expanded', String(expanded));
    const label = mobile.matches ? (drawerOpen ? 'Close navigation' : 'Open navigation')
      : (settings.navCollapsed ? 'Expand navigation' : 'Collapse navigation');
    navToggle.setAttribute('aria-label', label);
    navToggle.title = label;
    navToggle.replaceChildren(icon(mobile.matches ? (drawerOpen ? 'close' : 'menu')
      : (settings.navCollapsed ? 'panelOpen' : 'panelClose')));
    if (mobile.matches) {
      sidebar.inert = !drawerOpen;
      if (drawerOpen) sidebar.removeAttribute('aria-hidden');
      else sidebar.setAttribute('aria-hidden', 'true');
      if (content) content.inert = drawerOpen;
    } else {
      sidebar.inert = false;
      sidebar.removeAttribute('aria-hidden');
      if (content) content.inert = false;
    }
    backdrop.hidden = !(mobile.matches && drawerOpen);
  }

  function setDrawer(open, restoreFocus = true) {
    if (!mobile.matches) open = false;
    if (open) closeAppearance(false);
    drawerOpen = open;
    syncNavigation();
    if (open) {
      // Reopen at the top of the global navigation, even if the desktop rail
      // had been scrolled to a lower local section before changing viewport.
      sidebar.scrollTop = 0;
      const target = sidebar.querySelector('.site-global-link') || sidebar.querySelector('a[href]');
      if (target) requestAnimationFrame(() => {
        if (drawerOpen && mobile.matches) {
          sidebar.scrollTop = 0;
          target.focus({ preventScroll: true });
        }
      });
    } else if (restoreFocus) {
      navToggle.focus();
    }
  }

  function buildHeader(siteRoot) {
    const start = make('div', 'site-header-start');
    navToggle = button('site-icon-button site-nav-toggle', 'Open navigation', 'menu');
    navToggle.id = 'site-nav-toggle';
    navToggle.setAttribute('aria-controls', sidebar.id);
    navToggle.addEventListener('click', () => {
      if (mobile.matches) setDrawer(!drawerOpen);
      else updateSettings({ navCollapsed: !settings.navCollapsed });
    });
    const brand = make('a', 'site-brand');
    brand.href = siteRoot;
    brand.setAttribute('aria-label', 'Local AI benchmarks home');
    brand.append(icon('brand'), make('span', 'site-brand-label', 'Local AI benchmarks'));
    start.append(navToggle, brand);
    const actions = make('div', 'site-header-actions');
    const repository = make('a', 'site-repository-button');
    repository.href = 'https://github.com/Marslauncher/hermes-local-ai-benchmarking';
    repository.setAttribute('aria-label', 'GitHub repository');
    repository.title = 'GitHub repository';
    repository.append(make('span', 'site-repository-label', 'GitHub'), icon('external'));
    actions.append(buildAppearance(), repository);
    const children = [start, actions];
    if (!document.querySelector('a.site-skip-link[href="#main"], a.skip-link[href="#main"]')) {
      const skip = make('a', 'site-skip-link', 'Skip to main content');
      skip.href = '#main';
      children.unshift(skip);
    }
    header.replaceChildren(...children);
  }

  function mount() {
    const body = document.body;
    if (!body || !body.dataset.sitePage) return;
    header = document.querySelector('[data-site-topbar]');
    sidebar = document.querySelector('[data-site-sidebar]');
    content = document.querySelector('.site-content');
    if (!header || !sidebar || !content) return;
    main = document.getElementById('main') || content.querySelector('main, [role="main"]') || content;
    if (!main.id) main.id = 'main';
    if (main.id === 'main' && !main.hasAttribute('tabindex')) main.tabIndex = -1;
    if (!sidebar.id) sidebar.id = 'site-sidebar';
    sidebar.setAttribute('aria-label', 'Benchmark navigation');
    const current = body.dataset.sitePage;
    const siteRoot = body.dataset.siteRoot || './';
    const currentHref = body.dataset.siteCurrentHref || null;
    const localElements = [...sidebar.children];
    if (localElements.length) {
      const local = make('div', 'site-local-nav');
      // Preserve the existing page navigation and any handlers on its original nodes.
      local.append(...localElements);
      const links = [...local.querySelectorAll('a[href]')];
      if (links.length && links.every((link) => link.querySelector('svg'))) {
        local.dataset.siteRail = 'true';
        for (const link of links) {
          const label = link.getAttribute('aria-label') || link.textContent.trim();
          if (!link.hasAttribute('aria-label') && label) link.setAttribute('aria-label', label);
          if (!link.title && label) link.title = label;
          if (!link.querySelector('.site-link-label')) {
            const textNodes = [...link.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim());
            if (textNodes.length) {
              const text = make('span', 'site-link-label', textNodes.map((node) => node.textContent.trim()).join(' '));
              textNodes.forEach((node) => node.remove());
              link.append(text);
            }
          }
        }
      }
      if (!local.querySelector('.site-nav-heading')) local.prepend(make('div', 'site-sidebar-heading site-nav-heading', 'Sections'));
      sidebar.append(local);
    }
    sidebar.prepend(buildGlobalNav(current, siteRoot, currentHref));
    backdrop = make('div', 'site-drawer-backdrop');
    backdrop.hidden = true;
    backdrop.setAttribute('aria-hidden', 'true');
    backdrop.addEventListener('click', () => setDrawer(false));
    sidebar.after(backdrop);
    buildHeader(siteRoot);
    // Use the actual header height for the sticky rail and mobile overlay.
    // This accounts for text scaling and browser zoom without changing its min-height.
    const measureHeader = () => root.style.setProperty('--ui-topbar-offset', `${Math.ceil(header.getBoundingClientRect().height)}px`);
    measureHeader();
    if (typeof ResizeObserver === 'function') new ResizeObserver(measureHeader).observe(header);
    else window.addEventListener('resize', measureHeader);
    sidebar.addEventListener('click', (event) => {
      const link = event.target.closest('a[href]');
      if (!link || !drawerOpen) return;
      const samePage = link.pathname === location.pathname && link.search === location.search;
      setDrawer(false, !samePage);
      if (samePage && link.hash) requestAnimationFrame(() => main.focus({ preventScroll: true }));
    });
    document.addEventListener('pointerdown', (event) => {
      if (!appearancePanel.hidden && !appearancePanel.contains(event.target) && !appearanceButton.contains(event.target)) closeAppearance(false);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape') return;
      if (!appearancePanel.hidden) {
        closeAppearance(true);
        event.preventDefault();
      } else if (drawerOpen) {
        setDrawer(false);
        event.preventDefault();
      }
    });
    bindMedia(mobile, () => {
      // The desktop rail preference persists; the mobile overlay never occupies layout width.
      const wasOpen = drawerOpen;
      drawerOpen = false;
      syncNavigation();
      if ((wasOpen || sidebar.contains(document.activeElement)) && mobile.matches) navToggle.focus();
    });
    root.dataset.siteReady = 'true';
    applySettings();
  }

  bindMedia(systemDark, () => { if (settings.appearance === 'system') applySettings(); });
  window.addEventListener('storage', (event) => {
    if (event.key === storageKey || event.key === null) {
      settings = readSettings();
      applySettings();
    }
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount, { once: true });
  else mount();
})();
