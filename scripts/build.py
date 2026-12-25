#!/usr/bin/env python3
"""
Static site generator for Zhejiang MingTu Auto Parts Co., Ltd. (www.controlarmcn.com)
Generates all static HTML pages, sitemap.xml, robots.txt, _redirects, and 404.html.
Run from repo root: python3 scripts/build.py
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://www.controlarmcn.com"
TODAY = date.today().isoformat()

with open(os.path.join(ROOT, "data", "images.json")) as f:
    IMG = json.load(f)
with open(os.path.join(ROOT, "data", "images_meta.json")) as f:
    IMG_META = json.load(f)
with open(os.path.join(ROOT, "data", "catalog", "summary.json")) as f:
    CATALOG_SUMMARY = json.load(f)
with open(os.path.join(ROOT, "data", "articles.json")) as f:
    ARTICLES = json.load(f)

TOTAL_SKUS = sum(x["count"] for x in CATALOG_SUMMARY)

def img_src(key):
    """Return WebP path for site images (PNG kept for favicon)."""
    m = IMG_META.get(key)
    if m:
        return f"/assets/images/{m['webp']}"
    return f"/assets/images/{IMG[key]}"

def img_og_src(key):
    """Return JPEG/PNG fallback path suitable for Open Graph & Twitter scrapers."""
    m = IMG_META.get(key)
    if m:
        return f"/assets/images/{m['og']}"
    return f"/assets/images/{IMG[key]}"

def img_tag(key, alt, *, cls="", lazy=True, fetch_high=False):
    m = IMG_META.get(key, {})
    w_attr = f' width="{int(m["w"])}"' if m.get("w") else ""
    h_attr = f' height="{int(m["h"])}"' if m.get("h") else ""
    cls_attr = f' class="{esc(cls)}"' if cls else ""
    load_attr = ' fetchpriority="high" decoding="async"' if fetch_high else (' loading="lazy" decoding="async"' if lazy else ' decoding="async"')
    return f'<img{cls_attr} src="{img_src(key)}" alt="{esc(alt)}"{w_attr}{h_attr}{load_attr} />'

def yt_facade(vid, title, thumb_key):
    """Lightweight privacy-enhanced YouTube click-to-play facade (zero third-party JS/cookies on initial paint)."""
    return (
        f'<div class="video-frame">'
        f'<button type="button" class="yt-facade" data-yt-id="{esc(vid)}" data-yt-title="{esc(title)}" aria-label="Play video: {esc(title)}">'
        f'{img_tag(thumb_key, title, cls="yt-facade-thumb", lazy=True)}'
        f'<span class="yt-play-btn" aria-hidden="true">'
        f'<svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg>'
        f'</span>'
        f'<span class="yt-play-label">Play Factory Video</span>'
        f'</button>'
        f'</div>'
    )

def make_breadcrumb_ld(crumbs):
    """Build Schema.org BreadcrumbList from list of (name, path) tuples."""
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": f"{SITE_URL}{path}",
            }
            for idx, (name, path) in enumerate(crumbs, 1)
        ],
    }

def minify_css(css_text):
    """Strip CSS comments and redundant whitespace while preserving calc() and quoted strings."""
    css_text = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    css_text = re.sub(r"\s+", " ", css_text)
    css_text = re.sub(r"\s*([{}:;,>~])\s*", r"\1", css_text)
    css_text = css_text.replace(";}", "}")
    return css_text.strip()

def build_minified_css():
    src_path = os.path.join(ROOT, "assets", "css", "styles.css")
    out_path = os.path.join(ROOT, "assets", "css", "styles.min.css")
    with open(src_path, encoding="utf-8") as fh:
        raw = fh.read()
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(minify_css(raw))

build_minified_css()

def asset_url(rel):
    """Return /assets/... URL with a content-hash query string so browsers and CDN fetch fresh files after each change."""
    with open(os.path.join(ROOT, rel.lstrip("/")), "rb") as fh:
        digest = hashlib.md5(fh.read()).hexdigest()[:10]
    return f"{rel}?v={digest}"

def esc(s):
    return html.escape(str(s or ""), quote=True)

BRAND_CARDS_META = {
    "audi-suspension-parts": {
        "models": "Audi A4, A6, A8, Q5, Q7, e-tron GT, Porsche Cayenne, VW Passat & Touareg",
        "photo": "products-1",
        "catalog_icon": "/assets/images/catalog-icons/audi-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/audi-control-arm-catalog.jpg",
        "catalog_icon_alt": "Audi, VW & Porsche Forged Aluminum Multi-Link Suspension Control Arm Kit (A4, A6, A8, Q5, Q7) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "bmw-suspension-parts": {
        "models": "BMW 1/2/3/4/5/6/7 Series (E46, F20, F30, G20, G70), M3/M4, X1, X3, X5, X6",
        "photo": "home-cap-1",
        "catalog_icon": "/assets/images/catalog-icons/bmw-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/bmw-control-arm-catalog.jpg",
        "catalog_icon_alt": "BMW Forged Aluminum Suspension Control Arm Series (3/5/7 Series, X3, X5, X6) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "chevrolet-suspension-parts": {
        "models": "Cruze, Malibu, Impala, Camaro, Silverado 1500/2500, Tahoe, Traverse, Buick & GMC",
        "photo": "home-cap-2",
    },
    "tesla-suspension-parts": {
        "models": "Tesla Model 3 (5YJ3), Model Y, Model S, Model X — Heavy-Duty EV Forged Arms",
        "photo": "products-2",
        "catalog_icon": "/assets/images/catalog-icons/tesla-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/tesla-control-arm-catalog.jpg",
        "catalog_icon_alt": "Tesla Model 3 & Model Y Heavy-Duty Forged Aluminum EV Front Control Arm Kit (Upper Wishbone & Lower Lateral Arms) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "chrysler-dodge-jeep": {
        "models": "Chrysler 300/300C, Dodge Challenger, Charger, Magnum, Jeep Grand Cherokee, RAM 1500",
        "photo": "home-cap-3",
    },
    "ford-lincoln-suspension-parts": {
        "models": "Ford F-150, Fusion, Mondeo, Focus, Explorer, Mustang, Edge, Lincoln MKZ & Navigator",
        "photo": "home-cap-4",
    },
    "mercedes-suspension-parts": {
        "models": "Mercedes-Benz C-Class, E-Class, S-Class (W220–W223), GLS, G63 AMG, Vito W447",
        "photo": "products-4",
        "catalog_icon": "/assets/images/catalog-icons/mercedes-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/mercedes-control-arm-catalog.jpg",
        "catalog_icon_alt": "Mercedes-Benz Forged Aluminum 8-Piece Multi-Link Suspension Control Arm Kit (C-Class, E-Class, S-Class W220-W223, GLS) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "japanese-car-suspension-parts": {
        "models": "Toyota, Honda, Nissan, Lexus, Infiniti, Subaru — Precision OEM-Fit Arms & Links",
        "photo": "products-3",
    },
    "hyundai-and-kia-suspension-parts": {
        "models": "Hyundai Sonata, Santa Fe, Tucson, Kia Sorento, Sportage, Genesis GV80/G80",
        "photo": "home-supplier-1",
    },
    "land-rover-jaguar-suspension-parts": {
        "models": "Range Rover, Range Rover Sport, Evoque, Velar, Discovery, Defender, Jaguar XE, XF, XJ, F-Pace, E-Pace",
        "photo": "products-1",
    },
    "volvo-suspension-parts": {
        "models": "Volvo S60, S80, S90/V90, V40, V70, XC40, XC60, XC70, XC90",
        "photo": "products-2",
    },
}

BRAND_SHORT = {
    "audi-suspension-parts": "audi",
    "bmw-suspension-parts": "bmw",
    "chevrolet-suspension-parts": "chevrolet",
    "tesla-suspension-parts": "tesla",
    "chrysler-dodge-jeep": "chrysler-dodge-jeep",
    "ford-lincoln-suspension-parts": "ford-lincoln",
    "mercedes-suspension-parts": "mercedes",
    "japanese-car-suspension-parts": "japanese",
    "hyundai-and-kia-suspension-parts": "hyundai-kia",
    "land-rover-jaguar-suspension-parts": "land-rover-jaguar",
    "volvo-suspension-parts": "volvo",
}

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")

def split_oes(oe_str):
    parts = [p.strip() for p in re.split(r"[/,;\n]+", str(oe_str or "")) if p.strip()]
    out = []
    for p in parts:
        tokens = p.split()
        if len(tokens) > 1 and all(len(t) >= 5 and re.match(r"^[A-Z0-9-]+$", t, re.I) for t in tokens):
            out.extend(tokens)
        else:
            out.append(p)
    seen = set()
    uniq = []
    for oe in out:
        k = oe.upper()
        if k not in seen:
            seen.add(k)
            uniq.append(oe)
    return uniq

def parse_position_and_side(desc):
    raw = str(desc or "").strip()
    side = "Standard Fit"
    if re.search(r"\bL/R\b", raw, re.I):
        side = "Left & Right (L/R)"
    elif re.search(r"\bLH\b", raw, re.I):
        side = "Left Hand (LH)"
    elif re.search(r"\bRH\b", raw, re.I):
        side = "Right Hand (RH)"
    pos = re.sub(r"\s*\b(L/R|LH|RH)\b\.?", "", raw, flags=re.I)
    pos = re.sub(r"\s*,\s*$", "", pos).strip()
    pos = re.sub(r" {2,}", " ", pos)
    return (pos or raw or "Chassis / Suspension"), side

def load_and_enrich_catalogs():
    """Assign deterministic collision-free /parts/{brand}/{slug}/ URLs to all 1,837 SKUs and persist to JSON."""
    by_slug = {}
    all_rows = []
    used_urls = set()

    for b in CATALOG_SUMMARY:
        cslug = b["slug"]
        bshort = BRAND_SHORT[cslug]
        cat_path = os.path.join(ROOT, "data", "catalog", f"{cslug}.json")
        with open(cat_path, encoding="utf-8") as cf:
            rows = json.load(cf)

        changed = False
        for idx, r in enumerate(rows):
            oes = split_oes(r.get("oe", ""))
            primary_oe = oes[0] if oes else f"sku-{idx + 1}"
            mt_clean = str(r.get("mt") or "").strip()
            base_slug = slugify(mt_clean) or slugify(primary_oe) or f"sku-{idx + 1}"
            url = f"/parts/{bshort}/{base_slug}/"
            if url in used_urls:
                alt_slug = f"{base_slug}-{slugify(primary_oe)}"
                url = f"/parts/{bshort}/{alt_slug}/"
                n = 2
                while url in used_urls:
                    url = f"/parts/{bshort}/{alt_slug}-{n}/"
                    n += 1
            used_urls.add(url)
            if r.get("part_url") != url:
                r["part_url"] = url
                changed = True
            all_rows.append(r)

        if changed:
            with open(cat_path, "w", encoding="utf-8") as cf:
                json.dump(rows, cf, ensure_ascii=False, indent=2)
                cf.write("\n")
        by_slug[cslug] = rows

    all_path = os.path.join(ROOT, "data", "catalog", "all-parts.json")
    new_all_json = json.dumps(all_rows, ensure_ascii=False, separators=(",", ":"))
    existing_all = open(all_path, encoding="utf-8").read() if os.path.exists(all_path) else ""
    if existing_all != new_all_json:
        with open(all_path, "w", encoding="utf-8") as af:
            af.write(new_all_json)

    return by_slug, all_rows

BRAND_CATALOGS, ALL_CATALOG_ROWS = load_and_enrich_catalogs()

def format_prose_block(raw_text, skip_first_lines=2):
    """Turn extracted plain-text engineering articles into clean semantic HTML."""
    if not raw_text:
        return ""
    lines = [l.strip() for l in raw_text.splitlines() if l.strip()]
    # Skip repeated title / Contact Now lines
    cleaned = []
    for i, l in enumerate(lines):
        if i < skip_first_lines and (l.lower() == "contact now" or len(l) < 42):
            continue
        cleaned.append(l)

    out = []
    first_heading_done = False
    idx = 0
    while idx < len(cleaned):
        # Detect embedded 4-column OE cross-reference table block (e.g. Tesla guide)
        if (
            idx + 3 < len(cleaned)
            and cleaned[idx] == "MT Number"
            and cleaned[idx + 1] == "OE Cross-Reference"
            and cleaned[idx + 2] == "Item Description"
            and cleaned[idx + 3] == "Vehicle Application"
        ):
            headers = cleaned[idx : idx + 4]
            idx += 4
            rows = []
            while idx + 3 < len(cleaned) and re.match(r"^MT[A-Z0-9-]+$", cleaned[idx]):
                rows.append(cleaned[idx : idx + 4])
                idx += 4
            thead_cells = "".join(f"<th>{esc(h)}</th>" for h in headers)
            tbody_rows = []
            for r in rows:
                tbody_rows.append(
                    f'<tr><td class="code-cell">{esc(r[0])}</td>'
                    f'<td class="oe-cell">{esc(r[1])}</td>'
                    f'<td>{esc(r[2])}</td>'
                    f'<td>{esc(r[3])}</td></tr>'
                )
            out.append(
                '<div class="table-wrap" style="margin:18px 0 26px;">'
                f'<table><thead><tr>{thead_cells}</tr></thead>'
                f'<tbody>{"".join(tbody_rows)}</tbody></table>'
                '</div>'
            )
            continue

        line = cleaned[idx]
        # Clean stray LaTeX or typos
        line = line.replace("$6061$-T6", "6061-T6").replace("$7075$", "7075")
        line = line.replace("6068-T6", "6061-T6 / 6082-T6")
        line = line.replace("Japaness", "Japanese").replace("Cherysler", "Chrysler")
        # Detect heading: short, no ending period, or starts with numbered section
        is_heading = (
            len(line) <= 115
            and not line.endswith(".")
            and not line.endswith("?")
            and not line.startswith("MTK")
            and (":" in line[:45] and len(line) < 95 or (":" not in line and len(line) < 92))
        )
        # Check label: body pattern (e.g. "Microscopic Precision: Our facility...")
        if ":" in line and len(line.split(":", 1)[0]) <= 42 and len(line) > 95:
            lead, rest = line.split(":", 1)
            out.append(f"<p><strong>{esc(lead.strip())}:</strong> {esc(rest.strip())}</p>")
        elif not first_heading_done and idx == 0:
            out.append(f"<h2>{esc(line)}</h2>")
            first_heading_done = True
        elif is_heading:
            tag = "h2" if not first_heading_done else "h3"
            out.append(f"<{tag}>{esc(line)}</{tag}>")
            first_heading_done = True
        else:
            out.append(f"<p>{esc(line)}</p>")
        idx += 1
    return "\n".join(out)

def render_layout(
    *,
    title,
    description,
    canonical_path,
    active_nav,
    body_html,
    extra_scripts="",
    json_ld=None,
    og_image=None,
    og_image_alt=None,
    og_image_dims=None,
    noindex=False,
    preload_image=None,
):
    canonical = f"{SITE_URL}{canonical_path}"
    og_img_url = f"{SITE_URL}{og_image}" if og_image else f"{SITE_URL}{img_og_src('hero-home')}"
    og_img_alt = og_image_alt or title
    og_dim_tags = ""
    if og_image_dims:
        og_dim_tags = (
            f'\n  <meta property="og:image:width" content="{int(og_image_dims[0])}" />'
            f'\n  <meta property="og:image:height" content="{int(og_image_dims[1])}" />'
        )
    robots_tag = '\n  <meta name="robots" content="noindex, follow" />' if noindex else ""
    preload_tag = (
        f'\n  <link rel="preload" as="image" href="{esc(preload_image)}" fetchpriority="high" />'
        if preload_image
        else ""
    )
    org_ld = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
        "alternateName": "MT Auto Parts",
        "url": SITE_URL,
        "logo": f"{SITE_URL}{img_og_src('logo')}",
        "foundingDate": "2015",
        "description": "IATF 16949:2016 certified forged aluminum control arm and automotive suspension parts manufacturer in Ruian, Zhejiang, China (30,000 m² facility, 650T–3,000T forging lines, 40+ sets of 4/5-axis CNC, 7,000+ SKUs).",
        "email": ["sarah@controlarmcn.com", "sarah@zjmingtu.com"],
        "telephone": "+86-577-66751198",
        "contactPoint": [
            {
                "@type": "ContactPoint",
                "contactType": "sales",
                "name": "Sarah Song — International Export Sales",
                "email": "sarah@controlarmcn.com",
                "telephone": "+86-135-8799-2001",
                "areaServed": "Worldwide",
                "availableLanguage": ["English", "Chinese"],
            },
            {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "name": "Zhejiang MingTu Factory Sales Desk",
                "email": "sarah@zjmingtu.com",
                "telephone": "+86-577-66751198",
                "areaServed": "Worldwide",
                "availableLanguage": ["English", "Chinese"],
            },
        ],
        "hasCredential": [
            {
                "@type": "EducationalOccupationalCredential",
                "name": "IATF 16949:2016 Quality Management System Certification",
                "credentialCategory": "certification",
                "identifier": "NQA #0559540",
                "validUntil": "2027-12-19",
                "recognizedBy": {"@type": "Organization", "name": "NQA"},
            },
            {
                "@type": "EducationalOccupationalCredential",
                "name": "ISO 14001 Environmental Management System",
                "credentialCategory": "certification",
            },
            {
                "@type": "EducationalOccupationalCredential",
                "name": "ISO 45001:2018 Occupational Health and Safety Management",
                "credentialCategory": "certification",
            },
        ],
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "No.655, Dongyi Rd., Nanbing Street, Ruian City",
            "addressLocality": "Ruian",
            "addressRegion": "Zhejiang",
            "postalCode": "325409",
            "addressCountry": "CN",
        },
        "location": {
            "@type": "Place",
            "name": "Zhejiang MingTu Auto Parts Co., Ltd. Factory (浙江名途汽车配件有限公司)",
            "hasMap": "https://www.google.com/maps/search/?api=1&query=27.683518,120.681785",
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": 27.683518,
                "longitude": 120.681785,
            },
            "address": {
                "@type": "PostalAddress",
                "streetAddress": "No.655, Dongyi Rd., Nanbing Street, Ruian City",
                "addressLocality": "Ruian",
                "addressRegion": "Zhejiang",
                "postalCode": "325409",
                "addressCountry": "CN",
            },
        },
        "sameAs": [
            "https://www.youtube.com/@forgedcontrolarm",
            "https://www.facebook.com/profile.php?id=61586717186320",
        ],
    }
    ld_scripts = [f'<script type="application/ld+json">{json.dumps(org_ld, ensure_ascii=False)}</script>']
    if json_ld:
        ld_list = json_ld if isinstance(json_ld, list) else [json_ld]
        for ld_item in ld_list:
            if ld_item:
                ld_scripts.append(f'<script type="application/ld+json">{json.dumps(ld_item, ensure_ascii=False)}</script>')

    brand_dd_links = "\n".join(
        f'<a href="/products/{b["slug"]}/"><span>{esc(b["brand"])}</span><span class="dd-count">{b["count"]}</span></a>'
        for b in CATALOG_SUMMARY
    )
    mobile_brand_links = "\n".join(
        f'<a class="mobile-sub" href="/products/{b["slug"]}/">{esc(b["brand"])} ({b["count"]})</a>'
        for b in CATALOG_SUMMARY
    )

    def nav_cls(key):
        return "nav-link active" if active_nav == key else "nav-link"

    fonts_href = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Montserrat:wght@600;700;800&display=swap"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />{robots_tag}
  <link rel="canonical" href="{esc(canonical)}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical)}" />
  <meta property="og:image" content="{esc(og_img_url)}" />{og_dim_tags}
  <meta property="og:image:alt" content="{esc(og_img_alt)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <meta name="twitter:image" content="{esc(og_img_url)}" />
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/png" href="{img_src('favicon')}" />
  <link rel="apple-touch-icon" href="{img_src('favicon')}" />{preload_tag}
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preload" as="style" href="{fonts_href}" onload="this.onload=null;this.rel='stylesheet'" />
  <noscript><link rel="stylesheet" href="{fonts_href}" /></noscript>
  <link rel="stylesheet" href="{asset_url('/assets/css/styles.min.css')}" />
  {''.join(ld_scripts)}
</head>
<body>
  <a class="skip-link" href="#main-content">Skip to main content</a>
  <div class="topbar">
    <div class="container topbar-inner">
      <div class="topbar-left">
        <span class="topbar-cert"><strong>IATF 16949:2016</strong> Forged Control Arm Factory</span>
        <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a>
        <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a>
        <a href="https://wa.me/8613587992001" target="_blank" rel="noopener">WA: +86-13587992001</a>
      </div>
      <div class="topbar-right">
        <a href="tel:+8657766751198">Tel: +86-577-66751198</a>
        <a class="topbar-icon-link" href="https://www.youtube.com/@forgedcontrolarm" target="_blank" rel="noopener" aria-label="YouTube" title="YouTube"><svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.5 12 3.5 12 3.5s-7.5 0-9.4.6A3 3 0 0 0 .5 6.2 31.4 31.4 0 0 0 0 12a31.4 31.4 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.6 9.4.6 9.4.6s7.5 0 9.4-.6a3 3 0 0 0 2.1-2.1A31.4 31.4 0 0 0 24 12a31.4 31.4 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6-6.3 3.6z"/></svg></a>
        <a class="topbar-icon-link" href="https://www.facebook.com/profile.php?id=61586717186320" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook"><svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M22 12a10 10 0 1 0-11.6 9.9v-7h-2.3V12h2.3V9.8c0-2.3 1.4-3.6 3.5-3.6 1 0 2 .2 2 .2v2.2h-1.1c-1.1 0-1.5.7-1.5 1.4V12h2.5l-.4 2.9h-2.1v7A10 10 0 0 0 22 12z"/></svg></a>
      </div>
    </div>
  </div>

  <header class="site-header">
    <div class="container header-inner">
      <a class="brand-link" href="/" aria-label="Zhejiang MingTu Auto Parts Home">
        <span class="brand-logo-wrap">
          <img src="{img_src('logo')}" alt="Zhejiang MingTu Auto Parts MT Logo" width="32" height="23" decoding="async" />
        </span>
        <span class="brand-text">
          <span class="brand-name">Zhejiang MingTu (MT)</span>
          <span class="brand-sub">Forged Control Arm Manufacturer</span>
        </span>
      </a>

      <nav class="main-nav" aria-label="Primary Navigation">
        <div class="nav-item">
          <a class="{nav_cls('home')}" href="/about-us/">About Us</a>
        </div>
        <div class="nav-item">
          <a class="{nav_cls('factory')}" href="/visit-mt-factory/">
            Visit MT Factory
            <svg class="nav-chevron" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.5L6 8l3.5-3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </a>
          <div class="nav-dropdown">
            <a href="/visit-mt-factory/">Factory Overview</a>
            <a href="/visit-mt-factory/manufacturing-process/">Manufacturing Process</a>
            <a href="/visit-mt-factory/quality-gate/">Quality Gate &amp; Lab</a>
          </div>
        </div>
        <div class="nav-item">
          <a class="{nav_cls('products')}" href="/products/">
            Products
            <svg class="nav-chevron" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.5L6 8l3.5-3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </a>
          <div class="nav-dropdown wide">
            <a href="/products/" style="grid-column:1/-1; font-weight:700; color:var(--brand);">All {TOTAL_SKUS:,} Online SKUs (Global Search)</a>
            {brand_dd_links}
          </div>
        </div>
        <div class="nav-item">
          <a class="{nav_cls('faqs')}" href="/faqs/">FAQs</a>
        </div>
        <div class="nav-item">
          <a class="{nav_cls('news')}" href="/industry-news/">
            Industry News
            <svg class="nav-chevron" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.5L6 8l3.5-3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </a>
          <div class="nav-dropdown">
            <a href="/industry-news/">All News &amp; Videos</a>
            <a href="/industry-news/mt-events/">MT Events &amp; Trade Shows</a>
            <a href="/industry-news/blog/">Engineering Blog</a>
          </div>
        </div>
      </nav>

      <div class="header-actions">
        <button type="button" class="quote-btn" data-open-quote aria-label="Open RFQ Quote List">
          RFQ List <span class="quote-count" data-quote-count>0</span>
        </button>
        <a class="btn btn-primary btn-sm" href="/contact-us-now/">Contact Us</a>
        <button type="button" id="mobile-menu-toggle" class="mobile-menu-btn" aria-expanded="false" aria-label="Toggle Menu">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        </button>
      </div>
    </div>

    <div id="mobile-nav" class="mobile-nav" aria-label="Mobile Navigation">
      <a href="/">Home</a>
      <a href="/about-us/">About Us</a>
      <a href="/visit-mt-factory/">Visit MT Factory</a>
      <a class="mobile-sub" href="/visit-mt-factory/manufacturing-process/">Manufacturing Process</a>
      <a class="mobile-sub" href="/visit-mt-factory/quality-gate/">Quality Gate &amp; Lab</a>
      <a href="/products/">Products ({TOTAL_SKUS:,} Searchable SKUs)</a>
      {mobile_brand_links}
      <a href="/faqs/">FAQs</a>
      <a href="/industry-news/">Industry News</a>
      <a class="mobile-sub" href="/industry-news/mt-events/">MT Events</a>
      <a class="mobile-sub" href="/industry-news/blog/">Engineering Blog</a>
      <a href="/contact-us-now/">Contact Us / Request Quote</a>
    </div>
  </header>

  <main id="main-content">
    {body_html}
  </main>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <div style="display:flex; align-items:center; gap:12px; margin-bottom:16px;">
            <span class="brand-logo-wrap">
              <img src="{img_src('logo')}" alt="MT Logo" width="30" height="22" loading="lazy" decoding="async" />
            </span>
            <div>
              <div style="font-family:var(--font-display); font-weight:800; color:#FFF; font-size:15.5px;">Zhejiang MingTu Auto Parts Co., Ltd.</div>
              <div style="font-size:12.5px; color:rgba(255,255,255,0.72);">IATF 16949:2016 Certified Manufacturer</div>
            </div>
          </div>
          <p style="font-size:14px; color:rgba(255,255,255,0.78); max-width:340px;">
            Specializing in 7,000+ SKUs of precision forged aluminum control arms, stabilizer links, ball joints, tie rod ends, and bushings for global Tier-1 and aftermarket brands since 2015.
          </p>
        </div>

        <div>
          <div class="footer-heading">Product Lines</div>
          <ul class="footer-links">
            <li><a href="/products/">All Suspension &amp; Steering Parts</a></li>
            <li><a href="/oe-index/">OE Number Index (0&ndash;9 &amp; A&ndash;Z)</a></li>
            <li><a href="/products/audi-suspension-parts/">Audi / VW / Porsche</a></li>
            <li><a href="/products/bmw-suspension-parts/">BMW Suspension Parts</a></li>
            <li><a href="/products/mercedes-suspension-parts/">Mercedes-Benz Parts</a></li>
            <li><a href="/products/tesla-suspension-parts/">Tesla EV Control Arms</a></li>
            <li><a href="/products/japanese-car-suspension-parts/">Japanese Cars (Toyota/Honda/Nissan)</a></li>
            <li><a href="/products/land-rover-jaguar-suspension-parts/">Land Rover &amp; Jaguar Parts</a></li>
            <li><a href="/products/volvo-suspension-parts/">Volvo Suspension Parts</a></li>
          </ul>
        </div>

        <div>
          <div class="footer-heading">Company</div>
          <ul class="footer-links">
            <li><a href="/about-us/">About MingTu</a></li>
            <li><a href="/visit-mt-factory/manufacturing-process/">Manufacturing Process</a></li>
            <li><a href="/visit-mt-factory/quality-gate/">Quality Gate &amp; Lab</a></li>
            <li><a href="/faqs/">Technical &amp; Export FAQs</a></li>
            <li><a href="/industry-news/">Industry News &amp; Events</a></li>
            <li><a href="/contact-us-now/">Request a Quote (RFQ)</a></li>
          </ul>
        </div>

        <div>
          <div class="footer-heading">Direct Factory Contact</div>
          <ul class="footer-links">
            <li>No.655, Dongyi Rd., Nanbing Street, Ruian City, Zhejiang, China</li>
            <li><a href="tel:+8657766751198">Tel: +86-577-66751198 / 66751197</a></li>
            <li><a href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp: +86-13587992001</a></li>
            <li>Email: <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a></li>
            <li>Alt Email: <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a></li>
            <li style="display:flex; gap:14px; margin-top:6px;">
              <a href="https://www.youtube.com/@forgedcontrolarm" target="_blank" rel="noopener" style="color:#FF8A54; font-weight:600;">YouTube</a>
              <a href="https://www.facebook.com/profile.php?id=61586717186320" target="_blank" rel="noopener" style="color:#FF8A54; font-weight:600;">Facebook</a>
            </li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <div>&copy; 2025&ndash;2026 Zhejiang MingTu Auto Parts Co., Ltd. All Rights Reserved.</div>
        <div>Export Terms: FOB Ningbo / Shanghai / Guangzhou &bull; CIF &bull; DDP &bull; EXW</div>
      </div>
    </div>
  </footer>

  <!-- RFQ Quote Cart Drawer -->
  <div id="quote-drawer-backdrop" class="drawer-backdrop"></div>
  <aside id="quote-drawer" class="quote-drawer" aria-label="RFQ Quote List">
    <div class="drawer-header">
      <div>
        <h3 style="margin:0; font-size:17px;">Your RFQ Quote List</h3>
        <div style="font-size:12px; color:var(--ink-500);">To: sarah@controlarmcn.com (CC: sarah@zjmingtu.com)</div>
      </div>
      <button type="button" id="quote-drawer-close" class="quote-remove" aria-label="Close drawer">&times;</button>
    </div>
    <div id="quote-drawer-items" class="drawer-body"></div>
    <div class="drawer-footer">
      <form id="drawer-rfq-form" class="drawer-rfq-form">
        <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;" aria-hidden="true" />
        <div class="drawer-form-row">
          <input id="drawer-name" type="text" class="input drawer-input" required placeholder="Your Name *" aria-label="Your Name" />
          <input id="drawer-email" type="email" class="input drawer-input" required placeholder="Business Email *" aria-label="Business Email" />
        </div>
        <div class="drawer-form-row">
          <input id="drawer-company" type="text" class="input drawer-input" placeholder="Company / Country" aria-label="Company or Country" />
          <input id="drawer-phone" type="tel" class="input drawer-input" placeholder="WhatsApp / Phone" aria-label="WhatsApp or Phone" />
        </div>
        <div id="drawer-rfq-status" class="rfq-status" role="status" aria-live="polite"></div>
        <button type="submit" id="drawer-email-rfq" class="btn btn-primary" style="width:100%;">Send RFQ via Email</button>
      </form>
      <div class="drawer-secondary-actions">
        <a id="drawer-wa-rfq" class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener" style="flex:1;">WhatsApp</a>
        <a href="/contact-us-now/" class="btn btn-outline btn-sm">Full Form</a>
        <button type="button" id="quote-drawer-clear" class="btn btn-outline btn-sm">Clear</button>
      </div>
    </div>
  </aside>

  <script src="{asset_url('/assets/js/main.js')}" defer></script>
  {extra_scripts}
</body>
</html>
"""

