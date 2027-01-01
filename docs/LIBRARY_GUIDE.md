# Public Documentation Library

The browser-based public documentation hub is available at [index.html](index.html).

## Publication allowlist

- Canonical public source guides live only under `docs/public/`.
- Generated public HTML lives only under `docs/html/public/`.
- The library lists only generated HTML pages under `docs/html/public/`.
- Repository-internal architecture notes, private runbooks, upstream mirrors, audit records and other material elsewhere under `docs/` are not selected or generated for the public site.
- The generator rejects restricted path segments (internal, private, confidential or restricted) anywhere inside the public source tree. It clears the previous generated output before validating, so a failed boundary check leaves no stale public HTML behind.
- Only the explicit public source collection is published. Root-level README, SECURITY and internal repository documents are not copied into the public HTML output.

## Library behavior

- Discovers the generated public HTML pages from the repository's Git tree.
- Organizes the public guides into virtual categories (implementation, architecture, operations, security, research, economics and delivery) without moving canonical source files.
- Opens the canonical Markdown source from `docs/public/` and provides a dedicated print layout.
- Uses a collapsible icon-rail sidebar on desktop and an off-canvas navigation drawer on mobile.
- Rewrites relative Markdown links to their generated `.html` counterparts.

## Source of truth and privacy

The public repository source code, tests, release artifacts and approved public release notes are authoritative. A public guide must distinguish verified, partial, planned and unverified behavior; it must not imply that a design proves implementation. Do not place credentials, customer data, internal incident details, exploitable security information or unreleased operational procedures in `docs/public/`.

The private/internal documentation collection belongs in separately access-controlled storage. This public library must never enumerate or link to that collection.

## Hosting

Serve the repository's `docs/` directory as a static site (or configure the hosting project's output/root directory to `docs`). Open `/index.html` from that directory. The catalogue uses the public GitHub repository tree API and raw file URLs, so the repository must remain publicly accessible for anonymous browsing. Hosting uptime depends on the selected hosting provider; 24/7 availability is a service objective, not a guarantee made by this static page.

## Accessibility and print

The interface supports keyboard focus, semantic navigation, live search-result announcements, reduced-motion preferences, responsive layouts and browser printing. Open a public document before printing; the print stylesheet removes library chrome and formats the selected document for paper.

## Security

The generated pages use DOMPurify 3.5.2 before rendering Markdown. The library's live reader also sanitizes loaded document markup with the same pinned runtime. Dependency updates must keep both the generated pages and the library shell on the patched version.

## Regeneration and tests

Run the generator locally:

```bash
node scripts/generate-docs-html.mjs
```

Run the publication-boundary regression tests:

```bash
node --test scripts/generate-docs-html.test.mjs
```

The GitHub Actions workflow runs the tests before generating HTML. It is scoped to public documentation inputs and the generator, not every internal documentation change.
