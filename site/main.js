// Entry point for a9l.im portfolio. Wires DOM cache, renders dynamic cards,
// and boots all subsystems (router, home, etc.).

import { initRouter } from './src/router.js';
import { initTheme } from './src/theme.js';
import { initMobileMenu } from './src/mobile-menu.js';
import { triggerFadeIns } from './src/animations.js';
import { showListing, showPost } from './src/blog.js';
import { SECTIONS } from './src/route-meta.js';
import { PROJECTS } from './src/projects.js';
import { renderProjectCards, setProjectFilter } from './src/projects-page.js';
import { initHome } from './src/home.js';

// ─── DOM Cache ───
// Passed into subsystem init functions so they never call getElementById themselves
const $ = {
    navbar:      document.getElementById('navbar'),
    themeToggle: document.getElementById('theme-toggle'),
    menuToggle:  document.getElementById('menu-toggle'),
    mobileNav:   document.getElementById('mobile-nav'),
};

// Each post section (blog, slop) has the same elements under its own id prefix.
const sections = Object.fromEntries(Object.keys(SECTIONS).map(s => [s, {
    page:      document.getElementById('page-' + s),
    listing:   document.getElementById(s + '-listing'),
    post:      document.getElementById(s + '-post'),
    listCt:    document.getElementById(s + '-list-container'),
    content:   document.getElementById(s + '-post-content'),
    tagFilter: document.getElementById(s + '-tag-filter'),
}]));

const navLinks = document.querySelectorAll('.nav-link');
const pages    = document.querySelectorAll('.page-section');

renderProjectCards({
    page: 'sims',
    container: document.querySelector('.sims-grid'),
    filterEl: document.getElementById('sims-tag-filter'),
    projects: PROJECTS.filter(p => !p.external),
});
renderProjectCards({
    page: 'projects',
    container: document.querySelector('.projects-grid'),
    filterEl: document.getElementById('projects-tag-filter'),
    projects: PROJECTS.filter(p => p.external),
});

// ─── Init ───
initTheme($);
initMobileMenu($);

initRouter({
    $,
    pages,
    navLinks,
    triggerFadeIns,
    showPost: (section, slug) => showPost(sections[section], section, slug),
    showListing: (section, tag) => showListing(sections[section], section, tag),
    setProjectFilter,
});

initHome();
// The time-horizon figure and its data load once the page is idle.
const loadHorizon = () => import('./src/horizon.js').then((m) => m.initHorizon());
if (location.hash === '#fits') loadHorizon();
else if (typeof requestIdleCallback === 'function') requestIdleCallback(loadHorizon, { timeout: 1500 });
else setTimeout(loadHorizon, 300);
