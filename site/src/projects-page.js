// Renders the projects grid page from the shared PROJECTS data array.
//
// Tag filtering: `?tag={slug}` on /sims or /projects narrows the grid. Slugs
// are generated at build time from each tag's label (tools/build.mjs); the
// chip text is the label at the same index.

const ARROW_SVG = _ICON.projectArrow;

// Every grid rendered (sims + projects) is tracked so a filter change
// re-renders the grids of its page.
let _renders = [];
const _activeTag = {};   // page name -> active tag slug, or absent for "all"

/** Listing URL for a filter chip, built from the live URL. */
function filterHref(page, slug) {
    const url = new URL(window.location.href);
    url.pathname = '/' + page;
    if (slug) url.searchParams.set('tag', slug);
    else url.searchParams.delete('tag');
    return url.pathname + url.search;
}

/** slug -> { label, count } across a grid's projects, most-used first. */
function tagIndex(projects) {
    const map = new Map();
    for (const p of projects) {
        const slugs = p.tagSlugs || [];
        const labels = p.tags || [];
        slugs.forEach((slug, i) => {
            const seen = map.get(slug);
            if (seen) { seen.count++; return; }
            map.set(slug, { label: labels[i] == null ? slug : labels[i], count: 1 });
        });
    }
    return [...map.entries()].sort((a, b) => b[1].count - a[1].count || a[1].label.localeCompare(b[1].label));
}

/**
 * Set the active tag for a page's grids and re-render them. main.js renders
 * unfiltered at boot and the router calls this once the URL is parsed, so the
 * no-change case must stay cheap.
 */
export function setProjectFilter(page, slug) {
    const next = slug || null;
    if ((_activeTag[page] || null) === next) return;
    if (next) _activeTag[page] = next;
    else delete _activeTag[page];
    _renders.filter(r => r.page === page).forEach(renderSpec);
}

/** Generate .project-card markup for each project and inject into container. */
export function renderProjectCards(spec) {
    if (!_renders.some(r => r.container === spec.container)) _renders.push(spec);
    renderSpec(spec);
}

function renderSpec(spec) {
    const { page, container, filterEl, projects } = spec;
    spec.rendered = true;
    const active = _activeTag[page] || null;
    const index = tagIndex(projects);

    if (filterEl) {
        const chip = (href, label, isActive, count) =>
            `<a class="tag-chip${isActive ? ' active' : ''}" href="${escapeHtml(href)}" data-page="${escapeHtml(page)}"`
            + `${isActive ? ' aria-current="true"' : ''}>${escapeHtml(label)}`
            + `${count == null ? '' : `<span class="tag-chip-count">${count}</span>`}</a>`;
        filterEl.innerHTML = chip(filterHref(page, null), 'all', !active, null)
            + index.map(([slug, e]) => chip(filterHref(page, slug), e.label, slug === active, e.count)).join('');
    }

    // An unknown slug (stale link, hand-typed) filters to nothing rather than
    // silently showing everything — the chip row above is the way back.
    const shown = active ? projects.filter(p => (p.tagSlugs || []).includes(active)) : projects;

    const cardHtml = (p) => {
        const { title, longDesc } = p;
        const tags = p.tags || [];
        const tagsHtml = tags.map(tag => `<span class="project-tag">${escapeHtml(tag)}</span>`).join('');
        const packages = p.packages || [];
        const packagesHtml = packages.length ? `<div class="project-packages" aria-label="Available package registries">
            ${packages.map(pkg => `<a class="project-package" href="${escapeHtml(pkg.href)}" target="_blank" rel="noopener noreferrer" aria-label="Open ${escapeHtml(pkg.name)} on ${escapeHtml(pkg.registry)}">
                <code class="project-package-install">${escapeHtml(pkg.install)}</code>
            </a>`).join('')}
        </div>` : '';
        const footerHtml = `<div class="project-card-footer">
            ${packagesHtml}
            <div class="project-tags">${tagsHtml}</div>
        </div>`;

        // Planned entries are non-clickable: a subdued <article> card with a
        // "planned" tag and no arrow/link, sorted to the end of the grid.
        if (p.planned) {
            return `<article class="project-card project-card-planned glass">
                <div class="project-card-main">
                    <div class="project-card-top">
                        <span class="project-emoji" aria-hidden="true">${escapeHtml(p.emoji)}</span>
                        <h3 class="project-title">${escapeHtml(title)}</h3>
                        <span class="project-planned-tag">planned</span>
                    </div>
                    <p class="project-desc">${escapeHtml(longDesc)}</p>
                </div>
                ${footerHtml}
            </article>`;
        }

        const ext = p.external ? ' target="_blank" rel="noopener noreferrer"' : '';
        return `<article class="project-card glass fade-in">
            <a href="${escapeHtml(p.href)}" class="project-card-main"${ext}>
                <div class="project-card-top">
                    <span class="project-emoji" aria-hidden="true">${escapeHtml(p.emoji)}</span>
                    <h3 class="project-title">${escapeHtml(title)}</h3>
                    <span class="project-arrow" aria-hidden="true">${ARROW_SVG}</span>
                </div>
                <p class="project-desc">${escapeHtml(longDesc)}</p>
            </a>
            ${footerHtml}
        </article>`;
    };

    // Each grid splits into a flagged "Major" group and a "Minor" group, each
    // under a full-width .section-label heading. Source order is preserved
    // within each group. Labels only show when both groups are populated.
    const major = shown.filter(p => p.major);
    const minor = shown.filter(p => !p.major);
    const label = (text) => `<h2 class="section-label">${escapeHtml(text)}</h2>`;

    container.innerHTML = !shown.length
        ? '<p class="tag-empty">Nothing here with that tag.</p>'
        : (major.length && minor.length)
            ? label('Major') + major.map(cardHtml).join('')
                + label('Minor') + minor.map(cardHtml).join('')
            : shown.map(cardHtml).join('');
}