def count_brand_photos(slug):
    cat_path = os.path.join(ROOT, "data", "catalog", f"{slug}.json")
    if not os.path.exists(cat_path):
        return 0
    with open(cat_path, encoding="utf-8") as cf:
        return sum(1 for r in json.load(cf) if r.get("img"))

def render_brand_cards_grid():
    cards = []
    for b in CATALOG_SUMMARY:
        slug = b["slug"]
        meta = BRAND_CARDS_META[slug]
        icon_url = meta.get("catalog_icon")
        grid_icon_url = icon_url
        if icon_url and icon_url.endswith(".webp"):
            cand = icon_url[:-5] + "-thumb.webp"
            if os.path.exists(os.path.join(ROOT, cand.lstrip("/"))):
                grid_icon_url = cand
        icon_alt = meta.get("catalog_icon_alt") or f"{b['brand']} Forged Suspension Parts Catalog"
        photo_count = count_brand_photos(slug)
        icon_html = (
            f'<div class="brand-card-icon"><img src="{asset_url(grid_icon_url)}" alt="{esc(icon_alt)}" loading="lazy" decoding="async" width="144" height="108" /></div>'
            if grid_icon_url
            else ""
        )
        photo_badge = (
            f'<span class="photo-count-badge">{photo_count} Real Photos</span>'
            if photo_count > 0
            else ""
        )
        card_cls = "brand-card has-icon" if icon_url else "brand-card"
        cards.append(f"""
        <a class="{card_cls}" href="/products/{slug}/">
          <div class="brand-card-body-row">
            <div class="brand-card-info">
              <div class="brand-card-top">
                <h3 style="margin:0; font-size:17px;">{esc(b['brand'])}</h3>
                <span class="sku-badge">{b['count']} SKUs</span>
              </div>
              <p>{esc(meta['models'])}</p>
            </div>
            {icon_html}
          </div>
          <div class="brand-card-footer">
            <span class="brand-card-cta">Browse Catalog &amp; OE Numbers &rarr;</span>
            {photo_badge}
          </div>
        </a>
        """)
    return '<div class="grid-3">' + "".join(cards) + "</div>"

def render_catalog_widget(src_json, brand_label, is_global=False):
    brand_filter_html = (
        '<select id="catalog-brand-filter" class="select" aria-label="Filter by vehicle brand"><option value="">All Vehicle Brands</option></select>'
        if is_global
        else ""
    )
    brand_th = "<th>Brand</th>" if is_global else ""
    versioned_src = asset_url(src_json)
    return f"""
    <div id="mt-catalog-app" data-src="{esc(versioned_src)}" data-brand="{esc(brand_label)}" data-global="{'true' if is_global else 'false'}">
      <div class="catalog-toolbar">
        <div class="catalog-search-group">
          <input id="catalog-search" type="search" class="input catalog-search-input" placeholder="Search OE / MT No. or model..." aria-label="Search part catalog" />
          {brand_filter_html}
          <select id="catalog-type-filter" class="select" aria-label="Filter by part type">
            <option value="">All Part Types</option>
          </select>
          <label id="catalog-photo-only-wrap" class="photo-filter-toggle" style="display:none;">
            <input id="catalog-photo-only" type="checkbox" />
            <span data-photo-count>Real Photos</span>
          </label>
        </div>
        <div class="catalog-meta">
          <span id="catalog-count">Loading catalog...</span>
          <select id="catalog-page-size" class="select" aria-label="Rows per page" style="padding:7px 10px; font-size:13px;">
            <option value="25" selected>25 / page</option>
            <option value="50">50 / page</option>
            <option value="100">100 / page</option>
          </select>
          <button type="button" id="catalog-export-csv" class="btn btn-outline btn-sm">Export CSV</button>
          <a href="/oe-index/" class="btn btn-outline btn-sm">A&ndash;Z OE Index</a>
        </div>
      </div>

      <noscript>
        <div class="rfq-status show info" style="margin-bottom:16px;">
          JavaScript is disabled. Browse all <strong>5,086 OE cross-reference numbers</strong> and dedicated part specification pages without JavaScript in our <a href="/oe-index/"><strong>0&ndash;9 &amp; A&ndash;Z OE Number Index &rarr;</strong></a>
        </div>
      </noscript>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Photo</th>
              <th>MT No.</th>
              <th>OE Reference No.</th>
              {brand_th}
              <th>Part Name</th>
              <th>Position / Description</th>
              <th>Vehicle Application</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody id="catalog-tbody">
            <tr><td colspan="{8 if is_global else 7}" style="text-align:center; padding:32px;">Loading suspension parts catalog...</td></tr>
          </tbody>
        </table>
      </div>

      <div class="catalog-pagination">
        <div id="catalog-page-info" style="font-size:13.5px; color:var(--ink-500);"></div>
        <div style="display:flex; gap:8px;">
          <button type="button" id="catalog-prev" class="btn btn-outline btn-sm">&larr; Previous</button>
          <button type="button" id="catalog-next" class="btn btn-outline btn-sm">Next &rarr;</button>
        </div>
      </div>
    </div>
    """

