# AGENTS.md — Maintenance Rules for `www.controlarmcn.com`

Owner: **Sarah Song** (Export Manager, Zhejiang MingTu Auto Parts Co., Ltd.).  
Site: **https://www.controlarmcn.com/** · Public GitHub repo: `hhsarahday-jpg/controlarmcn-website` · Auto-deployed by **Cloudflare Workers Builds** on merge to `main`.

Every website change should follow one short, safe loop: **find → edit source → build → check → ship via PR → verify live**.

---

## 1. Repo Map

| What | Where | Notes |
| --- | --- | --- |
| Page generator | `scripts/build.py` (~5,100 lines) | Generates ALL static HTML, `sitemap.xml`, `llms.txt`, `_redirects`, `_headers`, `robots.txt`, and `styles.min.css`. **Never hand-edit generated `*.html`** — it is overwritten on the next build. |
| Long-form content | `scripts/phase4_content.py` (product-type pages, Chinese EV page, news articles, GEO guides), `scripts/phase5_content.py` (export countries, Why-MingTu table, testimonials/case studies, Spanish `/es/` content) | Imported by `scripts/build.py`. |
| Catalog PDF generator | `scripts/generate_catalog_pdf.py` | Regenerates `assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf` (zero prices). |
| SKU data (source of truth) | `data/catalog/<brand-slug>.json` (11 brand files: `mt, oe, item, desc, app, brand, slug, part_url, img, alt, w, h, imgs`), `data/catalog/summary.json` | `data/catalog/all-parts.json` and `assets/docs/MingTu-Online-Catalog-1837-SKUs.csv` are regenerated automatically. |
| Other data | `data/articles.json`, `data/images.json`, `data/images_meta.json` | Brand prose and verified image metadata/dimensions. |
| Front-end JS | `assets/js/main.js` (RFQ cart, FormSubmit AJAX, gated PDF, GA4/Zaraz events), `assets/js/catalog.js` | Edited directly (not generated). |
| Stylesheets | `assets/css/styles.css` → build outputs `assets/css/styles.min.css?v=<hash>` | Edit `styles.css` only. |
| SKU photos | `assets/images/skus/{audi,bmw,mercedes,tesla}/*.webp` | Verified factory WebP photography (currently 4 of 11 brands). |
| Generated outputs | `index.html`, `parts/**` (1,837 SKU pages), `oe-index/**` (30 pages), `products/**`, `guides/**`, `industry-news/**`, `es/**` (13 pages), `sitemap.xml`, `llms.txt`, `_redirects`, `_headers`, `robots.txt` | Must be committed — Cloudflare serves the repo root as-is. |

Quick text search across source files:
```bash
grep -n "TEXT" scripts/build.py scripts/phase4_content.py scripts/phase5_content.py assets/js/*.js
```

Key `scripts/build.py` entry points: `render_layout` (header, topbar, language switcher, footer, RFQ drawer, mobile sticky bar), `build_home`, `build_brand_page`, `build_part_page`, `build_contact`, `build_faqs`, `render_trust_strip`, `render_why_mingtu_table`, `render_testimonials_and_cases`, `render_gated_catalog_section`, `write_sitemaps`, `main`.

---

## 2. Standard Edit → Build → Check → Ship Loop

1. **Restate the request in one line** and list the source files to touch. If a fact is missing (a customer quote, an MT number, a new photo), ask Sarah **one** clear question — never invent data.
2. **Branch from an up-to-date `main`:** `git checkout main && git pull && git checkout -b <short-topic>` (direct pushes to `main` are protected; always ship via PR).
3. **Edit source files only** (`scripts/`, `data/`, `assets/`), never generated `*.html`.
   - **Fact changes** (warranty, SKU count, CNC count, phone, email, certifications): grep ALL of `scripts/*.py`, `data/*.json`, and `assets/js/*.js` for the old value, replace every match, regenerate the PDF if affected (`python3 scripts/generate_catalog_pdf.py`), and confirm `0` remaining hits across built pages.
4. **Build:** `python3 scripts/build.py` (skip rebuilding if the PR only touches documentation files like `README.md` or `AGENTS.md`, to avoid date-only sitemap churn).
5. **Check before committing:**
   - Run the site check script (zero price/currency leaks, no visible placeholders on newly edited pages, no outdated facts, both emails + WhatsApp present, sitemap parity).
   - Inspect `git status --short | wc -l` and `git diff --stat | tail -1` and confirm the scope matches the change.
   - If a diff contains **only** build date stamps (`lastmod`, `Updated:`, `dateModified`), discard with `git checkout .` and do not commit.
   - For any layout or CSS change, inspect the page in a browser at **375 px** (mobile) and **1280 px** (desktop) to confirm `0` console errors and `0` horizontal overflow.
