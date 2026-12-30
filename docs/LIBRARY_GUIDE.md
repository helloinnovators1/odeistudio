# Documentation Library

The browser-based documentation hub is available at [index.html](index.html).

## Library behavior

- Discovers Markdown, MDX, reStructuredText and text documentation from the repository's Git tree.
- Includes documentation under `docs/` and recognized repository-level guidance files.
- Organizes documents into virtual categories (implementation, architecture, operations, security, research, economics and delivery) without moving canonical source files.
- Opens source files from the repository and provides a dedicated print layout.
- Uses a collapsible icon-rail sidebar on desktop and an off-canvas navigation drawer on mobile.

## Source-of-truth and organization

The original files remain in their existing repository paths. This is intentional: moving established technical documents can break relative links, issue references, automation, and contributor workflows. The library provides a holistic category and card-based view while retaining direct source paths. Future physical reorganizations should be performed as explicit, link-audited migrations.

## Hosting

Serve the repository's `docs/` directory as a static site (or configure the hosting project's output/root directory to `docs`). Open `/index.html` from that directory. The catalogue uses the public GitHub repository tree API and raw file URLs, so the repository must remain publicly accessible for anonymous browsing. Hosting uptime depends on the selected hosting provider; 24/7 availability is a service objective, not a guarantee made by this static page.

## Accessibility and print

The interface supports keyboard focus, semantic navigation, live search-result announcements, reduced-motion preferences, responsive layouts and browser printing. Open a document before printing; the print stylesheet removes library chrome and formats the selected document for paper.

## Statistics

Document count and source-size totals are computed from the repository tree at runtime. Print capability and access mode are interface capabilities, not claims about hosting SLA.

## HTML is the published format

Every documentation source is published as an individual HTML page under `docs/html/`, preserving its relative folder path. For example, `docs/runbooks/EXAMPLE.md` becomes `docs/html/runbooks/EXAMPLE.html`. The generator also includes the repository-level README and recognized contributor/security guidance files. The original source files remain in place as editable canonical sources; they are not omitted or discarded.

Run the complete conversion locally with:

```bash
node scripts/generate-docs-html.mjs
```

The GitHub Actions workflow `.github/workflows/docs-html-publication.yml` runs the generator on documentation changes and commits the generated HTML publication to the feature branch. The library catalogue lists the generated HTML pages, not Markdown source files. Each page has a responsive layout, library navigation and a print action.