def write_page(rel_path, html_str):
    full = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(html_str)

# ==========================================================================
# 1. HOME PAGE (/)
# ==========================================================================
def build_home(canonical_path="/"):
    website_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
        "url": SITE_URL,
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{SITE_URL}/products/?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }
    crumbs = [("Home", "/")] if canonical_path == "/" else [("Home", "/"), ("About Us", "/about-us/")]
    home_ld = [website_ld, make_breadcrumb_ld(crumbs)]
    body = f"""
    <section class="hero">
      {img_tag('hero-home', 'Forged aluminum suspension control arms, ball joints, tie rods and stabilizer links manufactured by Zhejiang MingTu', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container hero-content">
        <span class="hero-kicker">IATF 16949:2016 Certified Factory &bull; Ruian, Zhejiang, China</span>
        <h1>Precision Forged Aluminum Control Arms Manufacturer</h1>
        <p class="hero-lead">
          Supplying Tier-1 OEM and global aftermarket brands with 7,000+ SKUs covering control arms, stabilizer links, ball joints, tie rod ends, and bushings. 650T&ndash;3,000T forging lines, &plusmn;0.02mm 5-axis CNC machining, and full in-house metallurgical testing.
        </p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="/products/">Search {TOTAL_SKUS:,} SKUs Listed Online</a>
          <a class="btn btn-outline-light" href="/visit-mt-factory/">Tour Our Factory</a>
          <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp Direct</a>
        </div>
        <form id="hero-oe-search-form" class="hero-search" role="search">
          <input id="hero-oe-search-input" type="search" placeholder="Search OE / MT No. or vehicle" aria-label="Search OE part number" />
          <button type="submit" class="btn btn-primary">Search Catalog</button>
        </form>
        <div class="hero-search-hint">
          Popular lookups:
          <button type="button" data-sample-q="1044321-00-F">1044321-00-F (Tesla)</button>
          <button type="button" data-sample-q="31126777851">31126777851 (BMW E46)</button>
          <button type="button" data-sample-q="8E0407505A">8E0407505A (Audi A4)</button>
          <button type="button" data-sample-q="2023302607">2023302607 (Mercedes)</button>
        </div>
      </div>
    </section>

    <section class="spec-strip" aria-label="Key Factory Specifications">
      <div class="container">
        <div class="spec-grid">
          <div class="spec-item">
            <div class="spec-val">30,000<span> m&sup2;</span></div>
            <div class="spec-label">Modern Forging &amp; CNC Facility</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">7,000<span>+</span></div>
            <div class="spec-label">SKUs Across 5 Product Lines</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">650T&ndash;3,000<span>T</span></div>
            <div class="spec-label">High-Tonnage Forging Presses</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">&plusmn;0.02<span>mm</span></div>
            <div class="spec-label">4-Axis &amp; 5-Axis CNC Tolerance</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">1,000<span>h+</span></div>
            <div class="spec-label">ASTM B117 Salt-Spray Resistance</div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="grid-2" style="align-items:center;">
          <div>
            <span class="section-eyebrow">About Zhejiang MingTu Auto Parts Co., Ltd.</span>
            <h2>An Engineering Powerhouse Built for Global Suspension Supply</h2>
            <p>
              Founded in 2015 in Ruian, Zhejiang, China, <strong>Zhejiang MingTu Auto Parts Co., Ltd. (MT)</strong> specializes exclusively in high-performance forged aluminum control arms, stabilizer links, ball joints, tie rod ends, and bushings—with 7,000+ SKUs serving the global automotive aftermarket and OEM sectors.
            </p>
            <p>
              Our 30,000 m&sup2; facility integrates 650T&ndash;3,000T precision forging presses, over 40 sets of 4-axis and 5-axis CNC machining centers, in-house T6 heat treatment, and a full metallurgical lab operating strictly under <strong>IATF 16949:2016</strong>.
            </p>
            <p>
              We also run a <strong>Closed-Loop Aluminum Recycling</strong> program recovering 100% of our CNC aluminum scrap for a cleaner, more cost-efficient supply chain.
            </p>
            <div style="display:flex; gap:12px; flex-wrap:wrap; margin-top:20px;">
              <a class="btn btn-primary" href="/visit-mt-factory/">Visit Our Factory</a>
              <a class="btn btn-outline" href="/visit-mt-factory/quality-gate/">Inspect Our Quality Gate</a>
            </div>
          </div>
          <div>
            {yt_facade('Rp1GB4Ok1mE', 'Zhejiang MingTu Auto Parts Factory Tour', 'home-factory-1')}
            <div style="margin-top:12px; font-size:13px; color:var(--ink-500);">
              Inside Zhejiang MingTu: Forging lines, 5-axis CNC machining centers, and in-house quality lab.
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Global Vehicle Coverage</span>
            <h2>Browse by Vehicle Platform ({TOTAL_SKUS:,} Listed Online)</h2>
          </div>
          <a class="btn btn-outline" href="/products/">View Full Searchable Catalog &rarr;</a>
        </div>
        {render_brand_cards_grid()}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Core Manufacturing Capabilities</span>
          <h2>End-to-End In-House Production Control</h2>
          <p>From billet spectroscopy and FEA die simulation to T6 heat treatment and 3D CMM verification, every safety-critical step happens inside our own plant.</p>
        </div>
        <div class="grid-4">
          <div class="step-card">
            <span class="step-num">01 / FORGING</span>
            <h3>High-Tonnage Forging Lines</h3>
            <p style="font-size:14.5px;">650T to 3,000T precision presses align aluminum grain flow along the arm contour for vastly higher fatigue strength than cast parts.</p>
          </div>
          <div class="step-card">
            <span class="step-num">02 / TOOLING &amp; FEA</span>
            <h3>In-House Tooling &amp; Design</h3>
            <p style="font-size:14.5px;">CAD/CAM and Finite Element Analysis (FEA) simulate metal flow and optimize structural strength before cutting steel dies.</p>
          </div>
          <div class="step-card">
            <span class="step-num">03 / CNC HUB</span>
            <h3>Precision CNC Machining</h3>
            <p style="font-size:14.5px;">40+ sets of 4-axis and 5-axis CNC machining centers hold ball joint seats and bushing bores to &plusmn;0.02mm accuracy.</p>
          </div>
          <div class="step-card">
            <span class="step-num">04 / HEAT TREATMENT</span>
            <h3>In-House T6 Heat Treatment</h3>
            <p style="font-size:14.5px;">Controlled solution and aging cycles deliver Tensile Strength &ge; 290 MPa and Yield Strength &ge; 240 MPa across 6061-T6, 6082-T6, and 7075 alloys.</p>
          </div>
        </div>

        <div class="photo-grid" style="margin-top:32px;">
          <div class="photo-tile">{img_tag('home-factory-1', 'Forged control arm factory in China')}</div>
          <div class="photo-tile">{img_tag('home-quality-1', 'Quality control inspection for forged aluminum control arms')}</div>
          <div class="photo-tile">{img_tag('home-supplier-1', 'Forged control arm supplier production line')}</div>
          <div class="photo-tile">{img_tag('home-cert-1', 'IATF 16949 certified automotive control arm supplier')}</div>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="grid-2" style="align-items:center;">
          <div>
            <span class="section-eyebrow">Quality Is Not an Option — It Is Our Foundation</span>
            <h2>MT Quality Commitment</h2>
            <p>We source only certified <strong>6061-T6, 6082-T6, and 7075</strong> aluminum alloys with full batch traceability. Every production lot passes four rigorous verification gates:</p>
            <ul style="padding-left:20px; color:var(--ink-700); line-height:1.85; margin-bottom:24px;">
              <li><strong>Spectrometer Analysis:</strong> Chemical composition check on incoming alloy ingots.</li>
              <li><strong>Ultrasonic Flaw Detection:</strong> Internal crack and void screening before forging.</li>
              <li><strong>Fatigue &amp; Tensile Testing:</strong> Million-cycle load simulation and yield strength verification.</li>
              <li><strong>3D CMM Inspection:</strong> Hexagon / Zeiss dimensional check against OEM blueprints.</li>
            </ul>
            <a class="btn btn-secondary" href="/visit-mt-factory/quality-gate/">Explore Quality Gate &amp; Lab Equipment</a>
          </div>
          <div class="grid-2" style="gap:16px;">
            <div class="card"><div class="card-body"><h3>Direct Factory Access</h3><p style="font-size:14px; margin:0;">No trading company middlemen. Factory-direct pricing and direct engineering communication.</p></div></div>
            <div class="card"><div class="card-body"><h3>Custom ODM / OEM R&amp;D</h3><p style="font-size:14px; margin:0;">Develop new forged control arms from your samples or 3D drawings in just 30&ndash;45 days.</p></div></div>
            <div class="card"><div class="card-body"><h3>24-Month Warranty</h3><p style="font-size:14px; margin:0;">24-month or 60,000 km quality warranty against manufacturing defects with PPAP support.</p></div></div>
            <div class="card"><div class="card-body"><h3>Global Export Logistics</h3><p style="font-size:14px; margin:0;">Experienced with FOB, CIF, DDP, and EXW shipments via Ningbo, Shanghai, and Guangzhou.</p></div></div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="cta-band">
          <div>
            <span class="section-eyebrow" style="color:#FF8A54;">Upgrade Your Suspension Supply Chain</span>
            <h2>Source Direct From Zhejiang MingTu Today</h2>
            <p>Send us your OE part list, vehicle models, or sample drawings to receive factory-direct FOB pricing and current stock availability within 24 hours.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/contact-us-now/">Request a Factory Quote</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">Chat on WhatsApp</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Forged Aluminum Control Arms Manufacturer China | Zhejiang MingTu Auto Parts (MT)",
        description="IATF 16949 control arm manufacturer in China. 7,000+ SKUs of control arms, stabilizer links, ball joints, tie rod ends & bushings. Factory-direct pricing.",
        canonical_path=canonical_path,
        active_nav="home",
        body_html=body,
        json_ld=home_ld,
        preload_image=img_src("hero-home"),
    )

# ==========================================================================
# 2. MANUFACTURING PROCESS (/visit-mt-factory & /visit-mt-factory/manufacturing-process)
# ==========================================================================
def build_manufacturing_page(canonical_path, page_title, crumb_label):
    steps = [
        ("01", "Material Selection & Inspection",
         "We source certified 6061-T6, 6082-T6, and 7075 aluminum alloy ingots with full mill traceability.",
         "Every incoming batch undergoes Spectrometer Analysis to verify exact chemical composition before production begins.",
         "proc-1"),
        ("02", "Custom Tooling & Die Design",
         "Our engineering team uses CAD/CAM and Finite Element Analysis (FEA) to engineer custom forging dies.",
         "Metal-flow simulation eliminates cold shuts, stress risers, and weak zones before the first die is machined.",
         "proc-2"),
        ("03", "Precision Heating & Forging",
         "Aluminum billets are heated to a tightly controlled plastic state (400°C–480°C) and formed on 650T–3,000T presses.",
         "Continuous forged grain flow follows the exact geometry of the control arm, delivering far superior fatigue strength over cast or stamped parts.",
         "proc-3"),
        ("04", "In-House T6 Heat Treatment",
         "Forged blanks undergo solution heat treatment and artificial aging (T6) inside our controlled furnaces.",
         "Stabilizes molecular grain structure to achieve Tensile Strength ≥ 290 MPa and Yield Strength ≥ 240 MPa.",
         "proc-5"),
        ("05", "Precision 4-Axis & 5-Axis CNC Machining",
         "Post-forging parts move to 40+ multi-axis CNC machining centers to finish ball joint tapers, bushing bores, and mounting faces.",
         "Critical tolerances are held within ±0.02mm to guarantee 1:1 OEM chassis fitment.",
         "proc-6"),
        ("06", "Surface Finishing & Anti-Corrosion Coating",
         "Parts are precision-deburred and finished with Sand Blasting, Vibratory Finishing, Acid Passivation, Anodizing (Type II/III), or Electrophoretic Coating.",
         "Delivers up to 1,000+ hours of ASTM B117 salt-spray resistance against road salt and harsh winter climates.",
         "proc-7"),
    ]
    step_cards = []
    for num, stitle, action, edge, photo in steps:
        step_cards.append(f"""
        <article class="card">
          <div class="card-media">{img_tag(photo, f'{stitle} at Zhejiang MingTu')}</div>
          <div class="card-body">
            <span class="step-num">STAGE {num}</span>
            <h3 style="margin-top:4px;">{esc(stitle)}</h3>
            <p style="font-size:14.5px;"><strong>Process:</strong> {esc(action)}</p>
            <p style="font-size:14px; color:var(--ink-500); margin-bottom:0;"><strong>Technical Edge:</strong> {esc(edge)}</p>
          </div>
        </article>
        """)

    crumbs = (
        [("Home", "/"), ("Visit MT Factory", "/visit-mt-factory/")]
        if crumb_label == "Visit MT Factory"
        else [("Home", "/"), ("Visit MT Factory", "/visit-mt-factory/"), (crumb_label, canonical_path)]
    )
    body = f"""
    <section class="page-banner">
      {img_tag('proc-4', 'Zhejiang MingTu Forging & CNC Plant', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/visit-mt-factory/">Visit MT Factory</a>
          {'' if crumb_label == 'Visit MT Factory' else f'<span>/</span><span>{esc(crumb_label)}</span>'}
        </nav>
        <h1>Our Manufacturing Process: Precision Forging Journey</h1>
        <p>Inside Zhejiang MingTu's 30,000 m&sup2; IATF 16949 facility—how we transform certified aluminum billets into safety-critical OEM-grade suspension components.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">6-Stage Vertical Integration</span>
            <h2>From Certified Billet to Ready-to-Ship Control Arm</h2>
          </div>
          <div style="display:flex; gap:10px; flex-wrap:wrap;">
            <a class="btn btn-outline" href="/visit-mt-factory/quality-gate/">View Quality Gate &amp; Lab &rarr;</a>
            <a class="btn btn-primary" href="/contact-us-now/">Schedule a Factory Audit</a>
          </div>
        </div>
        <div class="grid-3">
          {''.join(step_cards)}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Inside the Plant</span>
          <h2>Forging, Machining &amp; Surface Finishing Gallery</h2>
        </div>
        <div class="photo-grid">
          <div class="photo-tile">{img_tag('proc-4', 'Aluminum forging press line in Zhejiang China')}</div>
          <div class="photo-tile">{img_tag('proc-8', 'Forged control arm anti-corrosion surface treatment')}</div>
          <div class="photo-tile">{img_tag('home-factory-1', 'CNC machining center for control arms')}</div>
          <div class="photo-tile">{img_tag('home-supplier-1', 'Finished forged suspension arms ready for export')}</div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=f"{page_title} | Zhejiang MingTu Auto Parts",
        description="Explore Zhejiang MingTu's 6-stage forged aluminum control arm manufacturing process: spectroscopy, FEA tooling, 650T–3000T forging, T6 heat treatment, 5-axis CNC & surface coating.",
        canonical_path=canonical_path,
        active_nav="factory",
        body_html=body,
        json_ld=make_breadcrumb_ld(crumbs),
        preload_image=img_src("proc-4"),
    )

# ==========================================================================
# 3. QUALITY GATE (/visit-mt-factory/quality-gate/)
# ==========================================================================
def build_quality_gate():
    body = f"""
    <section class="page-banner">
      {img_tag('qual-1', 'Zhejiang MingTu Quality Testing Laboratory', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/visit-mt-factory/">Visit MT Factory</a><span>/</span>
          <span>Quality Gate</span>
        </nav>
        <h1>Quality Gate: Total "Zero-Defect" Management</h1>
        <p>Built on IATF 16949:2016 standards—every control arm, stabilizer link, ball joint, tie rod end, and bushing leaves our factory verified for metallurgical purity, dimensional precision, and structural endurance.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">4-Stage Quality Inspection</span>
          <h2>Safety-Critical Verification at Every Production Stage</h2>
        </div>
        <div class="grid-2">
          <div class="step-card">
            <span class="step-num">STAGE 01 / INCOMING MATERIAL</span>
            <h3>Raw Material Verification</h3>
            <p style="font-size:14.5px;"><strong>Spectrometer Analysis:</strong> Every batch of 6061-T6, 6082-T6, or 7075 aluminum alloy is tested to guarantee exact chemical composition.</p>
            <p style="font-size:14.5px; margin-bottom:0;"><strong>Ultrasonic Flaw Scanning:</strong> Raw billets are scanned for internal voids or micro-cracks before entering the forging press.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STAGE 02 / THERMAL &amp; HARDNESS</span>
            <h3>Forging &amp; T6 Heat Treatment Control</h3>
            <p style="font-size:14.5px;"><strong>Infrared Thermal Monitoring:</strong> Ensures billets are forged inside the optimal plastic window for continuous grain flow.</p>
            <p style="font-size:14.5px; margin-bottom:0;"><strong>Hardness Testing:</strong> Post-T6 Brinell and Rockwell hardness testing verifies target mechanical strength on every batch.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STAGE 03 / GEOMETRY</span>
            <h3>Dimensional Accuracy (1:1 OEM Fit)</h3>
            <p style="font-size:14.5px;"><strong>3D CMM Inspection:</strong> Coordinate Measuring Machines check parts across our 7,000+ SKU range directly against OEM blueprints.</p>
            <p style="font-size:14.5px; margin-bottom:0;"><strong>&plusmn;0.02mm Tolerance &amp; Go/No-Go Gauging:</strong> Bushing bores, ball joint seats, and 100% of threaded holes are checked with precision gauges.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STAGE 04 / ENDURANCE</span>
            <h3>Environmental &amp; Stress Testing</h3>
            <p style="font-size:14.5px;"><strong>Million-Cycle Fatigue Testing:</strong> Samples undergo high-load cyclic testing simulating years of heavy real-world driving.</p>
            <p style="font-size:14.5px; margin-bottom:0;"><strong>1,000+ Hour Salt Spray (ASTM B117):</strong> Verifies anodizing, passivation, and electrophoretic finishes against rust and peeling.</p>
          </div>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">In-House Metrology &amp; Testing Lab</span>
          <h2>Our Quality Lab Equipment</h2>
        </div>
        <div class="table-wrap" style="margin-bottom:32px;">
          <table>
            <thead>
              <tr>
                <th>Equipment</th>
                <th>System / Grade</th>
                <th>Verification Scope</th>
              </tr>
            </thead>
            <tbody>
              <tr><td class="code-cell">CMM (3D Scanner)</td><td>Hexagon / Zeiss</td><td>High-precision 3D dimensional verification against OEM CAD</td></tr>
              <tr><td class="code-cell">Optical Spectrometer</td><td>Oxford / Shimadzu</td><td>Incoming aluminum alloy chemical composition analysis</td></tr>
              <tr><td class="code-cell">Fatigue Tester</td><td>MTS / Custom Rig</td><td>High-load suspension durability &amp; life-cycle simulation</td></tr>
              <tr><td class="code-cell">Salt Spray Chamber</td><td>ASTM B117 Standard</td><td>720&ndash;1,000+ hour corrosion resistance testing</td></tr>
              <tr><td class="code-cell">Universal Tensile Tester</td><td>High-Load Hydraulic</td><td>Tensile (&ge;290 MPa) &amp; yield strength (&ge;240 MPa) verification</td></tr>
            </tbody>
          </table>
        </div>

        <div class="photo-grid">
          <div class="photo-tile">{img_tag('qual-2', 'Forged control arm inspection lab China')}</div>
          <div class="photo-tile">{img_tag('qual-3', 'Dimensional quality inspection of forged control arm')}</div>
          <div class="photo-tile">{img_tag('qual-4', 'Control arm factory quality testing equipment')}</div>
          <div class="photo-tile">{img_tag('qual-5', 'IATF 16949 suspension lab testing')}</div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="cta-band">
          <div>
            <h2>Need PPAP Level 3 or Material Certificates?</h2>
            <p>Request sample test reports, IATF 16949 certification copies, or sample arms for your own laboratory verification.</p>
          </div>
          <a class="btn btn-primary" href="/contact-us-now/">Request Quality Dossier</a>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Quality Gate & IATF 16949 Testing Lab | Zhejiang MingTu Auto Parts",
        description="How MingTu tests its 7,000+ SKUs of control arms, stabilizer links, ball joints, tie rod ends & bushings: CMM, spectrometer, fatigue & salt-spray testing.",
        canonical_path="/visit-mt-factory/quality-gate/",
        active_nav="factory",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Visit MT Factory", "/visit-mt-factory/"), ("Quality Gate", "/visit-mt-factory/quality-gate/")]),
        preload_image=img_src("qual-1"),
    )

# ==========================================================================
# 4. PRODUCTS OVERVIEW (/products/)
# ==========================================================================
def build_products_index():
    body = f"""
    <section class="page-banner">
      {img_tag('products-1', 'MT Forged Aluminum Control Arm Macro', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span><span>Products</span>
        </nav>
        <h1>Suspension Control Arm &amp; Chassis Catalog</h1>
        <p>One-stop global supply: 7,000+ SKUs covering control arms, stabilizer links, ball joints, tie rod ends, and bushings. Search all {TOTAL_SKUS:,} online SKUs below by OE number, MT code, or vehicle.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Browse by Vehicle Brand</span>
          <h2>{len(CATALOG_SUMMARY)} Major Automotive Platforms</h2>
        </div>
        {render_brand_cards_grid()}
      </div>
    </section>

    <section class="section section-alt" id="global-search">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Live OE Cross-Reference Search</span>
            <h2>Search All {TOTAL_SKUS:,} Online SKUs</h2>
            <p style="margin:0;">Click <strong>+ Quote</strong> on any part to add it to your instant RFQ list, or export your filtered results to CSV.</p>
          </div>
          <a class="btn btn-primary" href="/contact-us-now/">Request Full 7,000+ SKU Excel Catalog</a>
        </div>
        {render_catalog_widget("/data/catalog/all-parts.json", "All Brands", is_global=True)}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Custom ODM &amp; OEM Engineering</span>
          <h2>Beyond the Catalog: 4-Step New Model Development</h2>
          <p>Can't find a specific part number? Our R&amp;D team develops new forged aluminum control arms from physical samples, 3D CAD drawings, or OEM specifications in <strong>30&ndash;45 days</strong>.</p>
        </div>
        <div class="grid-4">
          <div class="step-card">
            <span class="step-num">STEP 01</span>
            <h3>Reverse Engineering &amp; 3D Scanning</h3>
            <p style="font-size:14px; margin:0;">High-accuracy optical 3D scanning of your physical sample or direct import of your STEP/IGES files.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STEP 02</span>
            <h3>Design Optimization &amp; FEA</h3>
            <p style="font-size:14px; margin:0;">Finite Element Analysis validates stress loads, EV weight requirements, and die flow prior to tooling.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STEP 03</span>
            <h3>Rapid Tooling &amp; Prototyping</h3>
            <p style="font-size:14px; margin:0;">In-house die manufacturing delivers first-article samples in 20&ndash;35 days with low tooling barriers.</p>
          </div>
          <div class="step-card">
            <span class="step-num">STEP 04</span>
            <h3>Mass Production &amp; PPAP</h3>
            <p style="font-size:14px; margin:0;">Full PPAP Level 3 documentation, NDA / IP protection, laser branding, and custom retail packaging.</p>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Suspension & Steering Parts Catalog (7,000+ SKUs) | MingTu",
        description=f"7,000+ SKUs of control arms, stabilizer links, ball joints, tie rod ends & bushings. Search {TOTAL_SKUS:,} OE cross-references online for Audi, BMW & more.",
        canonical_path="/products/",
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Products", "/products/")]),
        preload_image=img_src("products-1"),
    )

# ==========================================================================
# 5. BRAND SUBPAGES (one per brand in summary.json)
# ==========================================================================
def build_brand_page(b):
    slug = b["slug"]
    brand = b["brand"]
    title = b["title"]
    count = b["count"]
    meta = BRAND_CARDS_META[slug]
    article_raw = ARTICLES["brands"].get(slug, "")
    article_html = format_prose_block(article_raw)

    pills = "\n".join(
        f'<a class="brand-pill {"active" if x["slug"] == slug else ""}" href="/products/{x["slug"]}/">{esc(x["brand"])} ({x["count"]})</a>'
        for x in CATALOG_SUMMARY
    )

    article_section = ""
    if article_html:
        article_section = f"""
        <section class="section section-alt">
          <div class="container">
            <div class="prose">
              <span class="section-eyebrow">Engineering &amp; Sourcing Guide</span>
              {article_html}
            </div>
          </div>
        </section>
        """
    else:
        article_section = f"""
        <section class="section section-alt">
          <div class="container">
            <div class="prose">
              <span class="section-eyebrow">OEM-Grade Replacement Coverage</span>
              <h2>Precision Forged &amp; Stamped Suspension Solutions for {esc(brand)}</h2>
              <p>As part of our 7,000+ SKU catalog, Zhejiang MingTu manufactures OEM-spec control arms, stabilizer links, ball joints, tie rod ends, and bushings covering major {esc(brand)} passenger cars, SUVs, and commercial platforms. Every unit is built under our IATF 16949 quality system with &plusmn;0.02mm CNC accuracy and 24-month / 60,000 km warranty coverage.</p>
              <p>Stocked SKUs are available with low MOQ starting from <strong>1 full carton</strong>, while custom private-label branding and new mold development take just 30&ndash;45 days.</p>
            </div>
          </div>
        </section>
        """

    # Load brand catalog rows to generate crawlable static SEO SKU gallery + Product JSON-LD when verified photos exist
    brand_rows = []
    cat_path = os.path.join(ROOT, "data", "catalog", f"{slug}.json")
    if os.path.exists(cat_path):
        with open(cat_path, encoding="utf-8") as cf:
            brand_rows = json.load(cf)
    photo_rows = [r for r in brand_rows if r.get("img")]

    seo_gallery_section = ""
    brand_json_ld = None
    if photo_rows:
        cards_html = []
        ld_items = []
        for idx, r in enumerate(photo_rows, 1):
            oe_primary = re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
            w_attr = f' width="{int(r["w"])}"' if r.get("w") else ""
            h_attr = f' height="{int(r["h"])}"' if r.get("h") else ""
            part_url = r.get("part_url") or f"/products/{slug}/?q={r['mt']}"
            cards_html.append(
                f"""<figure class="sku-seo-card" data-seo-mt="{esc(r['mt'])}">
                  <div class="sku-seo-img-wrap">
                    <img src="{esc(r['img'])}" alt="{esc(r.get('alt') or r['mt'])}"{w_attr}{h_attr} loading="lazy" decoding="async" />
                  </div>
                  <figcaption class="sku-seo-cap">
                    <span class="sku-seo-mt">{esc(r['mt'])} &middot; {esc(r['item'])}</span>
                    <span class="sku-seo-oe">OE: {esc(oe_primary)}</span>
                    <span class="sku-seo-app">{esc(r['app'])}</span>
                    <a class="sku-seo-link" href="{esc(part_url)}">View Full Specs &rarr;</a>
                  </figcaption>
                </figure>"""
            )
            ld_items.append(
                {
                    "@type": "ListItem",
                    "position": idx,
                    "item": {
                        "@type": "Product",
                        "name": f"{r['mt']} {r['item']} ({r['desc']}) for {r['app']}",
                        "sku": r["mt"],
                        "mpn": oe_primary or r["mt"],
                        "url": f"{SITE_URL}{part_url}",
                        "material": "Forged 6061-T6 / 6082-T6 Aluminum Alloy",
                        "description": r.get("alt") or f"{r['item']} {r['desc']} — OE {r['oe']}",
                        "image": f"{SITE_URL}{r['img']}",
                        "brand": {"@type": "Brand", "name": "MingTu"},
                        "manufacturer": {"@type": "Organization", "name": "Zhejiang MingTu Auto Parts Co., Ltd."},
                        "additionalProperty": [
                            {"@type": "PropertyValue", "name": "Quality Standard", "value": "IATF 16949:2016"},
                            {"@type": "PropertyValue", "name": "CNC Machining Tolerance", "value": "±0.02mm"},
                            {"@type": "PropertyValue", "name": "Warranty", "value": "24 Months / 60,000 km"},
                            {"@type": "PropertyValue", "name": "Minimum Order Quantity", "value": "1 Full Carton (Stocked)"},
                        ],
                    },
                }
            )

        seo_gallery_section = f"""
        <section class="section section-alt" id="factory-sku-photos">
          <div class="container">
            <span class="section-eyebrow">Verified Factory Product Photography</span>
            <h2>Real {esc(brand)} SKU Photos ({len(photo_rows)} Photographed SKUs)</h2>
            <p>Actual forged aluminum control arms, bushings, and suspension components shot directly at Zhejiang MingTu&rsquo;s Ruian factory. Click any SKU photo to inspect high-resolution views and add directly to your RFQ quote list.</p>
            <div class="sku-seo-gallery">
              {''.join(cards_html)}
            </div>
          </div>
        </section>
        """
        brand_json_ld = {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": f"{title} — Verified Factory SKU Photos",
            "numberOfItems": len(ld_items),
            "itemListElement": ld_items,
        }

    # GEO-optimized Quick-Facts & Citation-Ready Sourcing Summary + Brand FAQPage
    top_oe_samples = ", ".join(
        re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
        for r in (photo_rows or brand_rows)[:5]
        if r.get("oe")
    )
    geo_facts_section = f"""
    <section class="section" id="sourcing-specs">
      <div class="container">
        <div class="geo-facts-card">
          <span class="section-eyebrow">Factory Technical &amp; B2B Sourcing Specifications</span>
          <h2>{esc(brand)} Forged Control Arms — Quick Facts for Importers &amp; Distributors</h2>
          <p class="geo-facts-lead">
            <strong>Zhejiang MingTu Auto Parts Co., Ltd. (MT)</strong> is a direct <strong>IATF 16949:2016</strong> certified forged aluminum suspension manufacturer in Ruian, Zhejiang, China (founded 2015), supplying <strong>{count} verified {esc(brand)} SKUs</strong> online{f' ({len(photo_rows)} with verified factory photos)' if photo_rows else ''} within a 7,000+ SKU aftermarket and OEM catalog.
          </p>
          <dl class="geo-facts-grid">
            <div class="geo-fact-item">
              <dt>Vehicle Platforms Covered</dt>
              <dd>{esc(meta['models'])}</dd>
            </div>
            <div class="geo-fact-item">
              <dt>Alloy &amp; Forging Process</dt>
              <dd>6061-T6, 6082-T6 &amp; 7075 aluminum forged on 650T&ndash;3,000T presses with in-house T6 heat treatment</dd>
            </div>
            <div class="geo-fact-item">
              <dt>Precision &amp; Corrosion Lab</dt>
              <dd>&plusmn;0.02mm 4-axis &amp; 5-axis CNC tolerance, 3D CMM verified, 1,000h+ ASTM B117 salt-spray tested</dd>
            </div>
            <div class="geo-fact-item">
              <dt>Certifications &amp; Facility</dt>
              <dd>IATF 16949:2016 (NQA #0559540, valid to Dec 19, 2027), ISO 14001 &amp; ISO 45001 &bull; 30,000 m&sup2; integrated plant</dd>
            </div>
            <div class="geo-fact-item">
              <dt>MOQ, Warranty &amp; Branding</dt>
              <dd>MOQ 1 full carton (stocked SKUs) / 200 pcs (ODM) &bull; 24-month / 60,000 km warranty &bull; Laser private label</dd>
            </div>
            <div class="geo-fact-item">
              <dt>Global Export &amp; Sample OE Ref</dt>
              <dd>DDP, FOB, CIF &amp; EXW shipping to USA, Germany, Mexico, UAE &amp; worldwide{f' &bull; Sample OE: {esc(top_oe_samples)}' if top_oe_samples else ''}</dd>
            </div>
          </dl>
        </div>
      </div>
    </section>
    """

    brand_faqs = [
        (
            f"Which {brand} models are covered by Zhejiang MingTu's control arm catalog?",
            f"Zhejiang MingTu supplies {count} verified online {brand} SKUs covering {meta['models']} (including control arms, bushings, stabilizer links, ball joints, and tie rod ends), with {len(photo_rows)} SKUs featuring real factory WebP photos and full OE cross-reference numbers."
            if photo_rows
            else f"Zhejiang MingTu supplies {count} verified online {brand} SKUs covering {meta['models']} (control arms, stabilizer links, ball joints, tie rod ends, and bushings) with full OE cross-reference numbers.",
        ),
        (
            f"What is the MOQ and warranty for wholesale {brand} forged control arms?",
            f"For stocked {brand} SKUs, Minimum Order Quantity (MOQ) is just 1 full carton so importers and distributors can run low-risk trial orders. For custom ODM or new production runs, MOQ is 200 pieces per model. Every part carries a 24-month or 60,000 km warranty against manufacturing defects.",
        ),
        (
            f"Are MingTu {brand} control arms compatible with OEM bushings and ball joints?",
            "Yes. Every forged aluminum control arm is CNC-machined to ±0.02mm on 4-axis and 5-axis centers for 1:1 OEM fitment with original bushings and ball joints, and is supplied pre-assembled with OE-spec or heavy-duty bushings on request.",
        ),
        (
            f"Do you offer DDP shipping and private labeling for {brand} suspension parts?",
            "Yes. Zhejiang MingTu supports DDP (door-to-door), FOB, CIF, and EXW shipping terms with full export and Certificate of Origin documentation to the USA, Germany, Europe, Mexico, UAE, and global markets. Private-label laser etching, custom retail boxes, and barcode labels are available.",
        ),
    ]
    faq_items_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(brand_faqs)
    )
    brand_faq_section = f"""
    <section class="section section-alt" id="brand-faqs">
      <div class="container" style="max-width:960px;">
        <span class="section-eyebrow">Wholesale Sourcing FAQs</span>
        <h2>Frequently Asked Questions — {esc(brand)} Control Arms</h2>
        <div class="accordion-list">
          {faq_items_html}
        </div>
      </div>
    </section>
    """

    breadcrumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Products", "item": f"{SITE_URL}/products/"},
            {"@type": "ListItem", "position": 3, "name": title, "item": f"{SITE_URL}/products/{slug}/"},
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in brand_faqs
        ],
    }
    page_json_ld = [breadcrumb_ld, faq_ld]
    if brand_json_ld:
        page_json_ld.append(brand_json_ld)

    photo_count_note = f" &bull; <strong>{len(photo_rows)} with real factory photos</strong>" if photo_rows else ""
    icon_url = meta.get("catalog_icon")
    og_icon = meta.get("catalog_icon_og")
    icon_alt = meta.get("catalog_icon_alt") or f"{title} Forged Control Arm Series"
    if icon_url:
        collection_ld = {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": f"{title} ({count} Verified SKUs)",
            "url": f"{SITE_URL}/products/{slug}/",
            "description": f"{title}: {count} OE-matched SKUs covering {meta['models']}.",
            "primaryImageOfPage": {
                "@type": "ImageObject",
                "url": f"{SITE_URL}{icon_url}",
                "contentUrl": f"{SITE_URL}{og_icon or icon_url}",
                "width": 1200,
                "height": 900,
                "caption": icon_alt,
                "creditText": "Zhejiang MingTu Auto Parts Co., Ltd.",
                "creator": {"@type": "Organization", "name": "Zhejiang MingTu Auto Parts Co., Ltd."},
            },
        }
        page_json_ld.append(collection_ld)
    jump_photos_btn = (
        f'<div class="banner-actions"><a class="btn btn-primary btn-sm" href="#factory-sku-photos">Browse {len(photo_rows)} Real Factory Photos &darr;</a></div>'
        if photo_rows
        else ""
    )
    banner_icon_html = (
        f"""<button type="button" class="banner-icon-card" data-lightbox-static="{esc(asset_url(icon_url))}" data-lightbox-title="{esc(title)}" data-lightbox-caption="{esc(icon_alt)}" aria-label="Zoom {esc(title)} product showcase">
              <img src="{esc(asset_url(icon_url))}" alt="{esc(icon_alt)}" width="360" height="270" fetchpriority="high" decoding="async" />
              <span class="banner-icon-caption">Factory Showcase &bull; Click to Zoom</span>
            </button>"""
        if icon_url
        else ""
    )
    banner_inner_cls = "container page-banner-inner page-banner-split" if icon_url else "container page-banner-inner"
    body = f"""
    <section class="page-banner">
      {img_tag('hero-home', title, cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="{banner_inner_cls}">
        <div class="page-banner-copy">
          <nav class="breadcrumbs" aria-label="Breadcrumb">
            <a href="/">Home</a><span>/</span>
            <a href="/products/">Products</a><span>/</span>
            <span>{esc(brand)}</span>
          </nav>
          <h1>{esc(title)}</h1>
          <p>{esc(meta['models'])} &mdash; <strong>{count} verified SKUs</strong>{photo_count_note} listed below with OE cross-reference numbers.</p>
          {jump_photos_btn}
        </div>
        {banner_icon_html}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills" aria-label="Switch vehicle brand">
          {pills}
        </div>
        {render_catalog_widget(f"/data/catalog/{slug}.json", brand, is_global=False)}
      </div>
    </section>

    {seo_gallery_section}

    {geo_facts_section}

    {article_section}

    {brand_faq_section}

    <section class="section">
      <div class="container">
        <div class="cta-band">
          <div>
            <h2>Need Pricing for {esc(brand)} Suspension Parts?</h2>
            <p>Add parts using the <strong>+ Quote</strong> buttons above, or send your OE list directly to Sarah Song for a 24-hour factory-direct quotation.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/contact-us-now/">Request a Quote</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=f"{title} ({count} SKUs) | Zhejiang MingTu Auto Parts",
        description=f"{title}: {count} OE-matched SKUs{f' ({len(photo_rows)} with real factory WebP photos)' if photo_rows else ''} from our 7,000+ IATF 16949 range of forged aluminum control arms, links, ball joints & bushings. MOQ 1 carton, 24-mo warranty, DDP/FOB.",
        canonical_path=f"/products/{slug}/",
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=page_json_ld,
        og_image=og_icon,
        og_image_alt=icon_alt if og_icon else None,
        og_image_dims=(1200, 900) if og_icon else None,
        preload_image=asset_url(icon_url) if icon_url else img_src("hero-home"),
    )

# ==========================================================================
# 6. FAQS (/faqs/)
# ==========================================================================
def build_faqs():
    faq_groups = [
        ("Technical & Product Questions", [
            ("What grades of aluminum do you use for your control arms?",
             "We use certified 6061-T6, 6082-T6, and 7075 aluminum alloys. These aerospace- and automotive-grade alloys deliver the optimal strength-to-weight ratio, fatigue life, and corrosion resistance for modern passenger and electric vehicle suspension systems."),
            ("Why is a forged aluminum control arm better than a cast or stamped steel one?",
             "Forging 6061-T6, 6082-T6, or 7075 aluminum under 650T–3,000T presses compresses the metal into a continuous directional grain flow that follows the arm's contour. Compared to cast aluminum or stamped steel, forged control arms offer significantly higher fatigue resistance, lower unsprung weight, and greater impact toughness."),
            ("What quality certifications does your factory hold?",
             "Zhejiang MingTu Auto Parts Co., Ltd. is certified to IATF 16949:2016 (NQA Cert #0559540, valid to Dec 19, 2027) and operates every production stage—from raw ingot spectroscopy to 3D CMM inspection—strictly under this automotive quality management standard."),
            ("Are your control arms compatible with original (OEM) bushings and ball joints?",
             "Yes. Every arm is CNC-machined to ±0.02mm for 1:1 fitment with OEM bushings and ball joints. We can also supply complete assemblies pre-fitted with OE-spec rubber bushings, heavy-duty fleet bushings, or polyurethane/spherical bearings on request."),
        ]),
        ("Customization & R&D (ODM / OEM)", [
            ("Can you develop a new control arm model based on a sample or 3D drawing?",
             "Yes. Our dedicated engineering and R&D team uses optical 3D scanning, CAD/CAM, and Finite Element Analysis (FEA) to reverse-engineer physical samples or manufacture directly from your 3D CAD drawings."),
            ("How long does it take to develop a new mold for a custom project?",
             "Typically 20–35 days from engineering design approval to first-article sample delivery, and 30–45 days end-to-end for full ODM/OEM development."),
            ("Do you offer private labeling and custom branding on parts?",
             "Yes. We can laser-etch or forge-stamp your brand logo and part numbers directly onto the aluminum arm and supply fully customized retail boxes, barcode labels, and export cartons."),
        ]),
        ("Ordering & Business Terms", [
            ("What is your Minimum Order Quantity (MOQ)?",
             "We maintain warehouse stock across our 7,000+ SKUs covering control arms, stabilizer links, ball joints, tie rod ends, and bushings. For stocked models, MOQ is just 1 full carton. For new production runs or custom-developed models, MOQ is 200 pieces per model."),
            ("Do you provide samples for quality testing?",
             "Yes, we encourage physical and laboratory sample testing prior to bulk orders. Sample fees can be credited back against your mass-production order."),
            ("What is the standard lead time for a bulk order?",
             "Standard lead time is 7–45 days depending on whether models are pulled from ready stock or scheduled for a dedicated forging run and your total order volume."),
            ("What is your product warranty policy?",
             "We provide a 24-month or 60,000 km warranty against manufacturing defects."),
        ]),
        ("Logistics & International Export", [
            ("Which shipping and Incoterms do you support?",
             "We support FOB, CIF, DDP, and EXW shipping terms, exporting regularly through major Chinese ports including Ningbo, Shanghai, and Guangzhou to North America, Europe, Latin America, and Southeast Asia."),
            ("How are products packaged for long-distance ocean freight?",
             "Each control arm is wrapped in protective foam/poly sleeves, packed in individual inner boxes, loaded into reinforced master cartons, and palletized with moisture-resistant shrink wrap to prevent transit damage."),
            ("Do you provide full export and customs clearance documentation?",
             "Yes. We supply Commercial Invoices, Packing Lists, Bills of Lading, Certificates of Origin (CO), and preferential Form E / Form F certificates whenever required."),
        ]),
    ]

    ld_entities = []
    sections_html = []
    for gname, qas in faq_groups:
        items_html = []
        for idx, (q, a) in enumerate(qas):
            ld_entities.append({
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            })
            open_attr = " open" if idx == 0 and gname == faq_groups[0][0] else ""
            items_html.append(f"""
            <details class="accordion-item"{open_attr}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>
            """)
        sections_html.append(f"""
        <div style="margin-bottom:40px;">
          <h2 style="margin-bottom:18px; font-size:1.45rem;">{esc(gname)}</h2>
          <div class="accordion-list">{''.join(items_html)}</div>
        </div>
        """)

    faq_ld = [
        make_breadcrumb_ld([("Home", "/"), ("FAQs", "/faqs/")]),
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": ld_entities},
    ]

    body = f"""
    <section class="page-banner">
      {img_tag('hero-home', 'Forged control arms FAQ', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>FAQs</span></nav>
        <h1>Frequently Asked Questions</h1>
        <p>Everything B2B importers, distributors, and OEM engineers ask about our forged aluminum alloys, IATF 16949 quality controls, MOQ, custom tooling, and global shipping.</p>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:920px;">
        {''.join(sections_html)}
        <div class="cta-band" style="margin-top:48px;">
          <div>
            <h2>Still Have a Technical or Sourcing Question?</h2>
            <p>Our international sales and engineering team responds within 24 hours.</p>
          </div>
          <a class="btn btn-primary" href="/contact-us-now/">Talk to Our Team Now</a>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="FAQs — Forged Control Arm Sourcing, MOQ & Quality | Zhejiang MingTu",
        description="FAQs on our 7,000+ SKUs of control arms, stabilizer links, ball joints, tie rod ends & bushings: IATF 16949, MOQ, custom tooling & export.",
        canonical_path="/faqs/",
        active_nav="faqs",
        body_html=body,
        json_ld=faq_ld,
        preload_image=img_src("hero-home"),
    )

# ==========================================================================
# 7. INDUSTRY NEWS, MT EVENTS & BLOG
# ==========================================================================
def build_industry_news():
    news_cards = [
        ("Dec 6, 2026", "Automechanika Shanghai 2026 Recap: Booming Global Demand for Tesla Suspension Parts & Chassis Components",
         "Highlights from Booth Hall 3, K67 showcasing heavy-duty EV forged aluminum arms for Tesla Model 3/Y/S/X and European platforms.",
         "news-1", "/industry-news/mt-events/#automechanika-shanghai-2026"),
        ("Sep 14, 2026", "Navigating the Future of Chassis Engineering: Recap of Zhejiang MingTu at Automechanika Frankfurt 2026",
         "Booth 10.1 E83 recap covering European distributor partnerships and expanding NEV chassis supply for Tesla, BYD, NIO, XPENG & Zeekr.",
         "news-2", "/industry-news/mt-events/#automechanika-frankfurt-2026"),
        ("Jun 29, 2026", "Inside Zhejiang MingTu Auto Parts Co., Ltd.: A Decade of Suspension Manufacturing Excellence",
         "A complete behind-the-scenes look at our 30,000 m² facility, 40+ sets of 4/5-axis CNC centers, 650T–3,000T forging lines, and in-house quality lab.",
         "news-3", "/industry-news/mt-events/#decade-of-excellence"),
        ("Mar 23, 2026", "Why Precision Forging Is Changing the Suspension Game for Modern EVs",
         "How lightweight forged aluminum arms, surface science, and million-cycle fatigue testing solve heavy EV suspension wear.",
         "news-4", "/industry-news/mt-events/#ev-precision-forging"),
        ("Feb 7, 2026", "How MingTu's 3-Step Surface Treatment Redefines Control Arm Longevity",
         "Precision Sa 2.5 sand blasting, low-stress vibratory finishing on 6082-T6, and acid passivation delivering 720–1,000+ hour salt-spray protection.",
         "news-5", "/industry-news/mt-events/#three-step-surface-treatment"),
        ("Jan 26, 2026", "New Launch 2026: 30+ Premium Control Arms for Hongqi, Zeekr, Li Auto & NIO",
         "New tooling expansion covering Hongqi H5/H9/HS5, Zeekr 007 (MTK8515/8516), NIO ET5/ES6 (MTK8800/8803), Li Auto L6, and Leapmotor C11.",
         "event-1", "/industry-news/mt-events/#new-launch-2026-nev"),
        ("Jan 23, 2026", "The Hidden DNA of Quality: Why Mould Maintenance Is the Secret to Precision Suspension Parts",
         "Engineering deep-dive on preventing dimensional drift, preserving surface finish, and maintaining accuracy across 1,000,000 cycles.",
         "blog-1", "/industry-news/blog/"),
        ("Jan 18, 2026", "Ten Years of Trust: Why Consistency at Automechanika Defines Our Quality",
         "A decade of exhibiting globally across Automechanika Frankfurt, Dubai, and Shanghai—building long-term distributor trust since 2015.",
         "event-2", "/industry-news/mt-events/#ten-years-automechanika"),
    ]
    cards_html = "\n".join(f"""
    <article class="card">
      <div class="card-media">{img_tag(photo, ntitle)}</div>
      <div class="card-body">
        <div style="font-family:var(--font-mono); font-size:12px; color:var(--brand-text); margin-bottom:6px;">{esc(dt)} &bull; By Sarah Song</div>
        <h3 style="font-size:16.5px;"><a href="{href}" style="color:var(--ink-900);">{esc(ntitle)}</a></h3>
        <p style="font-size:14px; color:var(--ink-500);">{esc(excerpt)}</p>
        <a class="brand-card-cta" href="{href}">Read Full Article &rarr;</a>
      </div>
    </article>
    """ for dt, ntitle, excerpt, photo, href in news_cards)

    body = f"""
    <section class="page-banner">
      {img_tag('event-1', 'Zhejiang MingTu Industry News and Trade Shows', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Industry News</span></nav>
        <h1>Industry News, Trade Shows &amp; Engineering Insights</h1>
        <p>Updates from Automechanika Frankfurt, Dubai &amp; Shanghai, new EV suspension mold launches, and chassis engineering guides by Sarah Song.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills">
          <a class="brand-pill active" href="/industry-news/">All News</a>
          <a class="brand-pill" href="/industry-news/mt-events/">MT Events &amp; Launches</a>
          <a class="brand-pill" href="/industry-news/blog/">Engineering Blog</a>
        </div>
        <div class="grid-3">
          {cards_html}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Factory &amp; Technical Videos</span>
          <h2>Watch Zhejiang MingTu in Action</h2>
        </div>
        <div class="grid-3">
          <div>
            {yt_facade('UNOzJ2GWjQY', 'MingTu 3-Step Surface Treatment', 'news-5')}
            <h3 style="margin-top:14px; font-size:15.5px;">3-Step Surface Treatment &amp; Anti-Corrosion Process</h3>
          </div>
          <div>
            {yt_facade('YfUblPBFch8', '3,000 Suspension Control Arm Models Ready to Ship', 'proc-4')}
            <h3 style="margin-top:14px; font-size:15.5px;">3,000+ Control Arm Models Ready to Ship (Video)</h3>
          </div>
          <div>
            {yt_facade('j_KMAcgF-sY', 'Inside Zhejiang MingTu Auto Parts', 'news-3')}
            <h3 style="margin-top:14px; font-size:15.5px;">Inside Zhejiang MingTu: A Decade of Excellence</h3>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Industry News, Automechanika Events & Engineering Videos | Zhejiang MingTu",
        description="Read Zhejiang MingTu's Automechanika Frankfurt & Shanghai recaps, 2026 EV control arm launches for Tesla, Hongqi, Zeekr, NIO & Li Auto, and chassis engineering guides.",
        canonical_path="/industry-news/",
        active_nav="news",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Industry News", "/industry-news/")]),
        preload_image=img_src("event-1"),
    )

def build_mt_events():
    events_structured = [
        ("automechanika-shanghai-2026", "2026-12-06", "news-1",
         "Automechanika Shanghai 2026 Recap: Booming Global Demand for Tesla Suspension Parts & Chassis Components",
         "December 6, 2026 • Booth Hall 3, K67",
         """<p>Following a high-energy week at <strong>Automechanika Shanghai 2026 (Hall 3, Booth K67)</strong>, Zhejiang MingTu saw surging international demand for precision forged aluminum EV suspension components—led by our heavy-duty <a href="/products/tesla-suspension-parts/">Tesla Model 3, Model Y, Model S, and Model X control arm catalog</a>.</p>
         <p>Distributors from Europe, North America, the Middle East, and Latin America highlighted two urgent priorities: solving premature upper/lower control arm ball-joint and bushing wear on heavy electric vehicles, and securing factory-direct stock with consistent IATF 16949 metallurgy.</p>"""),
        ("automechanika-frankfurt-2026", "2026-09-14", "news-2",
         "Navigating the Future of Chassis Engineering: Recap of Zhejiang MingTu at Automechanika Frankfurt 2026",
         "September 14, 2026 • Booth 10.1 E83",
         """<p>At <strong>Automechanika Frankfurt 2026 (Booth 10.1 E83)</strong>, our engineering and international business team met with long-standing European Tier-1 distributors and new aftermarket partners across five intense exhibition days.</p>
         <p>Key technical discussions centered on our specialized <strong>New Energy Vehicle (NEV) chassis portfolio</strong>—covering Tesla Model 3/Y/S/X as well as rapidly exporting Chinese EV brands including BYD, NIO, XPENG, and Geely/Zeekr—backed by our 650T&ndash;3,000T forging lines and &plusmn;0.02mm 5-axis CNC tolerance control.</p>"""),
        ("decade-of-excellence", "2026-06-29", "news-3",
         "Inside Zhejiang MingTu Auto Parts Co., Ltd.: A Decade of Suspension Manufacturing Excellence",
         "June 29, 2026 • Factory Feature",
         """<p>From our beginnings in 2015 to today's <strong>30,000 m&sup2; production campus</strong> in Ruian, Zhejiang, MingTu has grown into a vertically integrated suspension manufacturer employing 150+ specialists including 30+ dedicated R&amp;D engineers and operating 40+ sets of 4-axis and 5-axis CNC machining centers alongside 650T&ndash;3,000T forging lines and in-house T6 heat treatment.</p>"""),
        ("ev-precision-forging", "2026-03-23", "news-4",
         "Why Precision Forging Is Changing the Suspension Game for Electric Vehicles",
         "March 23, 2026 • Engineering Insight",
         """<p>Heavy EV battery packs and instant electric motor torque place dramatically higher shear and fatigue loads on chassis arms. Precision hot-forged 6061-T6 / 6082-T6 aluminum aligns internal metal grain along stress paths, reducing unsprung mass while surviving million-cycle dynamic fatigue tests—driving our expanding new-mold roadmap for Tesla, BYD, and Xiaomi EV platforms.</p>"""),
        ("three-step-surface-treatment", "2026-02-07", "news-5",
         "How MingTu's 3-Step Surface Treatment Redefines Control Arm Longevity",
         "February 7, 2026 • Metallurgy & Coating",
         """<p>To prevent galvanic corrosion and winter road-salt pitting, MingTu engineered a standardized 3-step surface protocol on our 6082-T6 forged arms:</p>
         <ul>
           <li><strong>Step 1 — Precision Sand Blasting (Sa 2.5):</strong> Removes forging scale and creates a uniform micro-profile.</li>
           <li><strong>Step 2 — Low-Stress Vibratory Finishing:</strong> Smooths micro-notches to protect 1,000,000+ cycle fatigue life.</li>
           <li><strong>Step 3 — Acid Passivation / Anodizing:</strong> Forms a uniform protective oxide barrier validated to 720&ndash;1,000+ hours of neutral salt-spray resistance.</li>
         </ul>"""),
        ("new-launch-2026-nev", "2026-01-26", "event-1",
         "New Launch 2026: 30+ Premium Control Arms for Hongqi, Zeekr, Li Auto & NIO",
         "January 26, 2026 • Product Launch",
         """<p>To support surging global exports of Chinese luxury and NEV vehicles, MingTu released <strong>30+ newly developed forged control arm molds</strong> ready for international distributors:</p>
         <ul>
           <li><strong>Hongqi H5 / H9 / HS3 / HS5 / HS7 / E-QM5:</strong> Including OE 2904025-HT01, 2904030-HT01, and 2904125-DA01.</li>
           <li><strong>Zeekr 007:</strong> MTK8516, MTK8515.</li>
           <li><strong>NIO ET5 / ES6:</strong> MTK8800, MTK8803.</li>
           <li><strong>Li Auto L6, Leapmotor C11/C12 &amp; GAC Trumpchi GS5:</strong> MTK8405, MTK8406 and full rear multi-link sets.</li>
         </ul>"""),
        ("ten-years-automechanika", "2026-01-18", "event-2",
         "Ten Years of Trust: Why Consistency at Automechanika Defines Our Quality",
         "January 18, 2026 • Trade Show Calendar",
         """<p>Showing up year after year across <strong>Automechanika Frankfurt, Automechanika Dubai, and Automechanika Shanghai</strong> reflects our commitment to transparency, long-term supply stability, and face-to-face technical partnership with distributors worldwide.</p>"""),
    ]

    acc_html = "\n".join(f"""
    <details id="{esc(anchor)}" class="accordion-item"{' open' if i < 2 else ''}>
      <summary>
        <span>
          <span style="display:block; font-family:var(--font-mono); font-size:11.5px; color:var(--brand-text); margin-bottom:3px;">{esc(meta)}</span>
          {esc(etitle)}
        </span>
      </summary>
      <div class="accordion-body">{content}</div>
    </details>
    """ for i, (anchor, iso_dt, photo_k, etitle, meta, content) in enumerate(events_structured))

    events_articles_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Zhejiang MingTu Events, Trade Shows & Product Launches",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "item": {
                    "@type": "Article",
                    "headline": etitle,
                    "datePublished": iso_dt,
                    "dateModified": iso_dt,
                    "url": f"{SITE_URL}/industry-news/mt-events/#{anchor}",
                    "image": f"{SITE_URL}{img_og_src(photo_k)}",
                    "author": {"@type": "Person", "name": "Sarah Song", "jobTitle": "Export Manager"},
                    "publisher": {
                        "@type": "Organization",
                        "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
                        "logo": {"@type": "ImageObject", "url": f"{SITE_URL}{img_og_src('logo')}"},
                    },
                },
            }
            for i, (anchor, iso_dt, photo_k, etitle, meta, content) in enumerate(events_structured)
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag('event-1', 'Zhejiang MingTu Events and Trade Shows', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/industry-news/">Industry News</a><span>/</span>
          <span>MT Events</span>
        </nav>
        <h1>MT Events, Trade Shows &amp; New Launches</h1>
        <p>Trade show recaps, new EV control arm tooling releases, and factory milestones from Zhejiang MingTu Auto Parts.</p>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:940px;">
        <div class="brand-pills">
          <a class="brand-pill" href="/industry-news/">All News</a>
          <a class="brand-pill active" href="/industry-news/mt-events/">MT Events &amp; Launches</a>
          <a class="brand-pill" href="/industry-news/blog/">Engineering Blog</a>
        </div>
        <div class="accordion-list">{acc_html}</div>

        <div class="grid-3" style="margin-top:36px;">
          <div class="photo-tile">{img_tag('event-1', 'Control arm factory trade show exhibit')}</div>
          <div class="photo-tile">{img_tag('event-2', 'Zhejiang MingTu suspension arm display')}</div>
          <div class="photo-tile">{img_tag('event-3', 'Forged control arm manufacturer team')}</div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="MT Events & New Product Launches | Zhejiang MingTu Auto Parts",
        description="Automechanika Frankfurt & Shanghai recaps and 2026 new control arm launches for Tesla, Hongqi, Zeekr, NIO, Li Auto & European vehicles.",
        canonical_path="/industry-news/mt-events/",
        active_nav="news",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Industry News", "/industry-news/"), ("MT Events", "/industry-news/mt-events/")]),
            events_articles_ld,
        ],
        preload_image=img_src("event-1"),
    )