6. **Ship:** Commit cleanly with a plain-English message, open a PR to `main`, merge, and confirm `Workers Builds: controlarmcn-website` completes with `success`. Bundle small related requests into one PR to avoid unnecessary full-site rebuild commits.
7. **Verify live** on `https://www.controlarmcn.com/` after Cloudflare finishes (~1 minute) and report back in plain English.

---

## 3. Hard Business Rules (Never Break)

- **Zero prices or confidential data in the repo:** This repository is **public**. Never commit FOB/USD or Chinese yuan unit prices, supplier costs, customer names/emails, or CRM/RFQ tracker data.
- **Always keep BOTH emails visible everywhere they appear:** `sarah@controlarmcn.com` (primary) **and** `sarah@zjmingtu.com`. Never delete either address.
- **Do not change RFQ/contact form delivery** (FormSubmit AJAX to `sarah@controlarmcn.com` with `_cc: sarah@zjmingtu.com`, honeypot spam guard, redirect to `/thank-you/`) unless Sarah explicitly requests it.
- **Do not replace or hardcode GA4 tags:** Google Analytics 4 is injected via **Cloudflare Zaraz**. Keep `window.MTTrack` event tracking intact (`rfq_submit`, `whatsapp_click`, `email_click`, `add_to_rfq`, `csv_download`, `catalog_search`).
- **No invented content:** Never fabricate testimonials, customer logos, case-study numbers, certificates, or MT part numbers. Do not publish placeholder text without Sarah's explicit instruction.
- **Preserve legacy URLs and redirects:** Keep all existing 301 rules in `_redirects`; add a 301 rule whenever a URL moves.
- **Scope boundary:** Never modify any external/unrelated site (e.g., `chezhou.com`).

---

## 4. Verified Company Fact Sheet (Use Exact Values Sitewide)

- **Company:** Zhejiang MingTu Auto Parts Co., Ltd. (MT) · Founded **2015**
- **Address:** No.655, Dongyi Rd., Nanbing Street, Ruian City, Zhejiang 325409, China · Map coordinates `27.683518, 120.681785`
- **Facility & Equipment:** **30,000 m²** integrated plant · **650T–3,000T** closed-die hot forging presses · **40+ sets** of 4-axis and 5-axis CNC machining centers (**±0.02 mm** tolerance) · in-house T6 heat treatment · 3-step Sa 2.5 sand-blasting & acid passivation (**720–1,000h+** ASTM B117 salt spray) · in-house 3D CMM & metallurgical/fatigue lab
- **Materials:** Certified **6061-T6**, **6082-T6**, and **7075** forged aluminum
- **Catalog:** **7,000+ SKUs** total · **2,563 SKUs** online across 12 automotive catalogs (including 726 SKUs for 10 Chinese car & EV brands: BYD, Chery, NIO, Xpeng, Geely, Dongfeng Aeolus, JAC, Changan, BAIC, Wuling)
- **Certifications:** **IATF 16949:2016** (NQA Cert `#0559540`, valid to **Dec 19, 2027**), **ISO 14001:2015**, **ISO 45001:2018**
- **Commercial Terms:** **24 months / 100,000 km** factory warranty · MOQ **1 carton** (stocked SKUs) / ODM **100 pcs** (control arms), **200 pcs** (tie rod ends, stabilizer links, bushings, ball joints) · 20–35 day first-article mold development · **FOB Ningbo / Shanghai / Guangzhou, CIF, DDP, EXW**
- **Global Export Footprint:** Exported to **35+ countries** (38 verified countries across Europe, North America, South America, Middle East, Asia, and Africa)
- **Domestic Heritage:** Substantial established business across China with agents in major cities nationwide (see About Us copy on `/` and `/about-us/`)
- **Contacts:**
  - Primary Email: `sarah@controlarmcn.com`
  - Secondary Email (always shown & CC'd): `sarah@zjmingtu.com`
  - WhatsApp: `+86-13587992001`
  - Telephone: `+86-577-66751198 / 66751197`
  - YouTube: `@forgedcontrolarm`
- **Note:** Keep the original YouTube video title caption `"3,000+ Control Arm Models Ready to Ship (Video)"` on Industry News untouched.

---

## 5. Plain-Language Reporting Format for Sarah

Keep replies short, plain English, and free of code jargon unless asked:

```text
✅ Done: <one sentence of what changed>
🔗 See it: <live URL(s)> (live about 1 minute after merge)
📄 Pages affected: <number> (<why>)
🛡️ Checks: no prices, both emails present, checks passed
❓ Need from you: <only if something is missing — one clear question>
```
