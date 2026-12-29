# www.controlarmcn.com — Zhejiang MingTu Auto Parts Co., Ltd.

Static, B2B SEO- and GEO-optimized manufacturer website for **Zhejiang MingTu Auto Parts Co., Ltd. (MT)** — an **IATF 16949:2016** certified forged aluminum control arm and suspension parts factory in Ruian, Zhejiang, China (founded 2015).

Automatically deployed from `main` via **Cloudflare Workers Builds** (serving the repository root as static assets with `_headers` and `_redirects`).

## Site Overview
- **1,921 indexable static HTML pages** (plus `/thank-you/` and custom `404.html`):
  - **1,837 dedicated SKU part pages** (`/parts/{brand}/{slug}/`) with OE cross-references, technical spec tables, related parts, and `Product` JSON-LD (zero public prices).
  - **30 No-JS OE Cross-Reference Index pages** (`/oe-index/` + `0–9` / `A–Z` buckets) covering 5,000+ OE numbers.
  - **11 Vehicle Brand Catalogs** (`Audi/VW/Porsche`, `BMW`, `Mercedes-Benz`, `Tesla`, `Land Rover & Jaguar`, `Volvo`, `Chevrolet/GM`, `Chrysler/Dodge/Jeep`, `Ford/Lincoln/Mazda`, `Japanese Cars`, `Hyundai/Kia`) with 215+ verified WebP factory SKU photos across Audi, BMW, Mercedes-Benz, and Tesla.
  - **5 Core Product-Type Landing Pages** (`/products/control-arms/`, `stabilizer-links/`, `ball-joints/`, `tie-rod-ends/`, `bushings/`) + **Chinese EV / NEV Suspension** (`/products/chinese-ev-suspension-parts/`).
  - **8 Individual Industry News & Trade Show Articles** (`/industry-news/{slug}/`) + **4 GEO Engineering & Sourcing Guides** (`/guides/{slug}/`).
  - **13 Spanish (`/es/`) Pages** with bidirectional `hreflang` (`en`, `es`, `x-default`) and an `EN | ES` language switcher.
- **Trust & Conversion Features:**
  - Homepage trust strip with clickable **IATF 16949:2016** (`NQA #0559540`, valid to Dec 19, 2027), **ISO 14001:2015**, and **ISO 45001:2018** certificate scans, verified **35+ export countries** across 6 regions, **24 months / 100,000 km** warranty, and Automechanika booth photography.
  - Interactive **RFQ Quote Cart** + sticky mobile **Get a Quote** bar delivering directly via FormSubmit AJAX to **`sarah@controlarmcn.com`** (CC: **`sarah@zjmingtu.com`**), alongside direct **WhatsApp (`+86-13587992001`)** and **Tel (`+86-577-66751198 / 66751197`)**.
  - Gated zero-price **2026 Master PDF Catalog** (`assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf`) and 1-click **1,837-SKU CSV Export** (`assets/docs/MingTu-Online-Catalog-1837-SKUs.csv`).
- **Technical SEO, GEO & Performance:**
  - Auto-generated `sitemap.xml` (1,921 URLs), `robots.txt`, AI search manifest `/llms.txt`, trailing-slash canonicals + 301 `_redirects`, security & caching `_headers`, minified CSS (`styles.min.css`), WebP images, and Cloudflare Zaraz GA4 event tracking.

## Project Structure
- `scripts/build.py` — Main static site generator (builds all HTML, `sitemap.xml`, `llms.txt`, CSV export, `styles.min.css`, `_redirects`, `_headers`, `robots.txt`).
- `scripts/phase4_content.py` & `scripts/phase5_content.py` — Structured long-form English & Spanish page content and verified regional export data.
- `scripts/generate_catalog_pdf.py` — Generates the zero-price Master PDF catalog via headless Chrome.
- `data/catalog/*.json` — Brand SKU datasets and `summary.json`.
- `assets/css/styles.css`, `assets/js/main.js`, `assets/js/catalog.js` — Unminified source styles and client-side RFQ/catalog logic.
- `AGENTS.md` — Maintainer workflow, hard business rules, and verified company fact sheet.

## Rebuilding After Source Edits
Always edit source files under `scripts/`, `data/`, or `assets/` (never hand-edit generated HTML), then rebuild:

```bash
python3 scripts/build.py
```

If updating catalog summary specs or warranty terms in the downloadable PDF, also regenerate the PDF before committing:

```bash
python3 scripts/generate_catalog_pdf.py
```

## Maintainer Rules
See [`AGENTS.md`](AGENTS.md) for the full repo map, branch/PR workflow, verified company fact sheet, and strict public-repo safety rules (zero prices or confidential data, keep both `sarah@controlarmcn.com` and `sarah@zjmingtu.com` everywhere).