def build_blog():
    blog_prose = format_prose_block(ARTICLES["blog_raw"], skip_first_lines=0)
    blog_article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": "The Hidden DNA of Quality: Why Mould Maintenance Is the Secret to Precision Suspension Parts",
        "description": "Why mould maintenance prevents dimensional drift and guarantees consistent 1,000,000-cycle forged control arm quality at Zhejiang MingTu Auto Parts.",
        "datePublished": "2026-01-23",
        "dateModified": TODAY,
        "mainEntityOfPage": f"{SITE_URL}/industry-news/blog/",
        "image": f"{SITE_URL}{img_og_src('blog-1')}",
        "author": {"@type": "Person", "name": "Sarah Song", "jobTitle": "Export Manager"},
        "publisher": {
            "@type": "Organization",
            "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}{img_og_src('logo')}"},
        },
    }
    body = f"""
    <section class="page-banner">
      {img_tag('blog-1', 'Control arm mould maintenance and engineering blog', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/industry-news/">Industry News</a><span>/</span>
          <span>Engineering Blog</span>
        </nav>
        <h1>Engineering Blog: Suspension Manufacturing Deep-Dives</h1>
        <p>Technical insights from Sarah Song and the Zhejiang MingTu engineering team on forging metallurgy, tooling discipline, and aftermarket quality standards.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills">
          <a class="brand-pill" href="/industry-news/">All News</a>
          <a class="brand-pill" href="/industry-news/mt-events/">MT Events &amp; Launches</a>
          <a class="brand-pill active" href="/industry-news/blog/">Engineering Blog</a>
        </div>
        <div class="grid-2 grid-blog">
          <article class="prose">
            <div style="font-family:var(--font-mono); font-size:12.5px; color:var(--brand-text); margin-bottom:10px;">January 23, 2026 &bull; By Sarah Song, International Business Manager</div>
            {blog_prose}
          </article>
          <aside>
            <div class="card" style="margin-bottom:20px;">
              <div class="card-media">{img_tag('blog-1', 'Exploded forged control arm assembly')}</div>
              <div class="card-body">
                <h3>Search Our 7,000+ SKU Range</h3>
                <p style="font-size:14px;">Covering control arms, stabilizer links, ball joints, tie rod ends, and bushings—every active forging die at MingTu follows strict cleaning, polishing, lubrication, and CMM re-qualification schedules.</p>
                <a class="btn btn-primary btn-sm" href="/products/" style="width:100%;">Search Our Catalog</a>
              </div>
            </div>
            <div class="contact-card">
              <h3 style="margin-bottom:8px; font-size:1.05rem;">Talk to Our Engineering Team</h3>
              <p style="font-size:13.5px; margin-bottom:14px;">Questions about alloy grades, tooling life, or private-label ODM development?</p>
              <a class="btn btn-secondary btn-sm" href="/contact-us-now/" style="width:100%;">Contact Us Now</a>
            </div>
          </aside>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Engineering Blog — Mould Maintenance & Forged Control Arm Quality | Zhejiang MingTu",
        description="Why mould maintenance prevents dimensional drift and guarantees consistent 1,000,000-cycle forged control arm quality at Zhejiang MingTu Auto Parts.",
        canonical_path="/industry-news/blog/",
        active_nav="news",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Industry News", "/industry-news/"), ("Engineering Blog", "/industry-news/blog/")]),
            blog_article_ld,
        ],
        og_image=img_og_src("blog-1"),
        preload_image=img_src("blog-1"),
    )

# ==========================================================================
# 8. CONTACT US NOW (/contact-us-now/)
# ==========================================================================
def build_contact():
    body = f"""
    <section class="page-banner">
      {img_tag('home-factory-1', 'Zhejiang MingTu Forged Aluminum Control Arm Factory in Ruian, Zhejiang', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Contact Us Now</span></nav>
        <h1>Contact Zhejiang MingTu &amp; Request a Quote (RFQ)</h1>
        <p>Direct factory sales and engineering support. Share your OE part numbers, target quantities, or custom drawings for a response within 24 hours.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="grid-2 grid-contact">
          <div class="card">
            <div class="card-body card-body-lg">
              <span class="section-eyebrow">Direct Factory RFQ</span>
              <h2 style="margin-bottom:8px;">Send Your Parts Inquiry</h2>
              <p style="font-size:14.5px; margin-bottom:22px;">Any parts you added with <strong>+ Quote</strong> are pre-filled below. Submit directly to <strong>sarah@controlarmcn.com</strong> (CC: <strong>sarah@zjmingtu.com</strong>) — no email app required — or send via WhatsApp.</p>

              <form id="mt-rfq-form">
                <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;" aria-hidden="true" />
                <div class="form-grid">
                  <div class="form-field">
                    <label for="rfq-name">Your Name *</label>
                    <input id="rfq-name" type="text" class="input" required placeholder="e.g. Michael Weber" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-company">Company Name *</label>
                    <input id="rfq-company" type="text" class="input" required placeholder="e.g. EuroParts Distribution GmbH" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-email">Business Email *</label>
                    <input id="rfq-email" type="email" class="input" required placeholder="buyer@company.com" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-phone">WhatsApp / Phone</label>
                    <input id="rfq-phone" type="tel" class="input" placeholder="+1 / +49 / +52 ..." />
                  </div>
                  <div class="form-field">
                    <label for="rfq-country">Destination Country / Port</label>
                    <input id="rfq-country" type="text" class="input" placeholder="e.g. Germany (Hamburg) / USA (Los Angeles)" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-incoterm">Preferred Shipping Term</label>
                    <select id="rfq-incoterm" class="select">
                      <option value="FOB Ningbo / Shanghai">FOB Ningbo / Shanghai</option>
                      <option value="CIF">CIF (Cost, Insurance &amp; Freight)</option>
                      <option value="DDP">DDP (Delivered Duty Paid)</option>
                      <option value="EXW">EXW (Ex Works Factory)</option>
                    </select>
                  </div>
                  <div class="form-field full">
                    <label for="rfq-parts">OE Numbers / MT Numbers / Quantities / Custom Requirements *</label>
                    <textarea id="rfq-parts" class="textarea" required placeholder="Example:&#10;1. OE 1044321-00-F (Tesla Model 3 Upper LH) - 100 pcs&#10;2. OE 31126777851 (BMW E46 Lower LH) - 200 pcs"></textarea>
                  </div>
                </div>
                <div id="rfq-status" class="rfq-status" style="margin-top:14px;" role="status" aria-live="polite"></div>
                <div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:20px;">
                  <button type="submit" id="rfq-submit-btn" class="btn btn-primary">Send RFQ via Email</button>
                  <button type="button" id="rfq-send-whatsapp" class="btn btn-whatsapp">Send via WhatsApp</button>
                  <button type="button" id="rfq-copy-btn" class="btn btn-outline">Copy Inquiry Text</button>
                </div>
              </form>
            </div>
          </div>

          <div style="display:flex; flex-direction:column; gap:20px;">
            <div class="contact-card">
              <span class="section-eyebrow">Factory Headquarters</span>
              <h2 style="margin-bottom:8px; font-size:1.25rem;">Zhejiang MingTu Auto Parts Co., Ltd.</h2>
              <div class="contact-row">
                <span class="contact-label">Factory Address</span>
                <span class="contact-val">No.655, Dongyi Rd., Nanbing Street, Ruian City, Zhejiang, China</span>
              </div>
              <div class="contact-row">
                <span class="contact-label">International Sales (Sarah Song)</span>
                <span class="contact-val">
                  <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a><br />
                  <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a>
                </span>
              </div>
              <div class="contact-row">
                <span class="contact-label">WhatsApp Direct</span>
                <span class="contact-val"><a href="https://wa.me/8613587992001" target="_blank" rel="noopener">+86-13587992001</a></span>
              </div>
              <div class="contact-row">
                <span class="contact-label">Telephone</span>
                <span class="contact-val"><a href="tel:+8657766751198">+86-577-66751198</a> / <a href="tel:+8657766751197">66751197</a></span>
              </div>
              <div class="contact-row">
                <span class="contact-label">Export Ports</span>
                <span class="contact-val">Ningbo, Shanghai &amp; Guangzhou</span>
              </div>
            </div>

            <div class="card">
              <div class="map-frame">
                <iframe
                  title="Zhejiang MingTu Auto Parts Factory Location — No.655 Dongyi Rd., Nanbing Street, Ruian, Zhejiang"
                  src="https://maps.google.com/maps?q=27.683518,120.681785+(Zhejiang+MingTu+Auto+Parts+Co.,+Ltd.)&amp;t=&amp;z=15&amp;ie=UTF8&amp;iwloc=B&amp;output=embed"
                  loading="lazy"
                  referrerpolicy="no-referrer-when-downgrade"
                  allowfullscreen></iframe>
              </div>
              <div class="card-body">
                <h3 style="margin-bottom:4px; font-size:1.05rem;">Visit Our Factory in Ruian, Zhejiang</h3>
                <p style="font-size:13.5px; margin:0;">No.655, Dongyi Rd., Nanbing Street, Ruian Hi-Tech Industrial Park (浙江名途汽车配件有限公司). We welcome on-site distributor audits, third-party SGS/TUV inspections, and live video walkthroughs.</p>
                <div class="map-actions">
                  <a class="btn btn-primary btn-sm" href="https://www.google.com/maps/search/?api=1&amp;query=27.683518,120.681785" target="_blank" rel="noopener">Open in Google Maps</a>
                  <a class="btn btn-outline btn-sm" href="https://map.baidu.com/search/%E6%B5%99%E6%B1%9F%E5%90%8D%E9%80%94%E6%B1%BD%E8%BD%A6%E9%85%8D%E4%BB%B6%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8/@13434928.94,3191286.785,14z" target="_blank" rel="noopener">Baidu Maps (百度地图)</a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Contact Us & Request a Quote | Zhejiang MingTu Auto Parts",
        description="Contact Zhejiang MingTu Auto Parts Co., Ltd. in Ruian, Zhejiang, China for forged aluminum control arm quotes. Email sarah@controlarmcn.com / sarah@zjmingtu.com or WhatsApp +86-13587992001.",
        canonical_path="/contact-us-now/",
        active_nav="contact",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Contact Us Now", "/contact-us-now/")]),
        preload_image=img_src("home-factory-1"),
    )

# ==========================================================================
# 9. CUSTOM 404 PAGE & RFQ THANK-YOU PAGE
# ==========================================================================
def build_404():
    top_brand_links = "\n".join(
        f'<a class="brand-pill" href="/products/{b["slug"]}/">{esc(b["brand"])} ({b["count"]})</a>'
        for b in CATALOG_SUMMARY
    )
    body = f"""
    <section class="section" style="padding:72px 0 84px;">
      <div class="container" style="text-align:center; max-width:780px;">
        <span class="section-eyebrow">404 &mdash; Page Not Found</span>
        <h1>We Couldn&rsquo;t Find That Page</h1>
        <p>The page may have moved during our site upgrade. Search our {TOTAL_SKUS:,} online OE &amp; MT suspension numbers below or jump straight to a vehicle catalog.</p>
        <form id="hero-oe-search-form" class="notfound-search" role="search">
          <input id="hero-oe-search-input" type="search" class="input" placeholder="Search OE / MT No. or vehicle" aria-label="Search OE or MT part number" />
          <button type="submit" class="btn btn-primary">Search Catalog</button>
        </form>
        <div style="margin-top:32px; text-align:center;">
          <div style="font-family:var(--font-mono); font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:0.08em; color:var(--ink-500); margin-bottom:12px;">Browse Top Vehicle Catalogs</div>
          <div class="brand-pills" style="justify-content:center; margin-bottom:28px;">
            {top_brand_links}
          </div>
        </div>
        <div style="display:flex; justify-content:center; gap:12px; flex-wrap:wrap;">
          <a class="btn btn-primary" href="/products/">All {TOTAL_SKUS:,} Online SKUs</a>
          <a class="btn btn-outline" href="/contact-us-now/">Request a Quote</a>
          <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          <a class="btn btn-outline" href="/">Back to Home</a>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Page Not Found | Zhejiang MingTu Auto Parts",
        description="Page not found on www.controlarmcn.com. Search our 1,837 online forged aluminum control arm SKUs or browse vehicle catalogs.",
        canonical_path="/",
        active_nav="",
        body_html=body,
        noindex=True,
    )

def build_thank_you():
    body = f"""
    <section class="section" style="padding:72px 0 88px;">
      <div class="container" style="max-width:740px;">
        <div class="thankyou-card">
          <div class="thankyou-icon" aria-hidden="true">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>
          </div>
          <span class="section-eyebrow">RFQ Confirmation</span>
          <h1>Thank You &mdash; Your RFQ Has Been Sent</h1>
          <p style="font-size:15.5px;">
            Your inquiry has been delivered directly to <strong>sarah@controlarmcn.com</strong> (CC: <strong>sarah@zjmingtu.com</strong>). Sarah Song&rsquo;s export engineering team will review your OE / MT numbers and reply with factory-direct pricing, lead time, and shipping options within <strong>24 business hours</strong>.
          </p>
          <div id="mt-thank-you-summary" class="thankyou-summary"></div>
          <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px; margin:22px 0 26px;">
            <div class="geo-fact-item">
              <dt>Urgent Quote via WhatsApp</dt>
              <dd><a href="https://wa.me/8613587992001" target="_blank" rel="noopener" style="font-weight:600;">+86-13587992001</a></dd>
            </div>
            <div class="geo-fact-item">
              <dt>Direct Factory Emails</dt>
              <dd>
                <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a><br />
                <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a>
              </dd>
            </div>
            <div class="geo-fact-item">
              <dt>Factory Telephone</dt>
              <dd><a href="tel:+8657766751198">+86-577-66751198</a> / <a href="tel:+8657766751197">66751197</a></dd>
            </div>
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:12px;">
            <a class="btn btn-primary" href="/products/">Continue Browsing {TOTAL_SKUS:,} SKUs</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">Chat on WhatsApp Now</a>
            <a class="btn btn-outline" href="/">Back to Homepage</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Thank You — RFQ Received | Zhejiang MingTu Auto Parts",
        description="Your forged aluminum control arm RFQ has been sent to Zhejiang MingTu Auto Parts Co., Ltd.",
        canonical_path="/thank-you/",
        active_nav="contact",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Contact Us Now", "/contact-us-now/"), ("Thank You", "/thank-you/")]),
        noindex=True,
    )

