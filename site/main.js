// Entry point for a9l.im portfolio. Wires DOM cache, renders dynamic cards,
// and boots all subsystems (router, home, etc.).

import { initRouter } from './src/router.js';
import { initTheme } from './src/theme.js';
import { initMobileMenu } from './src/mobile-menu.js';
import { triggerFadeIns } from './src/animations.js';
import { showBlogListing, showBlogPost } from './src/blog.js';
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
    blogListing: document.getElementById('blog-listing'),
    blogPost:    document.getElementById('blog-post'),
    blogListCt:  document.getElementById('blog-list-container'),
    blogContent: document.getElementById('blog-post-content'),
    blogTagFilter: document.getElementById('blog-tag-filter'),
};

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
    showBlogPost: (slug) => showBlogPost(slug, $),
    showBlogListing: (tag) => showBlogListing($, tag),
    setProjectFilter,
});

initHome();
// The time-horizon figure and its data load once the page is idle.
const loadHorizon = () => import('./src/horizon.js').then((m) => m.initHorizon());
if (location.hash === '#fits') loadHorizon();
else if (typeof requestIdleCallback === 'function') requestIdleCallback(loadHorizon, { timeout: 1500 });
else setTimeout(loadHorizon, 300);