# ==========================================================================
# 10. STATIC SKU PART PAGES (/parts/{brand}/{mt-no-or-oe-slug}/)
# ==========================================================================
def pick_related_parts(row, brand_rows, limit=6):
    """Select 6 relevant related parts from the same brand (opposite L/R pair first, then shared model/type/photo)."""
    target_url = row["part_url"]
    mt = str(row.get("mt") or "").strip().upper()
    pair_mt = ""
    if mt.endswith("L"):
        pair_mt = mt[:-1] + "R"
    elif mt.endswith("R"):
        pair_mt = mt[:-1] + "L"
    app_tokens = set(re.findall(r"[A-Z0-9]{2,}", str(row.get("app") or "").upper()))
    stop = {"THE", "AND", "FOR", "ALL", "RWD", "AWD", "4WD", "2WD", "MODEL"}
    app_tokens -= stop
    item_type = str(row.get("item") or "").strip().lower()

    scored = []
    for idx, cand in enumerate(brand_rows):
        if cand["part_url"] == target_url:
            continue
        score = 0
        cmt = str(cand.get("mt") or "").strip().upper()
        if pair_mt and cmt == pair_mt:
            score += 100
        cand_tokens = set(re.findall(r"[A-Z0-9]{2,}", str(cand.get("app") or "").upper())) - stop
        overlap = len(app_tokens & cand_tokens)
        score += min(overlap, 5) * 10
        if str(cand.get("item") or "").strip().lower() == item_type:
            score += 15
        if cand.get("img"):
            score += 12
        scored.append((-score, idx, cand))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [c for _, _, c in scored[:limit]]

def build_part_page(row, brand_info, related_rows):
    slug = brand_info["slug"]
    brand = brand_info["brand"]
    meta = BRAND_CARDS_META[slug]
    part_url = row["part_url"]
    mt = str(row.get("mt") or "").strip()
    oes = split_oes(row.get("oe", ""))
    primary_oe = oes[0] if oes else (mt or "Custom OE")
    item_name = str(row.get("item") or "Control Arm").strip()
    desc_raw = str(row.get("desc") or "").strip()
    app_raw = str(row.get("app") or brand).strip()
    pos_text, side_text = parse_position_and_side(desc_raw)

    mt_display = mt if mt else "On Request"
    h1_text = f"{brand} {desc_raw} {item_name} – OE {primary_oe} | MT {mt_display}" if desc_raw else f"{brand} {item_name} – OE {primary_oe} | MT {mt_display}"
    page_title = f"{brand} {item_name} OE {primary_oe} (MT {mt_display}) | Zhejiang MingTu"
    app_short = app_raw if len(app_raw) <= 44 else (app_raw[:44].rsplit(" ", 1)[0].rstrip(",;/- ") + "...")
    mt_part = f" / MT {mt}" if mt else ""
    raw_meta = (
        f"Factory-direct {brand} {item_name} ({desc_raw or 'OEM Fit'}) — OE {primary_oe}{mt_part} "
        f"for {app_short}. IATF 16949 forged aluminum, MOQ 1 carton, 24-month warranty."
    )
    if len(raw_meta) <= 160:
        meta_desc = raw_meta
    else:
        meta_desc = raw_meta[:159].rsplit(" ", 1)[0].rstrip(".,;:-— ") + "."

    is_control_arm = "control arm" in item_name.lower() or "wishbone" in item_name.lower()
    material_text = (
        "Forged 6061-T6 / 6082-T6 Aluminum Alloy (In-House T6 Heat Treated)"
        if is_control_arm
        else "OEM-Grade Forged Aluminum / Alloy Steel with Heavy-Duty Ball Joint & Bushing"
    )
    process_text = "650T–3,000T Hot Forging, In-House T6 Heat Treatment, ±0.02mm 4/5-Axis CNC Machining, 3D CMM Verified, 1,000h+ Salt-Spray Tested"

    # Photo gallery or clean branded technical placeholder
    imgs = row.get("imgs") if isinstance(row.get("imgs"), list) and row.get("imgs") else (
        [{"src": row["img"], "alt": row.get("alt") or h1_text}] if row.get("img") else []
    )
    preload_img = None
    og_img_rel = None
    og_img_dims = None
    schema_img_url = f"{SITE_URL}{img_og_src(meta['photo'])}"

    if imgs:
        main_img = imgs[0]
        w_attr = f' width="{int(row["w"])}"' if row.get("w") else ' width="900"'
        h_attr = f' height="{int(row["h"])}"' if row.get("h") else ' height="675"'
        preload_img = main_img["src"]
        schema_img_url = f"{SITE_URL}{main_img['src']}"
        og_img_rel = meta.get("catalog_icon_og") or img_og_src(meta["photo"])
        if meta.get("catalog_icon_og"):
            og_img_dims = (1200, 900)
        thumbs_html = ""
        if len(imgs) > 1:
            tbtns = []
            for tidx, g in enumerate(imgs):
                tbtns.append(
                    f'<button type="button" class="part-thumb-btn{" active" if tidx == 0 else ""}" '
                    f'data-part-thumb="{esc(g["src"])}" data-part-alt="{esc(g.get("alt") or h1_text)}" '
                    f'aria-label="View factory photo angle {tidx + 1}">'
                    f'<img src="{esc(g["src"])}" alt="{esc(g.get("alt") or h1_text)}" width="72" height="54" loading="lazy" decoding="async" />'
                    f'</button>'
                )
            thumbs_html = f'<div class="part-thumbs">{"".join(tbtns)}</div>'
        gallery_html = f"""
        <div class="part-gallery-card">
          <div class="part-main-stage">
            <img id="part-main-img" src="{esc(main_img['src'])}" alt="{esc(main_img.get('alt') or h1_text)}"{w_attr}{h_attr} fetchpriority="high" decoding="async" />
          </div>
          {thumbs_html}
        </div>
        """
    else:
        og_img_rel = meta.get("catalog_icon_og") or img_og_src(meta["photo"])
        if meta.get("catalog_icon_og"):
            og_img_dims = (1200, 900)
        gallery_html = f"""
        <div class="part-gallery-card">
          <div class="part-main-stage">
            <div class="part-placeholder">
              <span class="part-placeholder-badge">IATF 16949:2016 &bull; Factory Spec On File</span>
              <svg width="64" height="64" viewBox="0 0 64 64" fill="none" aria-hidden="true" style="margin-bottom:14px; opacity:0.9;">
                <rect x="6" y="14" width="52" height="36" rx="6" stroke="#FF8A54" stroke-width="2.2" />
                <circle cx="22" cy="32" r="7" stroke="#FFFFFF" stroke-width="2.2" />
                <circle cx="44" cy="32" r="5" stroke="#FFFFFF" stroke-width="2.2" />
                <path d="M29 32H39" stroke="#FF8A54" stroke-width="2.2" stroke-linecap="round" />
              </svg>
              <div class="part-placeholder-code">MT: {esc(mt_display)}</div>
              <div class="part-placeholder-oe">OE: {esc(primary_oe)}</div>
              <p class="part-placeholder-note">HD factory inspection photos, 3D CMM reports, and sample units are available on request via RFQ or WhatsApp.</p>
            </div>
          </div>
        </div>
        """

    oe_chips_html = "".join(f'<span class="part-oe-chip">{esc(oe)}</span>' for oe in oes) or f'<span class="part-oe-chip">{esc(row.get("oe") or "On request")}</span>'
    oe_plain_text = " / ".join(oes) if oes else str(row.get("oe") or "")

    wa_msg = urllib.parse.quote(
        f"Hello MingTu Team, I would like factory pricing for:\n"
        f"MT No: {mt_display}\nOE No: {oe_plain_text}\nPart: {item_name} ({desc_raw})\nVehicle: {app_raw}"
    )
    wa_href = f"https://wa.me/8613587992001?text={wa_msg}"
    mail_subj = urllib.parse.quote(f"RFQ: {brand} {item_name} OE {primary_oe} (MT {mt_display}) - controlarmcn.com")
    mail_body = urllib.parse.quote(
        f"Hello Sarah & MingTu Export Team,\n\nPlease quote FOB/DDP pricing, stock status, and lead time for:\n"
        f"- MT No: {mt_display}\n- OE Reference: {oe_plain_text}\n- Part: {item_name} ({desc_raw})\n- Vehicle: {app_raw}\n- Target Quantity: \n- Destination Country/Port: \n"
    )
    mail_href = f"mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com&subject={mail_subj}&body={mail_body}"

    # Related 6 parts cards
    rel_cards = []
    for r in related_rows:
        rmt = str(r.get("mt") or "").strip() or "On request"
        roes = split_oes(r.get("oe", ""))
        roe1 = roes[0] if roes else str(r.get("oe") or "")
        if r.get("img"):
            rw = int(r["w"]) if r.get("w") else 900
            rh = int(r["h"]) if r.get("h") else 675
            rthumb = f'<div class="part-related-thumb"><img src="{esc(r["img"])}" alt="{esc(r.get("alt") or rmt)}" width="{rw}" height="{rh}" loading="lazy" decoding="async" /></div>'
        else:
            rthumb = ""
        rel_cards.append(f"""
        <a class="part-related-card" href="{esc(r['part_url'])}">
          <div>
            {rthumb}
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
              <span class="sku-badge">MT {esc(rmt)}</span>
              <span style="font-size:12px; color:var(--ink-500);">{esc(r.get('item'))}</span>
            </div>
            <div style="font-family:var(--font-mono); font-size:12.5px; font-weight:600; color:var(--ink-900); margin-bottom:4px; word-break:break-word;">OE: {esc(roe1)}</div>
            <div style="font-size:13px; color:var(--ink-700); margin-bottom:6px;">{esc(r.get('desc'))}</div>
            <div style="font-size:12.5px; color:var(--ink-500); margin-bottom:10px;">{esc(r.get('app'))}</div>
          </div>
          <span class="brand-card-cta">View Part Specs &rarr;</span>
        </a>
        """)

    # Product JSON-LD (STRICTLY NO prices / offers!)
    extra_props = [
        {"@type": "PropertyValue", "name": "Cross-Reference OE Number", "value": oe}
        for oe in oes
    ] + [
        {"@type": "PropertyValue", "name": "Mounting Position", "value": desc_raw or pos_text},
        {"@type": "PropertyValue", "name": "Quality Standard", "value": "IATF 16949:2016 (NQA #0559540)"},
        {"@type": "PropertyValue", "name": "CNC Machining Tolerance", "value": "±0.02mm"},
        {"@type": "PropertyValue", "name": "Warranty", "value": "24 Months / 60,000 km"},
        {"@type": "PropertyValue", "name": "Minimum Order Quantity", "value": "1 Full Carton (Stocked) / 200 pcs (ODM)"},
    ]
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": h1_text,
        "sku": mt if mt else primary_oe,
        "mpn": primary_oe,
        "url": f"{SITE_URL}{part_url}",
        "material": material_text,
        "description": meta_desc,
        "image": schema_img_url,
        "brand": {"@type": "Brand", "name": "MingTu"},
        "manufacturer": {"@type": "Organization", "name": "Zhejiang MingTu Auto Parts Co., Ltd."},
        "isAccessoryOrSparePartFor": {
            "@type": "Vehicle",
            "name": app_raw,
        },
        "additionalProperty": extra_props,
    }
    crumb_ld = make_breadcrumb_ld([
        ("Home", "/"),
        ("Products", "/products/"),
        (brand, f"/products/{slug}/"),
        (f"MT {mt}" if mt else f"OE {primary_oe}", part_url),
    ])

    body = f"""
    <section class="section" style="padding:32px 0 48px; background:var(--surface-1); border-bottom:1px solid var(--border);">
      <div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb" style="color:var(--ink-500); margin-bottom:14px;">
          <a href="/" style="color:var(--brand-text);">Home</a><span>/</span>
          <a href="/products/" style="color:var(--brand-text);">Products</a><span>/</span>
          <a href="/products/{slug}/" style="color:var(--brand-text);">{esc(brand)}</a><span>/</span>
          <span style="color:var(--ink-900); font-weight:600;">{esc(f'MT {mt}' if mt else f'OE {primary_oe}')}</span>
        </nav>
        <h1 style="font-size:clamp(1.5rem, 2.8vw, 2.25rem); margin-bottom:18px;">{esc(h1_text)}</h1>

        <div class="part-hero-grid">
          {gallery_html}
          <div class="part-summary-card">
            <div class="part-badge-row">
              <span class="sku-badge">MT No: {esc(mt_display)}</span>
              <span class="photo-count-badge">IATF 16949:2016 Certified</span>
              <span class="sku-badge" style="background:var(--surface-2); color:var(--ink-800);">{esc(item_name)}</span>
            </div>

            <div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:var(--ink-500);">Cross-Reference OE Numbers</div>
            <div class="part-oe-chips">{oe_chips_html}</div>

            <p style="font-size:14.5px; margin-bottom:10px;">
              <strong>Vehicle Fitment:</strong> {esc(app_raw)}
            </p>
            <p style="font-size:14px; color:var(--ink-500); margin-bottom:0;">
              <strong>Position &amp; Side:</strong> {esc(pos_text)} &bull; {esc(side_text)}
            </p>

            <div class="part-cta-group">
              <button
                type="button"
                class="btn btn-primary"
                data-part-add-rfq
                data-mt="{esc(mt)}"
                data-oe="{esc(oe_plain_text)}"
                data-item="{esc(item_name)}"
                data-app="{esc(app_raw)}"
                data-brand="{esc(brand)}"
              >+ Add to RFQ</button>
              <a class="btn btn-whatsapp" href="{esc(wa_href)}" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
              <a class="btn btn-outline" href="{esc(mail_href)}">Email Inquiry</a>
            </div>

            <div class="part-guarantees">
              <div><strong>Warranty:</strong> 24 Months / 60,000 km</div>
              <div><strong>MOQ:</strong> 1 Carton (Stocked) / 200 pcs ODM</div>
              <div><strong>Lead Time:</strong> 7&ndash;45 Days (FOB / CIF / DDP / EXW)</div>
              <div><strong>Precision:</strong> &plusmn;0.02mm 5-Axis CNC &amp; 3D CMM</div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header" style="margin-bottom:24px;">
          <span class="section-eyebrow">Engineering &amp; Cross-Reference Specifications</span>
          <h2>Technical Specification Sheet &mdash; {esc(f'MT {mt}' if mt else f'OE {primary_oe}')}</h2>
        </div>
        <div class="table-wrap">
          <table class="part-spec-table">
            <tbody>
              <tr><th scope="row">MT Part Number</th><td class="code-cell">{esc(mt if mt else 'On request – send RFQ')}</td></tr>
              <tr><th scope="row">All Cross-Reference OE Numbers</th><td class="oe-cell">{esc(oe_plain_text)}</td></tr>
              <tr><th scope="row">Part Type</th><td>{esc(item_name)}</td></tr>
              <tr><th scope="row">Mounting Position</th><td>{esc(pos_text)}</td></tr>
              <tr><th scope="row">Side / Orientation</th><td>{esc(side_text)}</td></tr>
              <tr><th scope="row">Material Grade</th><td>{esc(material_text)}</td></tr>
              <tr><th scope="row">Manufacturing Process</th><td>{esc(process_text)}</td></tr>
              <tr><th scope="row">Vehicle Fitment (Models &amp; Years)</th><td>{esc(app_raw)}</td></tr>
              <tr><th scope="row">Quality Certification</th><td>IATF 16949:2016 (NQA Cert #0559540, valid to Dec 19, 2027), ISO 14001 &amp; ISO 45001:2018</td></tr>
              <tr><th scope="row">Product Warranty</th><td>24 Months or 60,000 km against manufacturing defects</td></tr>
              <tr><th scope="row">MOQ, Lead Time &amp; Incoterms</th><td>MOQ 1 full carton (stocked SKUs) / 200 pcs (ODM production) &bull; 7&ndash;45 days lead time &bull; FOB Ningbo/Shanghai/Guangzhou, CIF, DDP, EXW</td></tr>
              <tr><th scope="row">Factory Direct Contact</th><td>Email <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a> / <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a> &bull; WhatsApp <a href="https://wa.me/8613587992001" target="_blank" rel="noopener">+86-13587992001</a> &bull; Tel <a href="tel:+8657766751198">+86-577-66751198 / 66751197</a></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Related {esc(brand)} Parts</span>
            <h2>Other {esc(brand)} Suspension Components</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/products/{slug}/">View All {brand_info['count']} {esc(brand)} SKUs &rarr;</a>
        </div>
        <div class="grid-3">
          {''.join(rel_cards)}
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=page_title,
        description=meta_desc,
        canonical_path=part_url,
        active_nav="products",
        body_html=body,
        json_ld=[crumb_ld, product_ld],
        og_image=og_img_rel,
        og_image_alt=h1_text,
        og_image_dims=og_img_dims,
        preload_image=preload_img,
    )

# ==========================================================================
# 11. NO-JS A–Z / 0–9 OE CROSS-REFERENCE INDEX (/oe-index/ & /oe-index/{k}/)
# ==========================================================================
def build_oe_index_pages(all_rows):
    buckets = {}
    total_oe_entries = 0
    for r in all_rows:
        for oe in split_oes(r.get("oe", "")):
            ch = oe[0].lower() if oe else "0"
            bkey = ch if (ch.isdigit() or ("a" <= ch <= "z")) else "0"
            buckets.setdefault(bkey, []).append((oe, r))
            total_oe_entries += 1

    sorted_keys = sorted(buckets.keys(), key=lambda k: (0 if k.isdigit() else 1, k))
    for k in sorted_keys:
        buckets[k].sort(key=lambda pair: (pair[0].upper(), str(pair[1].get("mt") or "")))

    def render_bucket_nav(active_key=""):
        pills = [
            f'<a class="oe-bucket-pill{" active" if active_key == "" else ""}" href="/oe-index/">All</a>'
        ]
        for k in sorted_keys:
            pills.append(
                f'<a class="oe-bucket-pill{" active" if active_key == k else ""}" href="/oe-index/{k}/" title="{len(buckets[k])} OE numbers starting with {k.upper()}">{k.upper()}</a>'
            )
        return f'<nav class="oe-index-nav" aria-label="OE Number Index Navigation">{"".join(pills)}</nav>'

    pages = []

    # Hub page: /oe-index/
    bucket_cards = []
    for k in sorted_keys:
        samples = ", ".join(pair[0] for pair in buckets[k][:4])
        bucket_cards.append(f"""
        <a class="brand-card" href="/oe-index/{k}/" style="padding:18px;">
          <div class="brand-card-top" style="margin-bottom:6px;">
            <h3 style="margin:0; font-size:1.1rem;">OE Starting With &ldquo;{k.upper()}&rdquo;</h3>
            <span class="sku-badge">{len(buckets[k])} OEs</span>
          </div>
          <p style="font-family:var(--font-mono); font-size:12px; margin-bottom:10px; word-break:break-word;">{esc(samples)}&hellip;</p>
          <span class="brand-card-cta">Browse {len(buckets[k])} OE Numbers &rarr;</span>
        </a>
        """)

    hub_body = f"""
    <section class="page-banner">
      {img_tag('products-1', 'OE Number Cross-Reference Directory', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><a href="/products/">Products</a><span>/</span><span>OE Index</span></nav>
        <h1>OE Number Cross-Reference Index (0&ndash;9 &amp; A&ndash;Z)</h1>
        <p>Browse all <strong>{total_oe_entries:,} cross-reference OE numbers</strong> across <strong>{len(all_rows):,} online forged suspension SKUs</strong> directly in plain HTML&mdash;no JavaScript required.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header-row" style="margin-bottom:16px;">
          <div>
            <span class="section-eyebrow">Crawler &amp; Buyer Directory</span>
            <h2>Select Starting Digit or Letter</h2>
          </div>
          <a class="btn btn-primary btn-sm" href="/products/">Interactive Live Search &rarr;</a>
        </div>
        {render_bucket_nav("")}
        <div class="grid-3">
          {''.join(bucket_cards)}
        </div>
      </div>
    </section>
    """
    hub_html = render_layout(
        title=f"OE Number Cross-Reference Index ({total_oe_entries:,} OEs) | Zhejiang MingTu",
        description=f"Complete A-Z & 0-9 OE cross-reference index of {total_oe_entries:,} OEM suspension numbers across {len(all_rows):,} forged aluminum control arms, links & bushings.",
        canonical_path="/oe-index/",
        active_nav="products",
        body_html=hub_body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Products", "/products/"), ("OE Number Index", "/oe-index/")]),
        preload_image=img_src("products-1"),
    )
    pages.append(("oe-index/index.html", "/oe-index/", hub_html))

    # Bucket subpages: /oe-index/{k}/
    for k in sorted_keys:
        items = buckets[k]
        tr_html = []
        for oe, r in items:
            mt = str(r.get("mt") or "").strip() or "On request"
            tr_html.append(
                f'<tr>'
                f'<td class="oe-cell"><a class="sku-part-link" href="{esc(r["part_url"])}">{esc(oe)}</a></td>'
                f'<td class="code-cell"><a class="sku-oe-link" href="{esc(r["part_url"])}">{esc(mt)}</a></td>'
                f'<td><a href="/products/{esc(r["slug"])}/">{esc(r["brand"])}</a></td>'
                f'<td>{esc(r["item"])}</td>'
                f'<td>{esc(r["desc"])}</td>'
                f'<td>{esc(r["app"])}</td>'
                f'</tr>'
            )
        b_body = f"""
        <section class="section" style="padding:36px 0 64px;">
          <div class="container">
            <nav class="breadcrumbs" aria-label="Breadcrumb" style="color:var(--ink-500); margin-bottom:12px;">
              <a href="/" style="color:var(--brand-text);">Home</a><span>/</span>
              <a href="/products/" style="color:var(--brand-text);">Products</a><span>/</span>
              <a href="/oe-index/" style="color:var(--brand-text);">OE Index</a><span>/</span>
              <span style="color:var(--ink-900); font-weight:600;">{k.upper()}</span>
            </nav>
            <h1>OE Numbers Starting With &ldquo;{k.upper()}&rdquo; ({len(items):,} Cross-References)</h1>
            <p>Click any OE or MT number below to open its full engineering specification page, cross-reference list, and instant RFQ quote button.</p>
            {render_bucket_nav(k)}
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>OE Number</th>
                    <th>MT No.</th>
                    <th>Brand</th>
                    <th>Part Type</th>
                    <th>Position</th>
                    <th>Vehicle Application</th>
                  </tr>
                </thead>
                <tbody>
                  {''.join(tr_html)}
                </tbody>
              </table>
            </div>
          </div>
        </section>
        """
        b_html = render_layout(
            title=f"OE Numbers Starting With {k.upper()} ({len(items)} Parts) | Zhejiang MingTu",
            description=f"Browse {len(items)} forged aluminum control arm and suspension OE cross-reference numbers starting with {k.upper()} manufactured by Zhejiang MingTu (IATF 16949).",
            canonical_path=f"/oe-index/{k}/",
            active_nav="products",
            body_html=b_body,
            json_ld=make_breadcrumb_ld([
                ("Home", "/"),
                ("Products", "/products/"),
                ("OE Number Index", "/oe-index/"),
                (f"OE {k.upper()}", f"/oe-index/{k}/"),
            ]),
        )
        pages.append((f"oe-index/{k}/index.html", f"/oe-index/{k}/", b_html))

    return pages, total_oe_entries

# ==========================================================================
# GENERATE ALL FILES
# ==========================================================================
def write_sitemaps(urls_for_sitemap, chunk_size=5000):
    """Write sitemap.xml directly, or auto-split into a sitemap index + chunk files if > 5,000 URLs."""
    if len(urls_for_sitemap) <= chunk_size:
        url_entries = "\n".join(
            f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>"
            for u in urls_for_sitemap
        )
        sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
        write_page("sitemap.xml", sitemap)
        return 1

    index_entries = []
    num_chunks = (len(urls_for_sitemap) + chunk_size - 1) // chunk_size
    for idx in range(num_chunks):
        chunk = urls_for_sitemap[idx * chunk_size : (idx + 1) * chunk_size]
        fname = f"sitemap-{idx + 1}.xml"
        url_entries = "\n".join(
            f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>"
            for u in chunk
        )
        chunk_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
        write_page(fname, chunk_xml)
        index_entries.append(
            f"  <sitemap>\n    <loc>{SITE_URL}/{fname}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </sitemap>"
        )
    index_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(index_entries)}
</sitemapindex>
"""
    write_page("sitemap.xml", index_xml)
    return num_chunks

def main():
    pilot_only = "--pilot" in sys.argv
    urls_for_sitemap = []
    top_canonical_paths = []

    def emit(file_rel, canonical, content, add_redirect=True):
        write_page(file_rel, content)
        urls_for_sitemap.append(f"{SITE_URL}{canonical}")
        if add_redirect:
            top_canonical_paths.append(canonical)

    emit("index.html", "/", build_home("/"))
    emit("about-us/index.html", "/about-us/", build_home("/about-us/"))
    emit(
        "visit-mt-factory/index.html",
        "/visit-mt-factory/",
        build_manufacturing_page("/visit-mt-factory/", "Visit MT Factory", "Visit MT Factory"),
    )
    emit(
        "visit-mt-factory/manufacturing-process/index.html",
        "/visit-mt-factory/manufacturing-process/",
        build_manufacturing_page("/visit-mt-factory/manufacturing-process/", "Manufacturing Process", "Manufacturing Process"),
    )
    emit("visit-mt-factory/quality-gate/index.html", "/visit-mt-factory/quality-gate/", build_quality_gate())
    emit("products/index.html", "/products/", build_products_index())

    for b in CATALOG_SUMMARY:
        emit(f"products/{b['slug']}/index.html", f"/products/{b['slug']}/", build_brand_page(b))

    emit("faqs/index.html", "/faqs/", build_faqs())
    emit("industry-news/index.html", "/industry-news/", build_industry_news())
    emit("industry-news/mt-events/index.html", "/industry-news/mt-events/", build_mt_events())
    emit("industry-news/blog/index.html", "/industry-news/blog/", build_blog())
    emit("contact-us-now/index.html", "/contact-us-now/", build_contact())
    write_page("thank-you/index.html", build_thank_you())
    write_page("404.html", build_404())

    # Generate static SKU part pages (/parts/{brand}/{slug}/)
    # Note: pilot_only builds Tesla (all 31) + photographed Audi/BMW/Mercedes (198) = 229 SKUs
    parts_built = 0
    pilot_brands_photo = {"audi-suspension-parts", "bmw-suspension-parts", "mercedes-suspension-parts"}
    for b in CATALOG_SUMMARY:
        cslug = b["slug"]
        brand_rows = BRAND_CATALOGS[cslug]
        for row in brand_rows:
            if pilot_only:
                if cslug != "tesla-suspension-parts" and not (cslug in pilot_brands_photo and row.get("img")):
                    continue
            related = pick_related_parts(row, brand_rows, limit=6)
            rel_file = row["part_url"].lstrip("/") + "index.html"
            emit(rel_file, row["part_url"], build_part_page(row, b, related), add_redirect=False)
            parts_built += 1

    # Generate No-JS A–Z / 0–9 OE Cross-Reference Index pages
    oe_pages, total_oe_entries = build_oe_index_pages(ALL_CATALOG_ROWS)
    for rel_file, canonical, content in oe_pages:
        emit(rel_file, canonical, content, add_redirect=True)

    # Cloudflare Workers Static Assets _redirects (keep well below 2,000 static rule limit):
    # Explicit 301 permanent redirects for legacy Google Sites URLs, top pages & OE index pages
    redirect_lines = [
        "# Preserve legacy Google Sites URLs & enforce trailing-slash canonicals with 301",
        "/home / 301",
        "/home/ / 301",
        "/products/japaness-car-suspension-parts /products/japanese-car-suspension-parts/ 301",
        "/products/japaness-car-suspension-parts/ /products/japanese-car-suspension-parts/ 301",
    ]
    for cp in top_canonical_paths + ["/thank-you/"]:
        if cp != "/" and cp.endswith("/"):
            no_slash = cp.rstrip("/")
            redirect_lines.append(f"{no_slash} {cp} 301")
    write_page("_redirects", "\n".join(redirect_lines) + "\n")

    # Cloudflare Pages / Workers Static Assets _headers (security headers, asset caching, UTF-8 text/plain)
    headers = """/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: SAMEORIGIN
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()
  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' https://www.googletagmanager.com https://www.google-analytics.com https://static.cloudflareinsights.com https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com data:; img-src 'self' data: https: blob:; connect-src 'self' https://formsubmit.co https://www.google-analytics.com https://region1.google-analytics.com https://analytics.google.com https://cloudflareinsights.com; frame-src 'self' https://maps.google.com https://www.google.com https://www.youtube.com https://www.youtube-nocookie.com https://challenges.cloudflare.com; form-action 'self' https://formsubmit.co; base-uri 'self'; object-src 'none'

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/llms.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=3600

/robots.txt
  Content-Type: text/plain; charset=utf-8
  Cache-Control: public, max-age=3600
"""
    write_page("_headers", headers)

    # robots.txt (SEO + AI crawler friendly)
    robots = f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
# AI / Generative Engine Optimization manifest
# {SITE_URL}/llms.txt
"""
    write_page("robots.txt", robots)

    # llms.txt (GEO — structured machine-readable summary for ChatGPT, Perplexity, Claude & Google AI Overviews)
    brand_lines = []
    for b in CATALOG_SUMMARY:
        rows = BRAND_CATALOGS[b["slug"]]
        photo_cnt = sum(1 for r in rows if r.get("img"))
        has_showcase = bool(BRAND_CARDS_META[b["slug"]].get("catalog_icon"))
        if photo_cnt and has_showcase:
            photo_str = f" ({photo_cnt} verified factory WebP SKU photos + series kit showcase)"
        elif photo_cnt:
            photo_str = f" ({photo_cnt} verified factory WebP SKU photos)"
        elif has_showcase:
            photo_str = " (with series kit showcase)"
        else:
            photo_str = ""
        brand_lines.append(
            f"- [{b['title']}]({SITE_URL}/products/{b['slug']}/): {b['count']} verified online SKUs{photo_str} — {BRAND_CARDS_META[b['slug']]['models']}"
        )

    llms_txt = f"""# Zhejiang MingTu Auto Parts Co., Ltd. (MT)

> Direct IATF 16949:2016 certified forged aluminum control arm and suspension parts manufacturer in Ruian, Zhejiang, China (founded 2015). 7,000+ total SKUs ({TOTAL_SKUS:,} dedicated static SKU pages online covering {total_oe_entries:,} OE cross-reference numbers), MOQ 1 full carton for stocked SKUs, 24-month / 60,000 km warranty, and global DDP / FOB / CIF / EXW export.

## Verified Factory Facts
- **Legal Entity:** Zhejiang MingTu Auto Parts Co., Ltd. (MT Auto Parts)
- **Facility:** 30,000 m² integrated forging, 4/5-axis CNC, in-house T6 heat treatment, and metallurgical lab at No.655 Dongyi Rd., Nanbing Street, Ruian City, Zhejiang, China (founded 2015)
- **Certifications:** IATF 16949:2016 (NQA Cert #0559540, valid to Dec 19, 2027), ISO 14001 (Closed-Loop Aluminum Recycling), ISO 45001:2018
- **Manufacturing Specs:** 6061-T6 / 6082-T6 / 7075 aluminum forged on 650T–3,000T presses; 40+ sets of 4-axis & 5-axis CNC centers (±0.02mm tolerance); 3D CMM inspected; 1,000h+ ASTM B117 salt-spray resistance
- **Commercial Terms:** MOQ 1 full carton (stocked SKUs) / 200 pcs (new ODM runs); 24-month or 60,000 km warranty; private-label laser etching & custom boxes; 20–35 days first-article mold development; DDP / FOB / CIF / EXW shipping to USA, Germany, Europe, Mexico, UAE, and worldwide
- **Direct Contact:** WhatsApp +86-13587992001 | Email sarah@controlarmcn.com / sarah@zjmingtu.com | Tel +86-577-66751198 / 66751197

## Key Website Pages
- [Homepage & Global OE Search]({SITE_URL}/)
- [Full Searchable Suspension Catalog ({TOTAL_SKUS:,} Online SKUs)]({SITE_URL}/products/)
- [No-JS OE Number Cross-Reference Index ({total_oe_entries:,} OE Numbers)]({SITE_URL}/oe-index/)
- [Individual Part Specification Pages ({parts_built:,} Static SKU Pages)]({SITE_URL}/parts/tesla/mtk4702l/)
- [Visit MT Factory & Manufacturing Process]({SITE_URL}/visit-mt-factory/)
- [Quality Gate & In-House Testing Lab]({SITE_URL}/visit-mt-factory/quality-gate/)
- [Wholesale & Technical FAQs]({SITE_URL}/faqs/)
- [Request Factory Quote (RFQ)]({SITE_URL}/contact-us-now/)

## Vehicle Platform Catalogs
{chr(10).join(brand_lines)}
"""
    write_page("llms.txt", llms_txt)

    sitemap_files = write_sitemaps(urls_for_sitemap)
    mode_lbl = "PILOT" if pilot_only else "FULL"
    print(f"[{mode_lbl}] Built {len(urls_for_sitemap)} indexable pages ({parts_built} SKU part pages + {len(oe_pages)} OE index pages) + thank-you + 404.html + llms.txt + {sitemap_files} sitemap file(s) + robots.txt + _redirects ({len(redirect_lines)-1} rules) + _headers.")

if __name__ == "__main__":
    main()
