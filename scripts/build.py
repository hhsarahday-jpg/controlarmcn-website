#!/usr/bin/env python3
"""
Static site generator for Zhejiang MingTu Auto Parts Co., Ltd. (www.controlarmcn.com)
Generates all static HTML pages, sitemap.xml, robots.txt, _redirects, and 404.html.
Run from repo root: python3 scripts/build.py
"""
import csv
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase4_content import (
    AUTHOR_SARAH,
    CHINESE_EV_PAGE,
    GEO_GUIDES,
    NEWS_ARTICLES,
    PRODUCT_TYPES,
)
from phase5_content import (
    CASE_STUDIES_EN,
    EN_TO_ES,
    ES_BRAND_PAGES,
    ES_CHINESE_EV,
    ES_PRODUCT_TYPES,
    ES_TO_EN,
    EXPORT_REGIONS_EN,
    EXPORT_REGIONS_ES,
    HREFLANG_PAIRS,
    TESTIMONIALS_EN,
    TESTIMONIALS_ES,
    WHY_MINGTU_ROWS_EN,
    WHY_MINGTU_ROWS_ES,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_URL = "https://www.controlarmcn.com"

_GIT_DATE_CACHE = {}

def git_file_date(*rel_paths, fallback="2026-12-30"):
    """Return the latest real git commit YYYY-MM-DD date among the given source paths (deterministic across rebuilds)."""
    dates = []
    for rp in rel_paths:
        if not rp:
            continue
        rp = rp.lstrip("/")
        if rp not in _GIT_DATE_CACHE:
            try:
                out = subprocess.run(
                    ["git", "-C", ROOT, "log", "-1", "--format=%cs", "--", rp],
                    capture_output=True,
                    text=True,
                    check=False,
                ).stdout.strip()
            except Exception:
                out = ""
            _GIT_DATE_CACHE[rp] = out or fallback
        if _GIT_DATE_CACHE[rp]:
            dates.append(_GIT_DATE_CACHE[rp])
    return max(dates) if dates else fallback

DATE_BUILD = git_file_date("scripts/build.py")
DATE_PHASE4 = git_file_date("scripts/phase4_content.py")
DATE_PHASE5 = git_file_date("scripts/phase5_content.py")
DATE_ARTICLES = git_file_date("data/articles.json")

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
        "catalog_icon": "/assets/images/catalog-icons/chevrolet-gm-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/chevrolet-gm-control-arm-catalog.jpg",
        "catalog_icon_alt": "Chevrolet, Buick, Cadillac & GMC (GM) Forged Aluminum Lower Control Arm Series — Zhejiang MingTu IATF 16949 Factory Showcase",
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
        "catalog_icon": "/assets/images/catalog-icons/ford-lincoln-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/ford-lincoln-control-arm-catalog.jpg",
        "catalog_icon_alt": "Ford, Lincoln & Mazda Heavy-Duty Forged Suspension Control Arm Series (Explorer, Focus, Mondeo, F-150, Lincoln MKZ) — Zhejiang MingTu IATF 16949 Factory Showcase",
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
        "catalog_icon": "/assets/images/catalog-icons/japanese-car-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/japanese-car-control-arm-catalog.jpg",
        "catalog_icon_alt": "Japanese Car Forged Aluminum Lower Control Arm Series (Toyota, Honda, Nissan, Lexus, Infiniti, Subaru) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "hyundai-and-kia-suspension-parts": {
        "models": "Hyundai Sonata, Santa Fe, Tucson, Kia Sorento, Sportage, Genesis GV80/G80",
        "photo": "home-supplier-1",
        "catalog_icon": "/assets/images/catalog-icons/hyundai-kia-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/hyundai-kia-control-arm-catalog.jpg",
        "catalog_icon_alt": "Hyundai, Kia & Genesis Forged Aluminum Multi-Link Suspension Control Arm Kit (Sonata, Santa Fe, Sorento, Genesis G80/GV80) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "land-rover-jaguar-suspension-parts": {
        "models": "Range Rover, Range Rover Sport, Evoque, Velar, Discovery, Defender, Jaguar XE, XF, XJ, F-Pace, E-Pace",
        "photo": "products-1",
        "catalog_icon": "/assets/images/catalog-icons/land-rover-jaguar-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/land-rover-jaguar-control-arm-catalog.jpg",
        "catalog_icon_alt": "Land Rover & Jaguar Forged Aluminum Multi-Link Suspension Control Arm Kit (Range Rover, Discovery, Defender, Jaguar XF/XE/F-Pace) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "volvo-suspension-parts": {
        "models": "Volvo S60, S80, S90/V90, V40, V70, XC40, XC60, XC70, XC90",
        "photo": "products-2",
        "catalog_icon": "/assets/images/catalog-icons/volvo-control-arm-catalog.webp",
        "catalog_icon_og": "/assets/images/catalog-icons/volvo-control-arm-catalog.jpg",
        "catalog_icon_alt": "Volvo Forged Aluminum 8-Piece Suspension Control Arm Series (S60, S80, S90, XC40, XC60, XC90) — Zhejiang MingTu IATF 16949 Factory Showcase",
    },
    "chinese-ev-suspension-parts": {
        "models": "BYD, Chery (Tiggo/Jetour/Arrizo), NIO, Xpeng, Geely, Dongfeng Aeolus, JAC, Changan, BAIC, Wuling & 2026 Zeekr/Li Auto/Hongqi",
        "photo": "news-4",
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
    "chinese-ev-suspension-parts": "chinese-cars",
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
    """Assign deterministic collision-free /parts/{brand}/{slug}/ URLs to all online SKUs and persist to JSON."""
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
            primary_oe = oes[0] if oes else ""
            mt_clean = str(r.get("mt") or "").strip()
            if mt_clean:
                base_slug = slugify(mt_clean)
            elif primary_oe:
                base_slug = slugify(primary_oe)
            else:
                app_toks = [t for t in re.split(r"[^a-z0-9]+", str(r.get("app") or r.get("brand") or "").lower()) if t][:4]
                item_tok = slugify(r.get("item") or "part")
                desc_toks = [t for t in re.split(r"[^a-z0-9]+", str(r.get("desc") or "").lower()) if t in ("front", "rear", "upper", "lower", "lh", "rh", "outer", "inner")][:3]
                base_slug = slugify("-".join(app_toks + [item_tok] + desc_toks)) or f"sku-{idx + 1}"
            url = f"/parts/{bshort}/{base_slug}/"
            if url in used_urls:
                extra_key = slugify(primary_oe) if (primary_oe and slugify(primary_oe) != base_slug) else slugify(
                    f"{r.get('app', '')[:24]}-{r.get('item', '')}-{r.get('desc', '')[:18]}"
                )
                alt_slug = f"{base_slug}-{extra_key}" if extra_key else base_slug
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
    lang="en",
):
    is_es = (lang == "es")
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

    hreflang_tags = ""
    en_alt = None
    es_alt = None
    if canonical_path in EN_TO_ES:
        en_alt = canonical_path
        es_alt = EN_TO_ES[canonical_path]
    elif canonical_path in ES_TO_EN:
        es_alt = canonical_path
        en_alt = ES_TO_EN[canonical_path]
    if en_alt and es_alt:
        hreflang_tags = (
            f'\n  <link rel="alternate" hreflang="en" href="{SITE_URL}{en_alt}" />'
            f'\n  <link rel="alternate" hreflang="es" href="{SITE_URL}{es_alt}" />'
            f'\n  <link rel="alternate" hreflang="x-default" href="{SITE_URL}{en_alt}" />'
        )

    switch_to_en = en_alt or "/"
    switch_to_es = es_alt or "/es/"
    if is_es:
        lang_switch_html = (
            f'<span class="lang-switch" aria-label="Cambiar idioma">'
            f'<a href="{switch_to_en}" hreflang="en">EN</a>'
            f'<span class="active" aria-current="true">ES</span>'
            f'</span>'
        )
        mobile_lang_html = f'<a href="{switch_to_en}" hreflang="en" style="color:var(--brand-text); font-weight:700;">Switch to English (EN) &rarr;</a>'
    else:
        lang_switch_html = (
            f'<span class="lang-switch" aria-label="Language switcher">'
            f'<span class="active" aria-current="true">EN</span>'
            f'<a href="{switch_to_es}" hreflang="es">ES</a>'
            f'</span>'
        )
        mobile_lang_html = f'<a href="{switch_to_es}" hreflang="es" style="color:var(--brand-text); font-weight:700;">Versi&oacute;n en Espa&ntilde;ol (ES) &rarr;</a>'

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
                "availableLanguage": ["English", "Spanish", "Chinese"],
            },
            {
                "@type": "ContactPoint",
                "contactType": "customer support",
                "name": "Zhejiang MingTu Factory Sales Desk",
                "email": "sarah@zjmingtu.com",
                "telephone": "+86-577-66751198",
                "areaServed": "Worldwide",
                "availableLanguage": ["English", "Spanish", "Chinese"],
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
        for b in CATALOG_SUMMARY if b["slug"] != "chinese-ev-suspension-parts"
    )
    mobile_brand_links = "\n".join(
        f'<a class="mobile-sub" href="/products/{b["slug"]}/">{esc(b["brand"])} ({b["count"]})</a>'
        for b in CATALOG_SUMMARY if b["slug"] != "chinese-ev-suspension-parts"
    )
    ch_ev_cnt = next((b["count"] for b in CATALOG_SUMMARY if b["slug"] == "chinese-ev-suspension-parts"), 726)

    def nav_cls(key):
        return "nav-link active" if active_nav == key else "nav-link"

    fonts_href = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Montserrat:wght@600;700;800&display=swap"

    if is_es:
        topbar_cert = "<strong>IATF 16949:2016</strong> F&aacute;brica de Brazos de Control"
        brand_home_href = "/es/"
        brand_sub_txt = "Fabricante de Brazos Forjados"
        main_nav_html = f"""
      <nav class="main-nav" aria-label="Navegaci&oacute;n Principal">
        <div class="nav-item"><a class="{nav_cls('home')}" href="/es/">Inicio</a></div>
        <div class="nav-item">
          <a class="{nav_cls('products')}" href="/es/productos/">
            Productos
            <svg class="nav-chevron" viewBox="0 0 12 12" fill="none"><path d="M2.5 4.5L6 8l3.5-3.5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>
          </a>
          <div class="nav-dropdown wide">
            <a href="/es/productos/" style="grid-column:1/-1; font-weight:700; color:var(--brand-text);">Cat&aacute;logo Completo ({TOTAL_SKUS:,} SKUs en L&iacute;nea)</a>
            <a href="/es/productos/brazos-de-control/"><span>Brazos de Control</span><span class="dd-count">Tipo</span></a>
            <a href="/es/productos/bieletas-estabilizadoras/"><span>Bieletas Estabilizadoras</span><span class="dd-count">Tipo</span></a>
            <a href="/es/productos/rotulas-de-suspension/"><span>R&oacute;tulas de Suspensi&oacute;n</span><span class="dd-count">Tipo</span></a>
            <a href="/es/productos/terminales-de-direccion/"><span>Terminales de Direcci&oacute;n</span><span class="dd-count">Tipo</span></a>
            <a href="/es/productos/bujes-de-suspension/"><span>Bujes de Suspensi&oacute;n</span><span class="dd-count">Tipo</span></a>
            <a href="/es/productos/vehiculos-electricos-chinos/"><span>EV Chinos (BYD/Zeekr/NIO)</span><span class="dd-count">Nuevo</span></a>
            <a href="/es/productos/tesla/"><span>Tesla (Model 3/Y/S/X)</span><span class="dd-count">31</span></a>
            <a href="/es/productos/audi/"><span>Audi / VW / Porsche</span><span class="dd-count">351</span></a>
            <a href="/es/productos/bmw/"><span>BMW</span><span class="dd-count">262</span></a>
            <a href="/es/productos/mercedes/"><span>Mercedes-Benz</span><span class="dd-count">272</span></a>
          </div>
        </div>
        <div class="nav-item"><a class="{nav_cls('factory')}" href="/visit-mt-factory/">Planta (EN)</a></div>
        <div class="nav-item"><a class="{nav_cls('news')}" href="/guides/">Gu&iacute;as (EN)</a></div>
        <div class="nav-item"><a class="{nav_cls('contact')}" href="/es/contacto/">Contacto / RFQ</a></div>
      </nav>
        """
        header_rfq_lbl = "Lista RFQ"
        header_contact_href = "/es/contacto/"
        header_contact_lbl = "Cotizar"
        mobile_nav_html = f"""
      <a href="/es/">Inicio</a>
      <a href="/es/productos/">Cat&aacute;logo ({TOTAL_SKUS:,} SKUs en L&iacute;nea)</a>
      <a class="mobile-sub" href="/es/productos/brazos-de-control/">Brazos de Control</a>
      <a class="mobile-sub" href="/es/productos/bieletas-estabilizadoras/">Bieletas Estabilizadoras</a>
      <a class="mobile-sub" href="/es/productos/rotulas-de-suspension/">R&oacute;tulas de Suspensi&oacute;n</a>
      <a class="mobile-sub" href="/es/productos/terminales-de-direccion/">Terminales de Direcci&oacute;n</a>
      <a class="mobile-sub" href="/es/productos/bujes-de-suspension/">Bujes de Suspensi&oacute;n</a>
      <a class="mobile-sub" href="/es/productos/vehiculos-electricos-chinos/">EV Chinos (BYD/Zeekr/NIO)</a>
      <a class="mobile-sub" href="/es/productos/tesla/">Tesla (31)</a>
      <a class="mobile-sub" href="/es/productos/audi/">Audi / VW / Porsche (351)</a>
      <a class="mobile-sub" href="/es/productos/bmw/">BMW (262)</a>
      <a class="mobile-sub" href="/es/productos/mercedes/">Mercedes-Benz (272)</a>
      <a href="/es/contacto/">Contacto / Solicitar Cotizaci&oacute;n</a>
      {mobile_lang_html}
        """
        footer_desc = "Fabricante certificado IATF 16949:2016 especializado en m&aacute;s de 7,000 SKUs de brazos de control de aluminio forjado, bieletas, r&oacute;tulas, terminales y bujes desde 2015."
        footer_col1_title = "L&iacute;neas de Producto"
        footer_col1_links = """
            <li><a href="/es/productos/">Cat&aacute;logo General de Suspensi&oacute;n</a></li>
            <li><a href="/es/productos/brazos-de-control/">Brazos de Control Forjados</a></li>
            <li><a href="/es/productos/bieletas-estabilizadoras/">Bieletas Estabilizadoras</a></li>
            <li><a href="/es/productos/rotulas-de-suspension/">R&oacute;tulas de Suspensi&oacute;n</a></li>
            <li><a href="/es/productos/terminales-de-direccion/">Terminales de Direcci&oacute;n</a></li>
            <li><a href="/es/productos/bujes-de-suspension/">Bujes de Suspensi&oacute;n</a></li>
            <li><a href="/es/productos/vehiculos-electricos-chinos/">EV Chinos (BYD/Zeekr/NIO/Hongqi)</a></li>
        """
        footer_col2_title = "Marcas y Empresa"
        footer_col2_links = f"""
            <li><a href="/es/productos/tesla/">Suspensi&oacute;n Tesla (Model 3/Y/S/X)</a></li>
            <li><a href="/es/productos/audi/">Suspensi&oacute;n Audi / VW / Porsche</a></li>
            <li><a href="/es/productos/bmw/">Suspensi&oacute;n BMW</a></li>
            <li><a href="/es/productos/mercedes/">Suspensi&oacute;n Mercedes-Benz</a></li>
            <li><a href="/oe-index/">&Iacute;ndice OE Completo (EN)</a></li>
            <li><a href="/es/contacto/">Solicitar Cotizaci&oacute;n (RFQ)</a></li>
            <li><a href="{switch_to_en}" hreflang="en">English Version (EN)</a></li>
        """
        footer_col3_title = "Contacto Directo de F&aacute;brica"
        drawer_title = "Tu Lista de Cotizaci&oacute;n (RFQ)"
        drawer_send_lbl = "Enviar RFQ por Correo"
        drawer_full_href = "/es/contacto/"
        drawer_full_lbl = "Formulario Completo"
        drawer_clear_lbl = "Limpiar"
        sticky_rfq_lbl = "Solicitar Cotizaci&oacute;n"
    else:
        topbar_cert = "<strong>IATF 16949:2016</strong> Forged Control Arm Factory"
        brand_home_href = "/"
        brand_sub_txt = "Forged Control Arm Manufacturer"
        main_nav_html = f"""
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
            <a href="/products/" style="grid-column:1/-1; font-weight:700; color:var(--brand-text);">All {TOTAL_SKUS:,} Online SKUs (Global Search)</a>
            <a href="/products/control-arms/"><span>Forged Control Arms</span><span class="dd-count">Type</span></a>
            <a href="/products/stabilizer-links/"><span>Stabilizer Links</span><span class="dd-count">Type</span></a>
            <a href="/products/ball-joints/"><span>Ball Joints</span><span class="dd-count">Type</span></a>
            <a href="/products/tie-rod-ends/"><span>Tie Rod &amp; Rack Ends</span><span class="dd-count">Type</span></a>
            <a href="/products/bushings/"><span>Control Arm Bushings</span><span class="dd-count">Type</span></a>
            <a href="/products/chinese-ev-suspension-parts/"><span>Chinese Cars &amp; EVs</span><span class="dd-count">{ch_ev_cnt}</span></a>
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
            <a href="/guides/">Engineering &amp; Sourcing Guides</a>
            <a href="/industry-news/mt-events/">MT Events &amp; Trade Shows</a>
            <a href="/industry-news/blog/">Engineering Blog</a>
          </div>
        </div>
      </nav>
        """
        header_rfq_lbl = "RFQ List"
        header_contact_href = "/contact-us-now/"
        header_contact_lbl = "Contact Us"
        mobile_nav_html = f"""
      <a href="/">Home</a>
      <a href="/about-us/">About Us</a>
      <a href="/visit-mt-factory/">Visit MT Factory</a>
      <a class="mobile-sub" href="/visit-mt-factory/manufacturing-process/">Manufacturing Process</a>
      <a class="mobile-sub" href="/visit-mt-factory/quality-gate/">Quality Gate &amp; Lab</a>
      <a href="/products/">Products ({TOTAL_SKUS:,} Searchable SKUs)</a>
      <a class="mobile-sub" href="/products/control-arms/">Forged Control Arms</a>
      <a class="mobile-sub" href="/products/stabilizer-links/">Stabilizer Links</a>
      <a class="mobile-sub" href="/products/ball-joints/">Ball Joints</a>
      <a class="mobile-sub" href="/products/tie-rod-ends/">Tie Rod &amp; Rack Ends</a>
      <a class="mobile-sub" href="/products/bushings/">Control Arm Bushings</a>
      <a class="mobile-sub" href="/products/chinese-ev-suspension-parts/">Chinese Cars &amp; EVs ({ch_ev_cnt})</a>
      {mobile_brand_links}
      <a href="/faqs/">FAQs</a>
      <a href="/guides/">Engineering &amp; Sourcing Guides</a>
      <a href="/industry-news/">Industry News</a>
      <a class="mobile-sub" href="/industry-news/mt-events/">MT Events</a>
      <a class="mobile-sub" href="/industry-news/blog/">Engineering Blog</a>
      <a href="/contact-us-now/">Contact Us / Request Quote</a>
      {mobile_lang_html}
        """
        footer_desc = "Specializing in 7,000+ SKUs of precision forged aluminum control arms, stabilizer links, ball joints, tie rod ends, and bushings for global Tier-1 and aftermarket brands since 2015."
        footer_col1_title = "Product Lines"
        footer_col1_links = """
            <li><a href="/products/">All Suspension &amp; Steering Parts</a></li>
            <li><a href="/products/control-arms/">Forged Control Arms</a></li>
            <li><a href="/products/stabilizer-links/">Stabilizer Links</a></li>
            <li><a href="/products/ball-joints/">Suspension Ball Joints</a></li>
            <li><a href="/products/tie-rod-ends/">Tie Rod &amp; Rack Ends</a></li>
            <li><a href="/products/bushings/">Control Arm Bushings</a></li>
            <li><a href="/products/chinese-ev-suspension-parts/">Chinese EV (BYD / Zeekr / NIO / Hongqi)</a></li>
            <li><a href="/oe-index/">OE Number Index (0&ndash;9 &amp; A&ndash;Z)</a></li>
        """
        footer_col2_title = "Company &amp; Guides"
        footer_col2_links = f"""
            <li><a href="/about-us/">About MingTu</a></li>
            <li><a href="/visit-mt-factory/manufacturing-process/">Manufacturing Process</a></li>
            <li><a href="/visit-mt-factory/quality-gate/">Quality Gate &amp; Lab</a></li>
            <li><a href="/guides/">Engineering &amp; Sourcing Guides</a></li>
            <li><a href="/faqs/">Technical &amp; Export FAQs</a></li>
            <li><a href="/industry-news/">Industry News &amp; Events</a></li>
            <li><a href="/products/land-rover-jaguar-suspension-parts/">Land Rover &amp; Jaguar Parts</a></li>
            <li><a href="/products/volvo-suspension-parts/">Volvo Suspension Parts</a></li>
            <li><a href="/es/" hreflang="es">Espa&ntilde;ol (ES)</a></li>
            <li><a href="/contact-us-now/">Request a Quote (RFQ)</a></li>
        """
        footer_col3_title = "Direct Factory Contact"
        drawer_title = "Your RFQ Quote List"
        drawer_send_lbl = "Send RFQ via Email"
        drawer_full_href = "/contact-us-now/"
        drawer_full_lbl = "Full Form"
        drawer_clear_lbl = "Clear"
        sticky_rfq_lbl = "Get a Quote"

    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />{robots_tag}
  <link rel="canonical" href="{esc(canonical)}" />{hreflang_tags}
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
  <a class="skip-link" href="#main-content">{'Saltar al contenido principal' if is_es else 'Skip to main content'}</a>
  <div class="topbar">
    <div class="container topbar-inner">
      <div class="topbar-left">
        <span class="topbar-cert">{topbar_cert}</span>
        <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a>
        <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a>
        <a href="https://wa.me/8613587992001" target="_blank" rel="noopener">WA: +86-13587992001</a>
      </div>
      <div class="topbar-right">
        <a href="tel:+8657766751198">Tel: +86-577-66751198</a>
        {lang_switch_html}
        <a class="topbar-icon-link" href="https://www.youtube.com/@forgedcontrolarm" target="_blank" rel="noopener" aria-label="YouTube" title="YouTube"><svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.5 12 3.5 12 3.5s-7.5 0-9.4.6A3 3 0 0 0 .5 6.2 31.4 31.4 0 0 0 0 12a31.4 31.4 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.6 9.4.6 9.4.6s7.5 0 9.4-.6a3 3 0 0 0 2.1-2.1A31.4 31.4 0 0 0 24 12a31.4 31.4 0 0 0-.5-5.8zM9.6 15.6V8.4l6.3 3.6-6.3 3.6z"/></svg></a>
        <a class="topbar-icon-link" href="https://www.facebook.com/profile.php?id=61586717186320" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook"><svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M22 12a10 10 0 1 0-11.6 9.9v-7h-2.3V12h2.3V9.8c0-2.3 1.4-3.6 3.5-3.6 1 0 2 .2 2 .2v2.2h-1.1c-1.1 0-1.5.7-1.5 1.4V12h2.5l-.4 2.9h-2.1v7A10 10 0 0 0 22 12z"/></svg></a>
      </div>
    </div>
  </div>

  <header class="site-header">
    <div class="container header-inner">
      <a class="brand-link" href="{brand_home_href}" aria-label="Zhejiang MingTu Auto Parts Home">
        <span class="brand-logo-wrap">
          <img src="{img_src('logo')}" alt="Zhejiang MingTu Auto Parts MT Logo" width="32" height="23" decoding="async" />
        </span>
        <span class="brand-text">
          <span class="brand-name">Zhejiang MingTu (MT)</span>
          <span class="brand-sub">{brand_sub_txt}</span>
        </span>
      </a>

      {main_nav_html}

      <div class="header-actions">
        <button type="button" class="quote-btn" data-open-quote aria-label="Open RFQ Quote List">
          {header_rfq_lbl} <span class="quote-count" data-quote-count>0</span>
        </button>
        <a class="btn btn-primary btn-sm" href="{header_contact_href}">{header_contact_lbl}</a>
        <button type="button" id="mobile-menu-toggle" class="mobile-menu-btn" aria-expanded="false" aria-label="Toggle Menu">
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>
        </button>
      </div>
    </div>

    <div id="mobile-nav" class="mobile-nav" aria-label="Mobile Navigation">
      {mobile_nav_html}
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
            {footer_desc}
          </p>
        </div>

        <div>
          <div class="footer-heading">{footer_col1_title}</div>
          <ul class="footer-links">
            {footer_col1_links}
          </ul>
        </div>

        <div>
          <div class="footer-heading">{footer_col2_title}</div>
          <ul class="footer-links">
            {footer_col2_links}
          </ul>
        </div>

        <div>
          <div class="footer-heading">{footer_col3_title}</div>
          <ul class="footer-links">
            <li>No.655, Dongyi Rd., Nanbing Street, Ruian City, Zhejiang, China</li>
            <li><a href="tel:+8657766751198">Tel: +86-577-66751198 / 66751197</a></li>
            <li><a href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp: +86-13587992001</a></li>
            <li>Email: <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a></li>
            <li>Alt Email: <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a></li>
            <li style="display:flex; gap:14px; margin-top:6px;">
              <a href="https://www.youtube.com/@forgedcontrolarm" target="_blank" rel="noopener" style="color:#FFB088; font-weight:600;">YouTube</a>
              <a href="https://www.facebook.com/profile.php?id=61586717186320" target="_blank" rel="noopener" style="color:#FFB088; font-weight:600;">Facebook</a>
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

  <!-- Sticky Mobile Get-a-Quote Bar -->
  <div class="mobile-sticky-rfq" role="region" aria-label="Quick RFQ Actions">
    <button type="button" class="btn btn-primary" data-open-quote>
      <span>{sticky_rfq_lbl} (<span data-quote-count>0</span>)</span>
    </button>
    <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp</a>
  </div>

  <!-- RFQ Quote Cart Drawer -->
  <div id="quote-drawer-backdrop" class="drawer-backdrop"></div>
  <aside id="quote-drawer" class="quote-drawer" aria-label="RFQ Quote List">
    <div class="drawer-header">
      <div>
        <h3 style="margin:0; font-size:17px;">{drawer_title}</h3>
        <div style="font-size:12px; color:var(--ink-500);">To: sarah@controlarmcn.com (CC: sarah@zjmingtu.com)</div>
      </div>
      <button type="button" id="quote-drawer-close" class="quote-remove" aria-label="Close drawer">&times;</button>
    </div>
    <div id="quote-drawer-items" class="drawer-body"></div>
    <div class="drawer-footer">
      <form id="drawer-rfq-form" class="drawer-rfq-form">
        <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;" aria-hidden="true" />
        <div class="drawer-form-row">
          <input id="drawer-name" type="text" class="input drawer-input" required placeholder="{'Tu Nombre *' if is_es else 'Your Name *'}" aria-label="Your Name" />
          <input id="drawer-email" type="email" class="input drawer-input" required placeholder="{'Correo Empresarial *' if is_es else 'Business Email *'}" aria-label="Business Email" />
        </div>
        <div class="drawer-form-row">
          <input id="drawer-company" type="text" class="input drawer-input" placeholder="{'Empresa / País' if is_es else 'Company / Country'}" aria-label="Company or Country" />
          <input id="drawer-phone" type="tel" class="input drawer-input" placeholder="{'WhatsApp / Teléfono' if is_es else 'WhatsApp / Phone'}" aria-label="WhatsApp or Phone" />
        </div>
        <div id="drawer-rfq-status" class="rfq-status" role="status" aria-live="polite"></div>
        <button type="submit" id="drawer-email-rfq" class="btn btn-primary" style="width:100%;">{drawer_send_lbl}</button>
      </form>
      <div class="drawer-secondary-actions">
        <a id="drawer-wa-rfq" class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener" style="flex:1;">WhatsApp</a>
        <a href="{drawer_full_href}" class="btn btn-outline btn-sm">{drawer_full_lbl}</a>
        <button type="button" id="quote-drawer-clear" class="btn btn-outline btn-sm">{drawer_clear_lbl}</button>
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

def render_catalog_widget(src_json, brand_label, is_global=False, eager=False):
    brand_filter_html = (
        '<select id="catalog-brand-filter" class="select" aria-label="Filter by vehicle brand"><option value="">All Vehicle Brands</option></select>'
        if is_global
        else ""
    )
    brand_th = "<th>Brand</th>" if is_global else ""
    versioned_src = asset_url(src_json)
    return f"""
    <div id="mt-catalog-app" data-src="{esc(versioned_src)}" data-brand="{esc(brand_label)}" data-global="{'true' if is_global else 'false'}" data-eager="{'true' if eager else 'false'}">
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
# PHASE 5 TRUST & CONVERSION COMPONENTS (EN & ES)
# ==========================================================================
def render_trust_strip(lang="en"):
    is_es = (lang == "es")
    export_pill = (
        "Exportado a 35+ Pa&iacute;ses en 6 Regiones"
        if is_es
        else "Exported to 35+ Countries Worldwide"
    )
    since_lbl = "Desde 2015 &bull; Planta 30,000 m&sup2;" if is_es else "Since 2015 &bull; 30,000 m&sup2; Plant"
    cert1 = "IATF 16949:2016 (NQA #0559540 — Ver Certificado)" if is_es else "IATF 16949:2016 (NQA #0559540 — View Scan)"
    cert2 = "ISO 14001:2015 (Ver Certificado)" if is_es else "ISO 14001:2015 (View Scan)"
    cert3 = "ISO 45001:2018 (Ver Certificado)" if is_es else "ISO 45001:2018 (View Scan)"
    regions = EXPORT_REGIONS_ES if is_es else EXPORT_REGIONS_EN
    regions_html = "\n".join(
        f'<div class="export-region-item"><strong>{esc(rname)}</strong><span>{esc(countries)}</span></div>'
        for rname, countries in regions
    )
    export_box_title = (
        "Exportamos a M&aacute;s de 35 Pa&iacute;ses en 6 Regiones"
        if is_es
        else "Exported to 35+ Countries Across 6 Regions"
    )
    export_box_sub = (
        "FOB Ningbo / Shanghai / Guangzhou &bull; CIF &bull; DDP &bull; EXW"
        if is_es
        else "Global B2B Distribution &bull; FOB / CIF / DDP / EXW"
    )
    booths = [
        ("news-1", "Automechanika Shanghai — Booth Hall 3, K67", "Automechanika Shanghai (Hall 3, K67)"),
        ("news-2", "Automechanika Frankfurt — Booth 10.1 E83", "Automechanika Frankfurt (10.1 E83)"),
        ("event-1", "Zhejiang MingTu International Trade Show Booth", "Automechanika Global Exhibit"),
        ("event-2", "Zhejiang MingTu Forged Control Arm Booth Display", "Forged Aluminum Series Showcase"),
    ]
    booth_html = "\n".join(
        f'<div class="booth-tile">{img_tag(k, alt)}<div class="booth-cap">{esc(cap)}</div></div>'
        for k, alt, cap in booths
    )
    return f"""
    <section class="trust-strip" aria-label="{'Certificaciones y Ferias Internacionales' if is_es else 'Certifications and Trade Show Trust Strip'}">
      <div class="container">
        <div class="trust-badges-row">
          <a class="cert-badge-link" href="{img_src('home-cert-1')}" target="_blank" rel="noopener">
            <span class="cert-badge-dot" aria-hidden="true"></span>
            <span>{cert1}</span>
          </a>
          <a class="cert-badge-link" href="{img_src('home-supplier-1')}" target="_blank" rel="noopener">
            <span class="cert-badge-dot" aria-hidden="true"></span>
            <span>{cert2}</span>
          </a>
          <a class="cert-badge-link" href="{img_src('home-quality-1')}" target="_blank" rel="noopener">
            <span class="cert-badge-dot" aria-hidden="true"></span>
            <span>{cert3}</span>
          </a>
          <span class="trust-pill-meta"><strong>{since_lbl}</strong></span>
          <span class="trust-pill-meta trust-pill-verified">{export_pill}</span>
        </div>
        <div class="export-markets-box">
          <div class="export-markets-head">
            <span class="export-markets-title">{export_box_title}</span>
            <span class="export-markets-sub">{export_box_sub}</span>
          </div>
          <div class="export-regions-grid">
            {regions_html}
          </div>
        </div>
        <div class="booth-strip">
          {booth_html}
        </div>
      </div>
    </section>
    """

def render_why_mingtu_table(lang="en"):
    is_es = (lang == "es")
    rows = WHY_MINGTU_ROWS_ES if is_es else WHY_MINGTU_ROWS_EN
    tr_html = "\n".join(
        f'<tr>'
        f'<td><strong>{esc(crit)}</strong></td>'
        f'<td class="col-mingtu-cell"><span class="compare-check" aria-hidden="true">&#10003;</span>{esc(mt_val)}</td>'
        f'<td><span class="compare-cross" aria-hidden="true">&#9888;</span>{esc(tr_val)}</td>'
        f'</tr>'
        for crit, mt_val, tr_val in rows
    )
    return f"""
    <section class="section" id="why-mingtu">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">{'Ventaja Directa de Fábrica' if is_es else 'Direct Factory vs. Trading Middlemen'}</span>
          <h2>{'¿Por Qué Elegir a Zhejiang MingTu Frente a Intermediarios Comerciales?' if is_es else 'Why MingTu vs. Typical Export Traders'}</h2>
          <p>{'Controle la metalurgia, los plazos de entrega y su tasa de garantías comprando directamente al fabricante certificado IATF 16949.' if is_es else 'Control metallurgy, delivery schedules, and warranty claims by sourcing directly from an audited IATF 16949 forging manufacturer.'}</p>
        </div>
        <div class="table-wrap">
          <table class="compare-table">
            <thead>
              <tr>
                <th>{'Criterio Técnico y Comercial' if is_es else 'Manufacturing &amp; Quality Pillar'}</th>
                <th class="col-mingtu">Zhejiang MingTu ({'Fábrica Directa' if is_es else 'Direct Factory'})</th>
                <th>{'Intermediarios / Traders Típicos' if is_es else 'Typical Export Traders / Brokers'}</th>
              </tr>
            </thead>
            <tbody>{tr_html}</tbody>
          </table>
        </div>
      </div>
    </section>
    """

def render_testimonials_and_cases(lang="en"):
    is_es = (lang == "es")
    t_items = TESTIMONIALS_ES if is_es else TESTIMONIALS_EN
    t_cards = "\n".join(f"""
    <article class="testimonial-card">
      <div>
        <span class="placeholder-notice">{esc(t['tag'])}</span>
        <p style="margin-top:12px; font-size:14.5px; color:var(--ink-800); line-height:1.7;">&ldquo;{esc(t['quote'])}&rdquo;</p>
      </div>
      <div style="font-size:13px; font-weight:700; color:var(--ink-600); border-top:1px solid var(--border); padding-top:10px;">{esc(t['author'])}</div>
    </article>
    """ for t in t_items)

    cases_html = ""
    if not is_es:
        c_cards = []
        for c in CASE_STUDIES_EN:
            m_html = "".join(f'<div><span style="color:var(--ink-500);">{esc(k)}</span><strong>{esc(v)}</strong></div>' for k, v in c["metrics"])
            c_cards.append(f"""
            <article class="case-study-card">
              <div>
                <span class="placeholder-notice">{esc(c['label'])}</span>
                <h3 style="margin:10px 0 8px; font-size:16px;">{esc(c['title'])}</h3>
                <div class="case-metrics">{m_html}</div>
                <p style="margin:12px 0 0; font-size:13.5px; color:var(--ink-600);">{esc(c['summary'])}</p>
              </div>
            </article>
            """)
        cases_html = f"""
        <div class="section-header" style="margin-top:48px; margin-bottom:20px;">
          <span class="section-eyebrow">B2B Supply Case Studies (Verified Metrics Pending)</span>
          <h2>Long-Term Distributor &amp; OEM Program Snapshots</h2>
        </div>
        <div class="grid-3">{''.join(c_cards)}</div>
        """

    return f"""
    <section class="section section-alt" id="testimonials">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">{'Respaldo B2B Internacional (Espacios Reservados para Testimonios Reales)' if is_es else 'Global B2B Distributor Feedback (Placeholders Pending Real Quotes)'}</span>
          <h2>{'Lo Que Dicen Nuestros Socios Distribuidores' if is_es else 'Trusted by International Aftermarket Distributors'}</h2>
          <p>{'Los testimonios y métricas verificadas de clientes reales serán confirmados directamente por nuestro equipo de exportación — nunca publicamos cifras inventadas.' if is_es else 'Verified customer quotes and program metrics will be populated directly from confirmed distributor partners — we never publish fabricated testimonials or numbers.'}</p>
        </div>
        <div class="grid-3">{t_cards}</div>
        {cases_html}
      </div>
    </section>
    """

def render_gated_catalog_section(lang="en", section_id="download-catalog"):
    is_es = (lang == "es")
    fid = f"gated-{section_id}"
    return f"""
    <section class="section" id="{esc(section_id)}">
      <div class="container">
        <div class="gated-catalog-card">
          <div style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:flex-start; gap:16px;">
            <div style="max-width:680px;">
              <span class="geo-tldr-label">{'Descarga Gratuita B2B • Catálogo PDF 2026 + Exportación CSV' if is_es else 'Free B2B Download • 2026 Master PDF Catalog + Full CSV Export'}</span>
              <h2 style="margin:0 0 8px;">{'Descargue el Catálogo Maestro PDF 2026 (7,000+ SKUs)' if is_es else 'Download Our 2026 Master PDF Suspension Catalog'}</h2>
              <p style="margin:0; font-size:14.5px;">{'Ingrese su nombre, correo empresarial y país para desbloquear de inmediato nuestro catálogo PDF de capacidades y referencias cruzadas OE (sin precios públicos; cotización personalizada enviada a su correo por Sarah Song).' if is_es else 'Enter your name, business email, and country to immediately unlock our 2026 Master PDF Catalog Summary and notify Sarah Song for full 7,000+ SKU Excel availability &amp; container pricing.'}</p>
            </div>
            <a class="btn btn-outline-light btn-sm" href="/assets/docs/MingTu-Online-Catalog-{TOTAL_SKUS}-SKUs.csv" download="MingTu-Online-Catalog-{TOTAL_SKUS}-SKUs.csv" data-full-csv-download data-sku-count="{TOTAL_SKUS}">
              {f'Exportar CSV Completo ({TOTAL_SKUS:,} SKUs)' if is_es else f'Download Full CSV ({TOTAL_SKUS:,} SKUs)'}
            </a>
          </div>

          <form class="gated-form-grid" data-gated-catalog-form data-pdf-url="/assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf">
            <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;" aria-hidden="true" />
            <div>
              <label for="{fid}-name">{'Nombre Completo *' if is_es else 'Full Name *'}</label>
              <input id="{fid}-name" name="name" type="text" class="input" required placeholder="{'Ej. Carlos Méndez' if is_es else 'e.g. Michael Weber'}" />
            </div>
            <div>
              <label for="{fid}-email">{'Correo Empresarial *' if is_es else 'Business Email *'}</label>
              <input id="{fid}-email" name="email" type="email" class="input" required placeholder="{'compras@empresa.com' if is_es else 'buyer@company.com'}" />
            </div>
            <div>
              <label for="{fid}-country">{'País / Mercado *' if is_es else 'Country / Market *'}</label>
              <input id="{fid}-country" name="country" type="text" class="input" required placeholder="{'Ej. México, España, EE. UU.' if is_es else 'e.g. USA, Germany, Mexico, UAE'}" />
            </div>
            <button type="submit" class="btn btn-primary" style="height:44px;">{'Desbloquear Catálogo PDF' if is_es else 'Unlock PDF Catalog'}</button>
          </form>

          <div class="rfq-status" data-gated-status role="status" aria-live="polite" style="margin-top:12px;"></div>
          <div class="gated-unlocked-box" data-gated-unlocked>
            <span><strong>{'Catálogo PDF 2026 Desbloqueado:' if is_es else '2026 Master PDF Catalog Unlocked:'}</strong> MingTu-Master-Suspension-Catalog-2026.pdf</span>
            <a class="btn btn-primary btn-sm" href="/assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf" download="MingTu-Master-Suspension-Catalog-2026.pdf">{'Descargar PDF Ahora' if is_es else 'Download PDF Now'}</a>
          </div>
        </div>
      </div>
    </section>
    """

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

    {render_trust_strip("en")}

    <section class="section">
      <div class="container">
        <div class="grid-2" style="align-items:center;">
          <div>
            <span class="section-eyebrow">About Us &bull; Zhejiang MingTu Auto Parts Co., Ltd.</span>
            <h2>Proven in China&rsquo;s Domestic Market, Trusted for Global Suspension Supply</h2>
            <p>
              We are a Chinese manufacturer whose business has grown from the domestic market. We already have a substantial business in China, and our products enjoy a strong reputation there, with agents established in major cities across the country.
            </p>
            <p>
              We believe this is an important indication of the reliability and consistency of our products. A factory that has served the Chinese domestic market for many years, with consistent quality and responsibility, has been tested by long-term local demand. By contrast, a factory that produces only for export may not always demonstrate the same level of quality consistency.
            </p>
            <p>
              Therefore, our existing presence in China also reflects the stability and reliability of our manufacturing. New and existing customers from all over the world are welcome to contact us with confidence.
            </p>
            <p>
              Founded in 2015 in Ruian, Zhejiang, China, <strong>Zhejiang MingTu Auto Parts Co., Ltd. (MT)</strong> operates a 30,000 m&sup2; facility integrating 650T&ndash;3,000T precision forging presses, over 40 sets of 4-axis and 5-axis CNC machining centers, in-house T6 heat treatment, and a full metallurgical lab operating strictly under <strong>IATF 16949:2016</strong> across 7,000+ SKUs of forged aluminum control arms, stabilizer links, ball joints, tie rod ends, and bushings.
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
          <div class="photo-tile">{img_tag('home-quality-1', 'ISO 45001:2018 Certificate — Zhejiang MingTu Auto Parts')}</div>
          <div class="photo-tile">{img_tag('home-supplier-1', 'ISO 14001:2015 Certificate — Zhejiang MingTu Auto Parts')}</div>
          <div class="photo-tile">{img_tag('home-cert-1', 'IATF 16949:2016 NQA Certificate — Zhejiang MingTu Auto Parts')}</div>
        </div>
      </div>
    </section>

    {render_why_mingtu_table("en")}

    {render_gated_catalog_section("en", "download-catalog")}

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
            <div class="card"><div class="card-body"><h3>Custom ODM / OEM R&amp;D</h3><p style="font-size:14px; margin:0;">Develop new forged control arms from your samples or 3D drawings in just 20&ndash;35 days first-article.</p></div></div>
            <div class="card"><div class="card-body"><h3>24-Month Warranty</h3><p style="font-size:14px; margin:0;">24-month or 100,000 km quality warranty against manufacturing defects with PPAP Level 3 support.</p></div></div>
            <div class="card"><div class="card-body"><h3>Global Export Logistics</h3><p style="font-size:14px; margin:0;">Experienced with FOB, CIF, DDP, and EXW shipments via Ningbo, Shanghai, and Guangzhou.</p></div></div>
          </div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="cta-band">
          <div>
            <span class="section-eyebrow" style="color:#FFB088;">Upgrade Your Suspension Supply Chain</span>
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
    is_about = (canonical_path == "/about-us/")
    home_title = (
        "About Zhejiang MingTu Auto Parts (MT) | Forged Control Arm Factory"
        if is_about
        else "Forged Aluminum Control Arms Manufacturer China | Zhejiang MingTu (MT)"
    )
    home_desc = (
        "About Zhejiang MingTu (founded 2015, Ruian, China): IATF 16949 forged control arm factory serving China's domestic market & 35+ export countries."
        if is_about
        else "IATF 16949 forged aluminum control arm factory in China (7,000+ SKUs). Stocked MOQ 1 carton, ODM 100 pcs arms / 200 pcs other parts, 24-mo warranty."
    )
    return render_layout(
        title=home_title,
        description=home_desc,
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
    mfg_desc = (
        "Tour Zhejiang MingTu's 30,000 m² IATF 16949 control arm plant in Ruian, China: 650T–3,000T forging presses, 40+ 4/5-axis CNC & in-house T6 lab."
        if canonical_path == "/visit-mt-factory/"
        else "Zhejiang MingTu's 6-stage forged control arm process: billet spectroscopy, FEA tooling, 650T–3,000T forging, T6 heat treatment, CNC & coating."
    )
    return render_layout(
        title=f"{page_title} | Zhejiang MingTu Auto Parts",
        description=mfg_desc,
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
    type_cards = []
    for pt in PRODUCT_TYPES:
        cnt = sum(1 for r in ALL_CATALOG_ROWS if r.get("item") in pt["item_matches"])
        type_cards.append(f"""
        <a class="brand-card" href="/products/{pt['slug']}/">
          <div class="brand-card-top">
            <h3>{esc(pt['name'])}</h3>
            <span class="sku-badge">{cnt:,} SKUs</span>
          </div>
          <p>{esc(pt['lead'])}</p>
          <span class="brand-card-cta">Explore {esc(pt['short_name'])} Specs &rarr;</span>
        </a>
        """)
    ch_ev_cnt = next((b["count"] for b in CATALOG_SUMMARY if b["slug"] == "chinese-ev-suspension-parts"), 726)
    type_cards.append(f"""
        <a class="brand-card" href="/products/chinese-ev-suspension-parts/">
          <div class="brand-card-top">
            <h3>Chinese Cars &amp; EV Suspension</h3>
            <span class="sku-badge">{ch_ev_cnt:,} SKUs</span>
          </div>
          <p>BYD, Chery (Tiggo/Jetour/Arrizo), NIO, Xpeng, Geely, Dongfeng Aeolus, JAC, Changan, BAIC &amp; Wuling — plus 2026 Zeekr, Li Auto &amp; Hongqi molds.</p>
          <span class="brand-card-cta">Explore Chinese Car Catalog &rarr;</span>
        </a>
    """)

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
          <span class="section-eyebrow">Browse by Component Type &amp; EV Program</span>
          <h2>5 Core Suspension Product Lines + Chinese EV Series</h2>
        </div>
        <div class="grid-3">
          {''.join(type_cards)}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Browse by Vehicle Brand</span>
          <h2>{len(CATALOG_SUMMARY)} Major Automotive Platforms</h2>
        </div>
        {render_brand_cards_grid()}
      </div>
    </section>

    <section class="section" id="global-search">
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

    {render_gated_catalog_section("en", "products-download-catalog")}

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
              <p>As part of our 7,000+ SKU catalog, Zhejiang MingTu manufactures OEM-spec control arms, stabilizer links, ball joints, tie rod ends, and bushings covering major {esc(brand)} passenger cars, SUVs, and commercial platforms. Every unit is built under our IATF 16949 quality system with &plusmn;0.02mm CNC accuracy and 24-month / 100,000 km warranty coverage.</p>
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
                    "url": f"{SITE_URL}{part_url}",
                    "name": f"{brand} {r['item']} OE {oe_primary or r['mt']} (MT {r['mt']})",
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
    elif brand_rows:
        # Pick up to 6 diverse featured SKUs (preferring named MT codes & control arms first)
        seen_apps = set()
        featured = []
        for r in brand_rows:
            if not r.get("mt") or not r.get("part_url"):
                continue
            app_k = str(r.get("app") or "")[:28]
            if app_k in seen_apps and len(featured) < 4:
                continue
            seen_apps.add(app_k)
            featured.append(r)
            if len(featured) >= 6:
                break
        if len(featured) < 6:
            for r in brand_rows:
                if r not in featured and r.get("part_url"):
                    featured.append(r)
                if len(featured) >= 6:
                    break
        feat_cards = []
        ld_items = []
        for idx, r in enumerate(featured, 1):
            oe_primary = re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
            mt_lbl = str(r.get("mt") or "").strip() or "On request"
            feat_cards.append(f"""
            <a class="part-related-card" href="{esc(r['part_url'])}">
              <div>
                <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
                  <span class="sku-badge">MT {esc(mt_lbl)}</span>
                  <span style="font-size:12px; color:var(--ink-500);">{esc(r.get('item'))}</span>
                </div>
                <div style="font-family:var(--font-mono); font-size:12.5px; font-weight:600; color:var(--ink-900); margin-bottom:4px; word-break:break-word;">OE: {esc(oe_primary)}</div>
                <div style="font-size:13px; color:var(--ink-700); margin-bottom:6px;">{esc(r.get('desc'))}</div>
                <div style="font-size:12.5px; color:var(--ink-500); margin-bottom:10px;">{esc(r.get('app'))}</div>
              </div>
              <span class="brand-card-cta">View Full Part Specs &rarr;</span>
            </a>
            """)
            ld_items.append({
                "@type": "ListItem",
                "position": idx,
                "url": f"{SITE_URL}{r['part_url']}",
                "name": f"{brand} {r.get('item')} OE {oe_primary} (MT {mt_lbl})",
            })
        seo_gallery_section = f"""
        <section class="section section-alt" id="featured-sku-specs">
          <div class="container">
            <div class="section-header-row" style="margin-bottom:24px;">
              <div>
                <span class="section-eyebrow">Featured Technical Specification Sheets</span>
                <h2>Popular {esc(brand)} Suspension SKUs</h2>
              </div>
              <a class="btn btn-outline btn-sm" href="/oe-index/">Browse Full OE Index &rarr;</a>
            </div>
            <div class="grid-3">
              {''.join(feat_cards)}
            </div>
          </div>
        </section>
        """
        brand_json_ld = {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": f"{title} — Featured Part Specifications",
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
              <dd>MOQ 1 carton (stocked) &bull; ODM 100 pcs control arms / 200 pcs other parts &bull; 24-month / 100,000 km warranty</dd>
            </div>
            <div class="geo-fact-item">
              <dt>Global Export &amp; Sample OE Ref</dt>
              <dd>DDP, FOB, CIF &amp; EXW shipping to 35+ countries worldwide{f' &bull; Sample OE: {esc(top_oe_samples)}' if top_oe_samples else ''}</dd>
            </div>
          </dl>
        </div>
      </div>
    </section>
    """

    # Crawlable Brand -> Part Pages Internal Links grouped by component type (ready for future vehicle-model pages)
    ptype_url_map = {
        "Control Arm": ("Control Arms", "/products/control-arms/"),
        "Stabilizer Link": ("Stabilizer Links", "/products/stabilizer-links/"),
        "Ball Joint": ("Ball Joints", "/products/ball-joints/"),
        "Tie Rod End": ("Tie Rod Ends", "/products/tie-rod-ends/"),
        "Rack End": ("Rack Ends (Inner Tie Rods)", "/products/tie-rod-ends/"),
        "Tie Rod Assy": ("Tie Rod Assemblies", "/products/tie-rod-ends/"),
        "Bushing": ("Control Arm Bushings", "/products/bushings/"),
        "Bushing Kit": ("Bushing Kits", "/products/bushings/"),
    }
    type_order = ["Control Arm", "Stabilizer Link", "Ball Joint", "Tie Rod End", "Rack End", "Tie Rod Assy", "Bushing", "Bushing Kit"]
    grouped_rows = {}
    for r in brand_rows:
        it_key = str(r.get("item") or "Other").strip()
        grouped_rows.setdefault(it_key, []).append(r)
    ordered_types = [t for t in type_order if t in grouped_rows] + [t for t in grouped_rows if t not in type_order]
    type_groups_html = []
    for gidx, it_key in enumerate(ordered_types):
        grows = grouped_rows[it_key]
        plabel, plink = ptype_url_map.get(it_key, (it_key, "/products/"))
        chips = []
        for r in grows:
            pu = r.get("part_url")
            if not pu:
                continue
            oe1 = re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
            mt_lbl = str(r.get("mt") or "").strip()
            mt_short = mt_lbl.split("/")[0].strip() if mt_lbl else "On Request"
            chips.append(
                f'<a class="part-index-chip" href="{esc(pu)}" title="{esc(r.get("desc") or it_key)} — {esc(r.get("app") or brand)}">'
                f'<span class="part-index-chip-mt">MT {esc(mt_short)}</span>'
                f'<span class="part-index-chip-oe">OE {esc(oe1)}</span>'
                f'</a>'
            )
        open_attr = " open" if gidx == 0 else ""
        type_groups_html.append(f"""
        <details class="brand-type-group"{open_attr}>
          <summary>
            <span>{esc(brand)} {esc(plabel)}</span>
            <span class="brand-type-summary-meta">
              <span class="sku-badge">{len(grows)} SKUs</span>
              <a class="brand-type-guide-link" href="{esc(plink)}">{esc(plabel)} Guide &rarr;</a>
            </span>
          </summary>
          <div class="part-index-chips">{''.join(chips)}</div>
        </details>
        """)
    parts_by_type_section = f"""
    <section class="section" id="parts-by-type">
      <div class="container">
        <div class="section-header-row" style="margin-bottom:20px;">
          <div>
            <span class="section-eyebrow">Direct SKU Directory by Component Type</span>
            <h2>Browse All {count} {esc(brand)} Part Pages</h2>
            <p style="margin:0;">Every {esc(brand)} SKU grouped by part type with direct links to full technical specifications and OE cross-references.</p>
          </div>
          <a class="btn btn-outline btn-sm" href="/oe-index/">A&ndash;Z OE Index &rarr;</a>
        </div>
        <div class="brand-type-groups">
          {''.join(type_groups_html)}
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
            f"For stocked {brand} SKUs, Minimum Order Quantity (MOQ) is just 1 carton so importers and distributors can run low-risk trial orders. For custom ODM production runs, MOQ is 100 pcs for control arms and 200 pcs for tie rod ends, stabilizer links, bushings, and ball joints. Every part carries a 24-month or 100,000 km warranty against manufacturing defects.",
        ),
        (
            f"Are MingTu {brand} control arms compatible with OEM bushings and ball joints?",
            "Yes. Every forged aluminum control arm is CNC-machined to ±0.02mm on 4-axis and 5-axis centers for 1:1 OEM fitment with original bushings and ball joints, and is supplied pre-assembled with OE-spec or heavy-duty bushings on request.",
        ),
        (
            f"Do you offer DDP shipping and private labeling for {brand} suspension parts?",
            "Yes. Zhejiang MingTu supports DDP (door-to-door), FOB, CIF, and EXW shipping terms with full export and Certificate of Origin documentation to 35+ countries worldwide. Private-label laser etching, custom retail boxes, and barcode labels are available.",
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
                "copyrightNotice": "© Zhejiang MingTu Auto Parts Co., Ltd.",
                "license": f"{SITE_URL}/contact-us-now/",
                "acquireLicensePage": f"{SITE_URL}/contact-us-now/",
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

    {parts_by_type_section}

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
    b_desc = f"{title}: {count} OE-matched SKUs{f' ({len(photo_rows)} photos)' if photo_rows else ''}. IATF 16949 factory, ODM MOQ 100 pcs arms / 200 pcs other parts, 24-mo warranty."
    if len(b_desc) > 155:
        b_desc = f"{title}: {count} OE SKUs. IATF 16949 factory, ODM MOQ 100 pcs control arms / 200 pcs other parts, 24-mo warranty."
    return render_layout(
        title=f"{title} ({count} SKUs) | MingTu",
        description=b_desc[:155],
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
             "We maintain warehouse stock across our 7,000+ SKUs covering control arms, stabilizer links, ball joints, tie rod ends, and bushings. For stocked models, MOQ is just 1 full carton. For custom ODM production runs, MOQ is 100 pcs for control arms and 200 pcs for tie rod ends, stabilizer links, bushings, and ball joints."),
            ("Do you provide samples for quality testing?",
             "Yes, we encourage physical and laboratory sample testing prior to bulk orders. Sample fees can be credited back against your mass-production order."),
            ("What is the standard lead time for a bulk order?",
             "Standard lead time is 7–45 days depending on whether models are pulled from ready stock or scheduled for a dedicated forging run and your total order volume."),
            ("What is your product warranty policy?",
             "We provide a 24-month or 100,000 km warranty against manufacturing defects."),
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
    cards_html = "\n".join(f"""
    <article class="card">
      <div class="card-media">{img_tag(a['photo'], a['title'])}</div>
      <div class="card-body">
        <div style="font-family:var(--font-mono); font-size:12px; color:var(--brand-text); margin-bottom:6px;">{esc(a['date_display'])} &bull; By {esc(AUTHOR_SARAH['name'])}</div>
        <h3 style="font-size:16.5px;"><a href="/industry-news/{a['slug']}/" style="color:var(--ink-900);">{esc(a['title'])}</a></h3>
        <p style="font-size:14px; color:var(--ink-500);">{esc(a['excerpt'])}</p>
        <a class="brand-card-cta" href="/industry-news/{a['slug']}/">Read Full Article &rarr;</a>
      </div>
    </article>
    """ for a in NEWS_ARTICLES)

    guide_cards_html = "\n".join(f"""
    <a class="brand-card" href="/guides/{g['slug']}/">
      <div class="brand-card-top">
        <h3>{esc(g['h1'])}</h3>
        <span class="sku-badge">GEO Guide</span>
      </div>
      <p>{esc(g['lead'])}</p>
      <span class="brand-card-cta">Read Engineering Guide &rarr;</span>
    </a>
    """ for g in GEO_GUIDES)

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
          <a class="brand-pill active" href="/industry-news/">All News ({len(NEWS_ARTICLES)})</a>
          <a class="brand-pill" href="/guides/">Engineering Guides ({len(GEO_GUIDES)})</a>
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
        <div class="section-header-row" style="margin-bottom:24px;">
          <div>
            <span class="section-eyebrow">B2B Engineering &amp; Sourcing Guides</span>
            <h2>In-Depth Suspension Metallurgy &amp; Procurement Guides</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/guides/">View All {len(GEO_GUIDES)} Guides &rarr;</a>
        </div>
        <div class="grid-2">
          {guide_cards_html}
        </div>
      </div>
    </section>

    <section class="section">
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
        description="Automechanika recaps, 2026 EV control arm launches (Tesla, BYD, Zeekr, NIO, Li Auto, Hongqi) & chassis engineering guides by Zhejiang MingTu.",
        canonical_path="/industry-news/",
        active_nav="news",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Industry News", "/industry-news/")]),
        preload_image=img_src("event-1"),
    )

def build_mt_events():
    events_articles = [a for a in NEWS_ARTICLES if a["slug"] != "mould-maintenance-precision-suspension-parts"]
    anchor_map = {a["legacy_anchor"]: f"/industry-news/{a['slug']}/" for a in events_articles}

    acc_html = "\n".join(f"""
    <details id="{esc(a['legacy_anchor'])}" class="accordion-item"{' open' if i < 2 else ''}>
      <summary>
        <span>
          <span style="display:block; font-family:var(--font-mono); font-size:11.5px; color:var(--brand-text); margin-bottom:3px;">{esc(a['date_display'])} &bull; {esc(a['category'])}</span>
          {esc(a['title'])}
        </span>
      </summary>
      <div class="accordion-body">
        <p>{esc(a['excerpt'])}</p>
        <p style="margin-top:12px;">
          <a class="brand-card-cta" href="/industry-news/{a['slug']}/">Read Full {esc(a['title'][:36])}&hellip; Article &rarr;</a>
          {(' &nbsp;&bull;&nbsp; <a class="brand-card-cta" href="/products/chinese-ev-suspension-parts/">View Chinese EV Suspension Catalog &rarr;</a>') if a['slug'] == 'new-launch-2026-chinese-ev-control-arms' else ''}
        </p>
      </div>
    </details>
    """ for i, a in enumerate(events_articles))

    events_articles_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Zhejiang MingTu Events, Trade Shows & Product Launches",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "url": f"{SITE_URL}/industry-news/{a['slug']}/",
                "name": a["title"],
            }
            for i, a in enumerate(events_articles)
        ],
    }

    hash_redirect_script = (
        "<script>"
        f"(function(){{var m={json.dumps(anchor_map)};var h=(window.location.hash||'').replace(/^#/,'');"
        "if(h&&m[h]){window.location.replace(m[h]);}})();"
        "</script>"
    )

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
        <p>Trade show recaps, new EV control arm tooling releases, and factory milestones from Zhejiang MingTu Auto Parts. Each item now has its own dedicated full-length article page.</p>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:940px;">
        <div class="brand-pills">
          <a class="brand-pill" href="/industry-news/">All News</a>
          <a class="brand-pill" href="/guides/">Engineering Guides</a>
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
        extra_scripts=hash_redirect_script,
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
        "dateModified": DATE_ARTICLES,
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
          <a class="brand-pill" href="/guides/">Engineering Guides</a>
          <a class="brand-pill" href="/industry-news/mt-events/">MT Events &amp; Launches</a>
          <a class="brand-pill active" href="/industry-news/blog/">Engineering Blog</a>
        </div>
        <div class="grid-2 grid-blog">
          <article class="prose">
            <div style="font-family:var(--font-mono); font-size:12.5px; color:var(--brand-text); margin-bottom:10px;">January 23, 2026 &bull; By Sarah Song, Export Manager &bull; <a href="/industry-news/mould-maintenance-precision-suspension-parts/">Dedicated Article Permalink &rarr;</a></div>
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
        description="Request factory quotes for forged control arms in Ruian, China. Email sarah@controlarmcn.com / sarah@zjmingtu.com or WhatsApp +86-13587992001.",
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
        description=f"Page not found on www.controlarmcn.com. Search our {TOTAL_SKUS:,} online forged aluminum control arm SKUs or browse vehicle catalogs.",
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

SEO_MAKE_PATTERNS = [
    (r"\bLAND\s*ROVER\b|\bRANGE\s*ROVER\b|\bDISCOVERY\b|\bDEFENDER\b|\bEVOQUE\b|\bFREELANDER\b", "Land Rover"),
    (r"\bJAGUAR\b", "Jaguar"),
    (r"\bMERCEDES\b|\bBENZ\b|\bMAYBACH\b", "Mercedes"),
    (r"\bPORSCHE\b|\bCAYENNE\b|\bPANAMERA\b|\bMACAN\b", "Porsche"),
    (r"\bBENTLEY\b", "Bentley"),
    (r"\bAUDI\b", "Audi"),
    (r"\bVOLKSWAGEN\b|\bVW\b|\bTOUAREG\b|\bPASSAT\b|\bGOLF\b|\bTIGUAN\b|\bPHAETON\b", "VW"),
    (r"\bSKODA\b", "Skoda"),
    (r"\bSEAT\b", "SEAT"),
    (r"\bMINI\b", "MINI"),
    (r"\bROLLS\b", "Rolls-Royce"),
    (r"\bBMW\b", "BMW"),
    (r"\bTESLA\b", "Tesla"),
    (r"\bVOLVO\b", "Volvo"),
    (r"\bTOYOTA\b|\bCAMRY\b|\bCOROLLA\b|\bRAV4\b|\bHIGHLANDER\b|\bPRADO\b|\bLAND\s*CRUISER\b|\bSIENNA\b|\bTACOMA\b|\bTUNDRA\b", "Toyota"),
    (r"\bLEXUS\b", "Lexus"),
    (r"\bHONDA\b|\bACCORD\b|\bCIVIC\b|\bCR-?V\b|\bODYSSEY\b", "Honda"),
    (r"\bACURA\b", "Acura"),
    (r"\bNISSAN\b|\bALTIMA\b|\bROGUE\b|\bSENTRA\b|\bX-?TRAIL\b|\bMURANO\b|\bPATHFINDER\b|\bQASHQAI\b", "Nissan"),
    (r"\bINFINITI\b", "Infiniti"),
    (r"\bSUBARU\b", "Subaru"),
    (r"\bMITSUBISHI\b", "Mitsubishi"),
    (r"\bMAZDA\b", "Mazda"),
    (r"\bSUZUKI\b", "Suzuki"),
    (r"\bCHEVROLET\b|\bCHEVY\b|\bMALIBU\b|\bCRUZE\b|\bEQUINOX\b|\bCAMARO\b|\bTAHOE\b|\bSILVERADO\b|\bIMPALA\b", "Chevrolet"),
    (r"\bCADILLAC\b", "Cadillac"),
    (r"\bBUICK\b", "Buick"),
    (r"\bGMC\b", "GMC"),
    (r"\bCHRYSLER\b", "Chrysler"),
    (r"\bDODGE\b|\bCHALLENGER\b|\bCHARGER\b|\bDURANGO\b|\bJOURNEY\b", "Dodge"),
    (r"\bJEEP\b|\bCHEROKEE\b|\bWRANGLER\b|\bCOMPASS\b", "Jeep"),
    (r"\bRAM\b", "RAM"),
    (r"\bFORD\b|\bMUSTANG\b|\bEXPLORER\b|\bESCAPE\b|\bFOCUS\b|\bFUSION\b|\bF-?150\b|\bMONDEO\b|\bEDGE\b", "Ford"),
    (r"\bLINCOLN\b", "Lincoln"),
    (r"\bHYUNDAI\b|\bSONATA\b|\bELANTRA\b|\bTUCSON\b|\bSANTA\s*FE\b", "Hyundai"),
    (r"\bKIA\b|\bSORENTO\b|\bSPORTAGE\b|\bOPTIMA\b", "Kia"),
    (r"\bGENESIS\b", "Genesis"),
    (r"\bBYD\b", "BYD"),
    (r"\bCHERY\b|\bTIGGO\b|\bARRIZO\b|\bJETOUR\b|\bEXEED\b|\bQOROS\b|\bKARRY\b", "Chery"),
    (r"\bNIO\b", "NIO"),
    (r"\bXPENG\b", "Xpeng"),
    (r"\bGEELY\b|\bEMGRAND\b|\bBOYUE\b|\bGLEAGLE\b", "Geely"),
    (r"\bDONGFENG\b|\bAEOLUS\b", "Aeolus"),
    (r"\bCHANGAN\b", "Changan"),
    (r"\bJAC\b", "JAC"),
    (r"\bBAIC\b|\bSENOVA\b", "BAIC"),
    (r"\bWULING\b|\bBAOJUN\b", "Wuling"),
]

SEO_SLUG_DEFAULT_BRAND = {
    "tesla-suspension-parts": "Tesla",
    "audi-suspension-parts": "Audi",
    "bmw-suspension-parts": "BMW",
    "mercedes-suspension-parts": "Mercedes",
    "land-rover-jaguar-suspension-parts": "Land Rover",
    "volvo-suspension-parts": "Volvo",
    "ford-lincoln-suspension-parts": "Ford",
    "chevrolet-suspension-parts": "Chevrolet",
    "chrysler-dodge-jeep": "Chrysler",
    "japanese-car-suspension-parts": "Toyota",
    "hyundai-and-kia-suspension-parts": "Hyundai",
    "chinese-ev-suspension-parts": "Chinese EV",
}

PART_DESC_SUFFIX = "IATF 16949 factory, ODM MOQ 100 pcs control arms / 200 pcs other parts, 24-month warranty."

def short_brand_for_seo(slug, app_raw):
    up = str(app_raw or "").upper()
    best_pos = 10**9
    best_name = None
    for pat, name in SEO_MAKE_PATTERNS:
        m = re.search(pat, up)
        if m and m.start() < best_pos:
            best_pos = m.start()
            best_name = name
    return best_name or SEO_SLUG_DEFAULT_BRAND.get(slug, "OEM")

def short_side_pos(desc_raw):
    d = str(desc_raw or "").lower()
    parts = []
    if "front" in d:
        parts.append("Front")
    elif "rear" in d:
        parts.append("Rear")
    if "upper" in d:
        parts.append("Upper")
    elif "lower" in d:
        parts.append("Lower")
    if (re.search(r"\blh\b|\bleft\b", d) and not re.search(r"\brh\b|\bright\b|l/r", d)):
        parts.append("LH")
    elif (re.search(r"\brh\b|\bright\b", d) and not re.search(r"\blh\b|\bleft\b|l/r", d)):
        parts.append("RH")
    return " ".join(parts)

def _clean_veh_trunc(v, max_len):
    if len(v) > max_len:
        v = v[:max_len].rsplit(" ", 1)[0]
    if "(" in v and v.count("(") > v.count(")"):
        v = v[:v.rfind("(")]
    return v.rstrip(",;/-(& ")

def short_vehicle_phrase(app_raw, sb):
    s = re.sub(r"\s+", " ", str(app_raw or "").strip())
    if not s:
        return sb
    s = re.sub(r"(?i)^mercedes[- ]?benz[\s,]+", "Mercedes ", s)
    s = re.sub(r"(?i)^volkswagen[\s,]+", "VW ", s)
    s = re.sub(r"(?i)^dongfeng\s+aeolus[\s,]+", "Aeolus ", s)
    if re.match(rf"(?i)^{re.escape(sb)}[\s,]+", s):
        s = sb + " " + re.sub(rf"(?i)^{re.escape(sb)}[\s,]+", "", s)
    elif not s.lower().startswith(sb.lower()):
        s = f"{sb} {s}"
    s = re.sub(r"\bMODEL\b", "Model", s)
    return s

def build_part_page(row, brand_info, related_rows, dup_title_keys=None, seen_titles=None, seen_descs=None):
    slug = brand_info["slug"]
    brand = brand_info["brand"]
    display_brand = str(row.get("brand") or brand).strip()
    meta = BRAND_CARDS_META[slug]
    part_url = row["part_url"]
    mt = str(row.get("mt") or "").strip()
    mt1 = re.split(r"[/,\s]+", mt)[0] if mt else ""
    oes = split_oes(row.get("oe", ""))
    has_oe = bool(oes)
    primary_oe = oes[0] if oes else (mt1 or "")
    item_name = str(row.get("item") or "Control Arm").strip()
    desc_raw = str(row.get("desc") or "").strip()
    app_raw = str(row.get("app") or display_brand).strip()
    pos_text, side_text = parse_position_and_side(desc_raw)

    mt_display = mt if mt else "On Request"
    oe_display = primary_oe if primary_oe else "On Request"
    if primary_oe:
        h1_text = f"{display_brand} {desc_raw} {item_name} – OE {primary_oe} | MT {mt_display}" if desc_raw else f"{display_brand} {item_name} – OE {primary_oe} | MT {mt_display}"
    else:
        h1_text = f"{app_raw} {desc_raw} {item_name} | MT {mt_display}" if desc_raw else f"{app_raw} {item_name} | MT {mt_display}"

    # SEO <title> <= 60 chars: "<Brand> <Part type> <first OE> – OEM Factory China | MingTu" (no extra MT codes in title)
    sb = short_brand_for_seo(slug, app_raw)
    sp = short_side_pos(desc_raw)
    if primary_oe:
        base_core = f"{sb} {item_name} {primary_oe}"
        if dup_title_keys and (sb, item_name, primary_oe) in dup_title_keys and sp:
            title_core = f"{base_core} {sp.split()[-1]}"
        else:
            title_core = base_core
    else:
        # Pending-OE Chinese car SKU: use concise model + side for clear SEO title
        model_part = re.sub(rf"(?i)^(?:dongfeng\s+)?{re.escape(sb)}[\s,/]+", "", app_raw).split("/")[0].split("(")[0].strip()
        model_short = _clean_veh_trunc(model_part, 16)
        base_core = f"{sb} {model_short} {item_name}".strip() if model_short else f"{sb} {item_name}"
        title_core = f"{base_core} {sp.split()[-1]}" if sp else base_core

    def _pick_part_title(core_str):
        for sfx in (" – OEM Factory China | MingTu", " – OEM Factory | MingTu", " – Factory | MingTu", " | MingTu"):
            cand = core_str + sfx
            if len(cand) <= 60:
                return cand
        for sfx in (" – OEM Factory China | MingTu", " – OEM Factory | MingTu", " – Factory | MingTu", " | MingTu"):
            cand = core_str + sfx
            if len(cand) <= 65:
                return cand
        return core_str[:51].rstrip() + " | MingTu"

    page_title = _pick_part_title(title_core)
    if seen_titles is not None:
        if page_title in seen_titles:
            for extra in (sp, pos_text.split(",")[0].strip() if pos_text else "", side_text.split()[0] if side_text else ""):
                if extra and extra.lower() not in title_core.lower():
                    cand_t = _pick_part_title(f"{base_core} {extra}")
                    if cand_t not in seen_titles:
                        page_title = cand_t
                        break
        if page_title in seen_titles:
            idx_t = 2
            while True:
                cand_t = _pick_part_title(f"{base_core} #{idx_t}")
                if cand_t not in seen_titles:
                    page_title = cand_t
                    break
                idx_t += 1
        seen_titles.add(page_title)

    # Unique meta description <= 155 chars with part type + vehicle/brand + OE + exact ODM MOQ & warranty phrase
    desc_budget = 155 - len(PART_DESC_SUFFIX) - 1
    veh_phrase = short_vehicle_phrase(app_raw, sb)

    def _fit_desc_prefix(veh_s, extra_s=""):
        oe_seg = f" OE {primary_oe}" if primary_oe else ""
        tail = f" {item_name}{oe_seg}{extra_s}."
        rem = desc_budget - len(tail)
        if rem >= len(sb):
            v = _clean_veh_trunc(veh_s, rem)
            if not v or len(v) < len(sb):
                v = sb
            p = f"{v}{tail}"
            if len(p) <= desc_budget:
                return p
        for cand in (
            f"{sb} {item_name}{oe_seg}{extra_s}.",
            f"{sb} {item_name} {primary_oe}{extra_s}.".replace("  ", " "),
            f"{sb} {item_name}{oe_seg}.",
            f"{sb} {item_name}.",
        ):
            if len(cand) <= desc_budget:
                return cand
        return f"{sb} {item_name} {primary_oe}".strip()[: desc_budget - 1].rstrip(" .,;-") + "."

    desc_prefix = _fit_desc_prefix(veh_phrase, f" ({sp})" if sp else "")
    meta_desc = f"{desc_prefix} {PART_DESC_SUFFIX}"
    if seen_descs is not None:
        if meta_desc in seen_descs:
            for ex in (
                f" ({sp}, {mt1})" if (sp and mt1) else "",
                f" ({mt1})" if mt1 else "",
                f" {mt1}" if mt1 else "",
                f" ({pos_text[:18].strip()})" if pos_text else "",
            ):
                if not ex:
                    continue
                p2 = _fit_desc_prefix(veh_phrase, ex)
                d2 = f"{p2} {PART_DESC_SUFFIX}"
                if len(d2) <= 155 and d2 not in seen_descs:
                    meta_desc = d2
                    break
        if meta_desc in seen_descs:
            idx_d = 2
            while True:
                p2 = _fit_desc_prefix(veh_phrase, f" #{idx_d}")
                d2 = f"{p2} {PART_DESC_SUFFIX}"
                if len(d2) <= 155 and d2 not in seen_descs:
                    meta_desc = d2
                    break
                idx_d += 1
        seen_descs.add(meta_desc)

    is_control_arm = "control arm" in item_name.lower() or "wishbone" in item_name.lower()
    odm_moq_pcs = "100 pcs" if is_control_arm else "200 pcs"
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
              <div class="part-placeholder-oe">OE: {esc(oe_display)}</div>
              <p class="part-placeholder-note">HD factory inspection photos, 3D CMM reports, and sample units are available on request via RFQ or WhatsApp.</p>
            </div>
          </div>
        </div>
        """

    oe_chips_html = "".join(f'<span class="part-oe-chip">{esc(oe)}</span>' for oe in oes) or '<span class="part-oe-chip">On request</span>'
    oe_plain_text = " / ".join(oes) if oes else (str(row.get("oe") or "").strip() or "On request")
    crumb_lbl = f"MT {mt}" if mt else (f"OE {primary_oe}" if primary_oe else f"{display_brand} {item_name}")

    wa_msg = urllib.parse.quote(
        f"Hello MingTu Team, I would like factory pricing for:\n"
        f"MT No: {mt_display}\nOE No: {oe_plain_text}\nPart: {item_name} ({desc_raw})\nVehicle: {app_raw}"
    )
    wa_href = f"https://wa.me/8613587992001?text={wa_msg}"
    mail_subj = urllib.parse.quote(f"RFQ: {display_brand} {item_name} OE {oe_display} (MT {mt_display}) - controlarmcn.com")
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
        roe1 = roes[0] if roes else (str(r.get("oe") or "").strip() or "On request")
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
        {"@type": "PropertyValue", "name": "Warranty", "value": "24 Months / 100,000 km"},
        {"@type": "PropertyValue", "name": "Minimum Order Quantity", "value": f"1 Full Carton (Stocked) / {odm_moq_pcs} (ODM)"},
    ]
    sku_val = mt if mt else (primary_oe or part_url.strip("/").split("/")[-1].upper())
    product_ld = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": h1_text,
        "sku": sku_val,
        "mpn": primary_oe if primary_oe else "On Request",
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
        (crumb_lbl, part_url),
    ])

    body = f"""
    <section class="section" style="padding:32px 0 48px; background:var(--surface-1); border-bottom:1px solid var(--border);">
      <div class="container">
        <nav class="breadcrumbs" aria-label="Breadcrumb" style="color:var(--ink-500); margin-bottom:14px;">
          <a href="/" style="color:var(--brand-text);">Home</a><span>/</span>
          <a href="/products/" style="color:var(--brand-text);">Products</a><span>/</span>
          <a href="/products/{slug}/" style="color:var(--brand-text);">{esc(brand)}</a><span>/</span>
          <span style="color:var(--ink-900); font-weight:600;">{esc(crumb_lbl)}</span>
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
                data-oe="{esc(' / '.join(oes) if oes else '')}"
                data-item="{esc(item_name)}"
                data-app="{esc(app_raw)}"
                data-brand="{esc(display_brand)}"
              >+ Add to RFQ</button>
              <a class="btn btn-whatsapp" href="{esc(wa_href)}" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
              <a class="btn btn-outline" href="{esc(mail_href)}">Email Inquiry</a>
            </div>

            <div class="part-guarantees">
              <div><strong>Warranty:</strong> 24 Months / 100,000 km</div>
              <div><strong>MOQ:</strong> 1 Carton (Stocked) / {odm_moq_pcs} ODM</div>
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
          <h2>Technical Specification Sheet &mdash; {esc(crumb_lbl)}</h2>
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
              <tr><th scope="row">Product Warranty</th><td>24 Months or 100,000 km against manufacturing defects</td></tr>
              <tr><th scope="row">MOQ, Lead Time &amp; Incoterms</th><td>MOQ 1 full carton (stocked SKUs) / {odm_moq_pcs} ODM (100 pcs control arms; 200 pcs tie rod ends, stabilizer links, bushings &amp; ball joints) &bull; 7&ndash;45 days lead time &bull; FOB Ningbo/Shanghai/Guangzhou, CIF, DDP, EXW</td></tr>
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
            <span class="section-eyebrow">Related {esc(display_brand)} Parts</span>
            <h2>Other {esc('Chinese Car & EV' if slug == 'chinese-ev-suspension-parts' else brand)} Suspension Components</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/products/{slug}/">View All {brand_info['count']} {esc('Chinese Car & EV' if slug == 'chinese-ev-suspension-parts' else brand)} SKUs &rarr;</a>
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
# 12. PHASE 4 CONTENT PAGES (PRODUCT TYPES, CHINESE EV, NEWS ARTICLES, GEO GUIDES)
# ==========================================================================
def render_author_bio():
    return f"""
    <aside class="author-bio-card" aria-label="About the Author">
      <div class="author-avatar" aria-hidden="true">SS</div>
      <div>
        <div style="font-family:var(--font-mono); font-size:11.5px; text-transform:uppercase; letter-spacing:0.06em; color:var(--brand-text); font-weight:700; margin-bottom:4px;">Written by</div>
        <div style="font-family:var(--font-display); font-weight:800; font-size:16.5px; color:var(--ink-900); margin-bottom:4px;">{esc(AUTHOR_SARAH['name'])} &mdash; <span style="font-weight:600; color:var(--ink-600); font-size:14.5px;">{esc(AUTHOR_SARAH['role'])}</span></div>
        <p style="font-size:14px; color:var(--ink-700); margin:0 0 10px;">{esc(AUTHOR_SARAH['bio'])}</p>
        <div style="display:flex; flex-wrap:wrap; gap:10px 18px; font-size:13px; font-weight:600;">
          <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com" style="color:var(--brand-text);">sarah@controlarmcn.com</a>
          <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com" style="color:var(--ink-700);">sarah@zjmingtu.com</a>
          <a href="https://wa.me/8613587992001" target="_blank" rel="noopener" style="color:#15803D;">WhatsApp {esc(AUTHOR_SARAH['whatsapp'])}</a>
        </div>
      </div>
    </aside>
    """

def build_product_type_page(pt):
    slug = pt["slug"]
    canonical = f"/products/{slug}/"
    matching = [r for r in ALL_CATALOG_ROWS if r.get("item") in pt["item_matches"]]
    total_cnt = len(matching)

    # Pick 12 diverse matching SKU links across brands (prioritizing photographed SKUs + distinct brands)
    featured = []
    seen_brands = {}
    photo_first = sorted(matching, key=lambda r: (0 if r.get("img") else 1, 0 if r.get("mt") else 1, r.get("brand", "")))
    for r in photo_first:
        b = r.get("brand", "")
        if seen_brands.get(b, 0) >= 2:
            continue
        seen_brands[b] = seen_brands.get(b, 0) + 1
        featured.append(r)
        if len(featured) >= 12:
            break
    if len(featured) < 12:
        for r in photo_first:
            if r not in featured:
                featured.append(r)
            if len(featured) >= 12:
                break

    sku_cards = []
    for r in featured:
        rmt = str(r.get("mt") or "").strip() or "On request"
        roes = split_oes(r.get("oe", ""))
        roe1 = roes[0] if roes else str(r.get("oe") or "")
        if r.get("img"):
            rw = int(r["w"]) if r.get("w") else 900
            rh = int(r["h"]) if r.get("h") else 675
            thumb = f'<div class="part-related-thumb"><img src="{esc(r["img"])}" alt="{esc(r.get("alt") or rmt)}" width="{rw}" height="{rh}" loading="lazy" decoding="async" /></div>'
        else:
            thumb = ""
        sku_cards.append(f"""
        <a class="part-related-card" href="{esc(r['part_url'])}">
          <div>
            {thumb}
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
              <span class="sku-badge">MT {esc(rmt)}</span>
              <span style="font-size:12px; color:var(--ink-500);">{esc(r.get('brand'))}</span>
            </div>
            <div style="font-family:var(--font-mono); font-size:12.5px; font-weight:600; color:var(--ink-900); margin-bottom:4px; word-break:break-word;">OE: {esc(roe1)}</div>
            <div style="font-size:13px; color:var(--ink-700); margin-bottom:6px;">{esc(r.get('item'))} &bull; {esc(r.get('desc'))}</div>
            <div style="font-size:12.5px; color:var(--ink-500); margin-bottom:10px;">{esc(r.get('app'))}</div>
          </div>
          <span class="brand-card-cta">View Full Part Specs &rarr;</span>
        </a>
        """)

    pills = "\n".join(
        f'<a class="brand-pill {"active" if x["slug"] == slug else ""}" href="/products/{x["slug"]}/">{esc(x["short_name"])}</a>'
        for x in PRODUCT_TYPES
    ) + '\n<a class="brand-pill" href="/products/chinese-ev-suspension-parts/">Chinese EV / NEV</a>'

    spec_trs = "\n".join(
        f'<tr><th scope="row">{esc(k)}</th><td>{esc(v)}</td></tr>'
        for k, v in pt["spec_rows"]
    )
    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(pt["faqs"])
    )

    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pt["faqs"]
        ],
    }
    item_list_ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{pt['name']} — Featured Online SKUs",
        "numberOfItems": len(featured),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}{r['part_url']}", "name": f"{r['brand']} {r['item']} OE {split_oes(r.get('oe',''))[0] if split_oes(r.get('oe','')) else r.get('mt','')}"}
            for i, r in enumerate(featured)
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag(pt['hero_img'], pt['name'], cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/products/">Products</a><span>/</span>
          <span>{esc(pt['short_name'])}</span>
        </nav>
        <h1>{esc(pt['h1'])}</h1>
        <p>{esc(pt['lead'])} <strong>{total_cnt:,} verified online SKUs</strong> ready for cross-reference and RFQ quoting.</p>
        <div class="banner-actions">
          <a class="btn btn-primary btn-sm" href="#featured-parts">Browse {esc(pt['short_name'])} SKUs &darr;</a>
          <a class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills" aria-label="Switch product type">{pills}</div>
        <div class="section-header" style="margin-bottom:20px;">
          <span class="section-eyebrow">Manufacturing &amp; Quality Specifications</span>
          <h2>Technical Specifications &mdash; {esc(pt['name'])}</h2>
        </div>
        <div class="table-wrap" style="margin-bottom:44px;">
          <table class="part-spec-table">
            <tbody>{spec_trs}</tbody>
          </table>
        </div>
        <div class="prose" style="max-width:920px;">
          {pt['body_html']}
        </div>
      </div>
    </section>

    <section class="section section-alt" id="featured-parts">
      <div class="container">
        <div class="section-header-row" style="margin-bottom:24px;">
          <div>
            <span class="section-eyebrow">Direct Part Specification Sheets ({total_cnt:,} Online)</span>
            <h2>Featured {esc(pt['name'])} Across Vehicle Brands</h2>
          </div>
          <a class="btn btn-primary btn-sm" href="/products/">Search All {TOTAL_SKUS:,} SKUs &rarr;</a>
        </div>
        <div class="grid-3">
          {''.join(sku_cards)}
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:960px;">
        <span class="section-eyebrow">B2B Sourcing FAQs</span>
        <h2>Frequently Asked Questions &mdash; {esc(pt['name'])}</h2>
        <div class="accordion-list">{faq_html}</div>
        <div class="cta-band" style="margin-top:44px;">
          <div>
            <h2>Need Wholesale Pricing for {esc(pt['short_name'])}?</h2>
            <p>Send your OE cross-reference spreadsheet to Sarah Song for 24-hour factory-direct FOB, CIF, or DDP quotations.</p>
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
        title=pt["title"],
        description=pt["description"],
        canonical_path=canonical,
        active_nav="products",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Products", "/products/"), (pt["short_name"], canonical)]),
            faq_ld,
            item_list_ld,
        ],
        og_image=img_og_src(pt["hero_img"]),
        og_image_alt=pt["h1"],
        preload_image=img_src(pt["hero_img"]),
    )

def build_chinese_ev_page():
    ev = CHINESE_EV_PAGE
    canonical = f"/products/{ev['slug']}/"
    ch_rows = BRAND_CATALOGS.get("chinese-ev-suspension-parts", [])
    ch_total = len(ch_rows)

    # Group all 726 SKUs by Chinese vehicle brand (in priority export order)
    ch_brand_order = [
        ("Chery", "Tiggo 3 / 3x / 5 / 5x / 7 / 8 / 8 Pro / 9, Arrizo 5/7/8, Jetour X70/Dashing/T2, Exeed, eQ1, Qoros, Karry"),
        ("BYD", "Atto 3 (Yuan Plus EV), Dolphin, Seagull, Song Plus EV/DM-i, Qin Plus/Pro, Han DM-i, F3/G3/L3, S6, F6"),
        ("Dongfeng Aeolus", "Yixuan (Shine), Yixuan Max, AX7, AX5, AX4, E70 EV, Haohan (Mage), EX1 / Nano Box, S30 / H30, A60"),
        ("Geely", "Emgrand EC7 / EC8, Boyue (Atlas), Vision (FC / X1 / X3), Gleagle GX7, MK, CK, Panda"),
        ("JAC", "Refine S3 / S5 / S7 / R3 / M3–M5, J3 / J4 / J5 / J7 (Jiayue A5), Sehol X8, Rein"),
        ("Changan", "CS35, CS75, Eado, Alsvin, Oshan A800, Raeton, Benni, Star, Changan Suzuki Swift / SX4 / Alto"),
        ("NIO", "ES8, ES6 (incl. 2023–), EC6, ET5, ET7, ES7, EC7 — Multi-Link Forged Aluminum EV Chassis"),
        ("BAIC", "EU5 EV, Senova D50 / D70 / X55 / EU300, E150 / E130 / EV200, X35, X65, Huansu S2/S3, Weiwang"),
        ("Wuling", "Hongguang, Hongguang Mini EV, Bingo EV, Baojun 310 / 510 / 630 / 730 / 560 / E100 / E200"),
        ("Xpeng", "P7, G3, G3i, P5 & MONA M03 — EV Control Arms, Tie Rod Ends, Rack Ends & Links"),
    ]
    rows_by_ch_brand = {}
    for r in ch_rows:
        rows_by_ch_brand.setdefault(r.get("brand") or "Chinese Cars", []).append(r)

    quick_brand_cards = []
    for bname, bmodels in ch_brand_order:
        brows = rows_by_ch_brand.get(bname, [])
        if not brows:
            continue
        quick_brand_cards.append(f"""
        <button type="button" class="brand-card" data-filter-brand="{esc(bname)}" style="text-align:left; cursor:pointer;">
          <div class="brand-card-top">
            <h3 style="margin:0; font-size:16.5px;">{esc(bname)}</h3>
            <span class="sku-badge">{len(brows)} SKUs</span>
          </div>
          <p style="font-size:13.5px; margin-bottom:10px;">{esc(bmodels)}</p>
          <span class="brand-card-cta">Filter {esc(bname)} Parts &darr;</span>
        </button>
        """)

    # Crawlable static HTML internal links to all 726 /parts/chinese-cars/.../ pages grouped by Chinese brand
    brand_link_groups = []
    for bname, _ in ch_brand_order:
        brows = rows_by_ch_brand.get(bname, [])
        if not brows:
            continue
        chips = []
        for r in brows:
            roes = split_oes(r.get("oe", ""))
            code_lbl = roes[0] if roes else "OE on request"
            model_short = str(r.get("app") or bname).split("/")[0].strip()
            if len(model_short) > 26:
                model_short = model_short[:25].rsplit(" ", 1)[0]
            chips.append(
                f'<a class="part-index-chip" href="{esc(r["part_url"])}">'
                f'<strong>{esc(code_lbl)}</strong> &middot; {esc(r.get("item"))} ({esc(model_short)})</a>'
            )
        brand_link_groups.append(f"""
        <div class="brand-type-group" id="brand-{slugify(bname)}">
          <div class="brand-type-group-head">
            <h3>{esc(bname)} Suspension &amp; Steering Parts</h3>
            <span class="sku-badge">{len(brows)} SKUs</span>
          </div>
          <div class="part-index-chips">{"".join(chips)}</div>
        </div>
        """)

    brand_cards = "\n".join(f"""
    <div class="ev-brand-card">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <h3>{esc(bname)}</h3>
        <span class="sku-badge">OEM &amp; Forged</span>
      </div>
      <div class="ev-brand-models">{esc(models)}</div>
      <p style="font-size:14px; color:var(--ink-700); margin:0;">{esc(desc)}</p>
    </div>
    """ for bname, models, desc in ev["brands_grid"])

    launch_trs = "\n".join(
        f"<tr><td><strong>{esc(b)}</strong></td><td>{esc(m)}</td><td class='oe-cell'>{esc(ref)}</td><td>{esc(pt)}</td><td>{esc(st)}</td></tr>"
        for b, m, ref, pt, st in ev["new_launch_rows"]
    )
    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(ev["faqs"])
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in ev["faqs"]
        ],
    }
    collection_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": f"Chinese Car & EV Suspension Parts Catalog ({ch_total} Online SKUs)",
        "url": f"{SITE_URL}{canonical}",
        "description": ev["description"],
        "numberOfItems": ch_total,
    }

    body = f"""
    <section class="page-banner">
      {img_tag('news-4', 'Chinese Car and EV Forged Aluminum Suspension Control Arms', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/products/">Products</a><span>/</span>
          <span>Chinese Cars &amp; EVs</span>
        </nav>
        <h1>{esc(ev['h1'])}</h1>
        <p>{esc(ev['lead'])}</p>
        <div class="banner-actions">
          <a class="btn btn-primary btn-sm" href="#chinese-catalog">Search All {ch_total:,} Chinese Car SKUs &darr;</a>
          <a class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills">
          <a class="brand-pill" href="/products/control-arms/">Control Arms</a>
          <a class="brand-pill" href="/products/tesla-suspension-parts/">Tesla EV (31 SKUs)</a>
          <a class="brand-pill active" href="/products/chinese-ev-suspension-parts/">Chinese Cars &amp; EVs ({ch_total:,} SKUs)</a>
          <a class="brand-pill" href="/products/">All {TOTAL_SKUS:,} Online SKUs</a>
        </div>
        <div class="section-header">
          <span class="section-eyebrow">10 Chinese Automotive Brands &bull; {ch_total:,} Online SKUs</span>
          <h2>Browse Chinese Car &amp; EV Suspension Parts by Brand</h2>
          <p>Click any Chinese vehicle make below to filter our live <strong>{ch_total:,}-SKU cross-reference table</strong>. Internal MT factory numbers and studio photos for this newly published series are being added progressively—every row can be quoted immediately via <strong>+ Add to RFQ</strong> using its OE number or vehicle model.</p>
        </div>
        <div class="grid-3">
          {''.join(quick_brand_cards)}
        </div>
      </div>
    </section>

    <section class="section section-alt" id="chinese-catalog">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Live OE Cross-Reference Database &bull; Factory Direct</span>
            <h2>Search All {ch_total:,} Chinese Car &amp; EV SKUs</h2>
            <p style="margin:0;">Filter by Chinese vehicle brand (BYD, Chery, NIO, Xpeng, Geely, Dongfeng Aeolus, JAC, Changan, BAIC, Wuling), part type (Control Arm, Tie Rod End, Rack End, Stabilizer Link, Ball Joint), or OE number.</p>
          </div>
          <a class="btn btn-primary" href="/contact-us-now/">Request Full Chinese Car RFQ</a>
        </div>
        {render_catalog_widget("/data/catalog/chinese-ev-suspension-parts.json", "Chinese Cars & EVs", is_global=True, eager=True)}
      </div>
    </section>

    <section class="section" id="parts-by-brand" style="content-visibility:auto; contain-intrinsic-size: 1600px;">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Direct Part Specification Pages &bull; Crawlable Directory</span>
          <h2>All {ch_total:,} Chinese Vehicle Suspension Parts by Make</h2>
          <p>Direct links to every individual specification sheet grouped by Chinese vehicle manufacturer (Control Arms, Tie Rod Ends, Rack Ends, Stabilizer Links &amp; Ball Joints).</p>
        </div>
        <div class="brand-type-groups">
          {''.join(brand_link_groups)}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">New Launch 2026 &mdash; 30+ New Tooling Molds &amp; Export Coverage</span>
          <h2>Verified Chinese EV &amp; Passenger Car Reference Matrix</h2>
          <p>Including our <a href="/industry-news/new-launch-2026-chinese-ev-control-arms/">New Launch 2026: 30+ Premium Control Arms release</a> for Hongqi, Zeekr 007, NIO &amp; Li Auto L6 alongside our 726 online SKUs.</p>
        </div>
        <div class="grid-3" style="margin-bottom:28px;">
          {brand_cards}
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Brand / Group</th>
                <th>Key Models &amp; Platforms</th>
                <th>Sample MT / OE References</th>
                <th>Component Scope</th>
                <th>Program Status</th>
              </tr>
            </thead>
            <tbody>{launch_trs}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="prose" style="max-width:920px;">
          <span class="section-eyebrow">EV &amp; Export Chassis Metallurgy &amp; ODM Tooling</span>
          <h2>Why Global Distributors Source Chinese Car &amp; EV Suspension Parts Directly From Zhejiang MingTu</h2>
          <p>Chinese passenger vehicles, SUVs, and New Energy Vehicles (BYD, Chery, Jetour, NIO, Xpeng, Geely, Changan, JAC, Dongfeng Aeolus, BAIC, Wuling, Zeekr, Li Auto, and Hongqi) are entering Latin American, Middle Eastern, European, African, and CIS workshops in record numbers. Heavy EV battery packs (2,000&ndash;2,600 kg curb weights) and demanding export road conditions quickly expose low-grade cast aftermarket arms and under-spec ball joints.</p>
          <p>At <strong>Zhejiang MingTu Auto Parts Co., Ltd.</strong> (founded 2015, 30,000 m&sup2; IATF 16949:2016 plant, NQA #0559540), our suspension components are manufactured on <strong>650T&ndash;3,000T closed-die hot forging presses</strong>, <strong>in-house T6 heat treatment</strong>, <strong>40+ sets of 4/5-axis CNC machining centers (&plusmn;0.02mm tolerance)</strong>, 3-step Sa 2.5 sand blasting &amp; acid passivation (720&ndash;1,000h+ ASTM B117 salt spray), and 3D CMM verification.</p>
          <h2>Low MOQ Consolidation &amp; 20&ndash;35 Day ODM Tooling</h2>
          <p>Stocked SKUs start from <strong>MOQ 1 full carton</strong> and can be consolidated alongside <a href="/products/tesla-suspension-parts/">Tesla</a>, <a href="/products/audi-suspension-parts/">Audi</a>, <a href="/products/bmw-suspension-parts/">BMW</a>, and <a href="/products/mercedes-suspension-parts/">Mercedes-Benz</a> orders in a single shipment. Custom ODM runs start at <strong>100 pcs for control arms</strong> and <strong>200 pcs for tie rod ends, rack ends, stabilizer links, bushings, and ball joints</strong> (20&ndash;35 day first-article mold development), backed by our <strong>24-month / 100,000 km warranty</strong> and FOB, CIF, EXW, or DDP export.</p>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container" style="max-width:960px;">
        <span class="section-eyebrow">Chinese Vehicle Sourcing FAQs</span>
        <h2>Frequently Asked Questions &mdash; BYD, Chery, NIO, Xpeng, Geely &amp; Chinese Car Parts</h2>
        <div class="accordion-list">{faq_html}</div>
        <div class="cta-band" style="margin-top:44px;">
          <div>
            <h2>Need Pricing, Stock Status, or New Chinese Car Molds?</h2>
            <p>Email <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com" style="color:#FF8A54;">sarah@controlarmcn.com</a> (CC <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com" style="color:#FF8A54;">sarah@zjmingtu.com</a>) or WhatsApp Sarah Song for 24-hour factory quotes.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/contact-us-now/">Request Chinese Car Quote</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=ev["title"],
        description=ev["description"],
        canonical_path=canonical,
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Products", "/products/"), ("Chinese Cars & EVs", canonical)]),
            collection_ld,
            faq_ld,
        ],
        og_image=img_og_src("news-4"),
        og_image_alt=ev["h1"],
        preload_image=img_src("news-4"),
    )

def build_news_article_page(art):
    slug = art["slug"]
    canonical = f"/industry-news/{slug}/"
    related = [a for a in NEWS_ARTICLES if a["slug"] != slug][:3]
    rel_cards = "\n".join(f"""
    <article class="card">
      <div class="card-media">{img_tag(r['photo'], r['title'])}</div>
      <div class="card-body">
        <div style="font-family:var(--font-mono); font-size:12px; color:var(--brand-text); margin-bottom:6px;">{esc(r['date_display'])}</div>
        <h3 style="font-size:16px;"><a href="/industry-news/{r['slug']}/" style="color:var(--ink-900);">{esc(r['title'])}</a></h3>
        <a class="brand-card-cta" href="/industry-news/{r['slug']}/">Read Article &rarr;</a>
      </div>
    </article>
    """ for r in related)

    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": art["title"],
        "description": art["meta_desc"],
        "datePublished": art["date_iso"],
        "dateModified": max(art["date_iso"], DATE_PHASE4),
        "mainEntityOfPage": f"{SITE_URL}{canonical}",
        "image": f"{SITE_URL}{img_og_src(art['photo'])}",
        "author": {
            "@type": "Person",
            "name": AUTHOR_SARAH["name"],
            "jobTitle": "Export Manager",
            "worksFor": {"@type": "Organization", "name": "Zhejiang MingTu Auto Parts Co., Ltd."},
        },
        "publisher": {
            "@type": "Organization",
            "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}{img_og_src('logo')}"},
        },
    }

    body = f"""
    <section class="page-banner">
      {img_tag(art['photo'], art['title'], cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/industry-news/">Industry News</a><span>/</span>
          <span>{esc(art['date_display'])}</span>
        </nav>
        <h1>{esc(art['title'])}</h1>
        <div class="article-meta-bar">
          <span>Published: {esc(art['date_display'])}</span>
          <span>&bull;</span>
          <span>Author: {esc(AUTHOR_SARAH['name'])}, Export Manager</span>
          <span>&bull;</span>
          <span>{esc(art['category'])}</span>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:920px;">
        <figure class="article-hero-media">
          {img_tag(art['photo'], art['title'], lazy=False)}
        </figure>
        <article class="prose" style="max-width:none;">
          {art['body_html']}
        </article>
        {render_author_bio()}
        <div class="cta-band" style="margin-top:40px;">
          <div>
            <h2>Need Factory Pricing or Samples From Zhejiang MingTu?</h2>
            <p>Send your OE cross-reference list to Sarah Song for a 24-hour quotation (MOQ 1 carton stocked, 24-month warranty).</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/contact-us-now/">Request a Quote</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header-row" style="margin-bottom:24px;">
          <div>
            <span class="section-eyebrow">More News &amp; Engineering Insights</span>
            <h2>Related Articles From Zhejiang MingTu</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/industry-news/">View All Articles &rarr;</a>
        </div>
        <div class="grid-3">
          {rel_cards}
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=f"{art['title']} | Zhejiang MingTu",
        description=art["meta_desc"],
        canonical_path=canonical,
        active_nav="news",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Industry News", "/industry-news/"), (art["title"], canonical)]),
            article_ld,
        ],
        og_image=img_og_src(art["photo"]),
        og_image_alt=art["title"],
        preload_image=img_src(art["photo"]),
    )

def build_guides_hub():
    cards = "\n".join(f"""
    <article class="card">
      <div class="card-media">{img_tag(g['photo'], g['h1'])}</div>
      <div class="card-body">
        <div style="font-family:var(--font-mono); font-size:12px; color:var(--brand-text); margin-bottom:6px;">Engineering &amp; B2B Sourcing Guide &bull; By {esc(AUTHOR_SARAH['name'])}</div>
        <h3 style="font-size:17.5px;"><a href="/guides/{g['slug']}/" style="color:var(--ink-900);">{esc(g['h1'])}</a></h3>
        <p style="font-size:14px; color:var(--ink-500);">{esc(g['lead'])}</p>
        <a class="brand-card-cta" href="/guides/{g['slug']}/">Read Complete Guide &rarr;</a>
      </div>
    </article>
    """ for g in GEO_GUIDES)

    body = f"""
    <section class="page-banner">
      {img_tag('qual-1', 'Suspension Engineering and Sourcing Guides', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span>/</span><span>Engineering Guides</span></nav>
        <h1>Suspension Engineering &amp; B2B Sourcing Guides</h1>
        <p>Technical deep-dives on auditing Chinese control arm factories, forging vs. casting metallurgy, 6061-T6 vs. 6082-T6 vs. 7075 aluminum selection, and global FOB/CIF/DDP shipping.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills">
          <a class="brand-pill active" href="/guides/">Engineering Guides ({len(GEO_GUIDES)})</a>
          <a class="brand-pill" href="/industry-news/">Industry News ({len(NEWS_ARTICLES)})</a>
          <a class="brand-pill" href="/products/control-arms/">Forged Control Arms</a>
          <a class="brand-pill" href="/faqs/">FAQs</a>
        </div>
        <div class="grid-2">
          {cards}
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Control Arm Engineering & B2B Sourcing Guides | Zhejiang MingTu",
        description="B2B suspension guides: 12-point supplier audit, forged vs cast arms, 6061-T6 vs 6082-T6 vs 7075 aluminum & MingTu MOQ/FOB/DDP shipping.",
        canonical_path="/guides/",
        active_nav="news",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Home", "/"), ("Engineering Guides", "/guides/")]),
        preload_image=img_src("qual-1"),
    )

def build_geo_guide_page(g):
    slug = g["slug"]
    canonical = f"/guides/{slug}/"
    other_guides = [x for x in GEO_GUIDES if x["slug"] != slug]
    other_cards = "\n".join(f"""
    <a class="brand-card" href="/guides/{x['slug']}/">
      <div class="brand-card-top">
        <h3>{esc(x['h1'])}</h3>
        <span class="sku-badge">Guide</span>
      </div>
      <p>{esc(x['lead'])}</p>
      <span class="brand-card-cta">Read Guide &rarr;</span>
    </a>
    """ for x in other_guides)

    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(g["faqs"])
    )

    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": g["h1"],
        "description": g["description"],
        "datePublished": g["date_iso"],
        "dateModified": max(g["date_iso"], DATE_PHASE4),
        "mainEntityOfPage": f"{SITE_URL}{canonical}",
        "image": f"{SITE_URL}{img_og_src(g['photo'])}",
        "author": {
            "@type": "Person",
            "name": AUTHOR_SARAH["name"],
            "jobTitle": "Export Manager",
            "worksFor": {"@type": "Organization", "name": "Zhejiang MingTu Auto Parts Co., Ltd."},
        },
        "publisher": {
            "@type": "Organization",
            "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}{img_og_src('logo')}"},
        },
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in g["faqs"]
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag(g['photo'], g['h1'], cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/">Home</a><span>/</span>
          <a href="/guides/">Engineering Guides</a><span>/</span>
          <span>Guide</span>
        </nav>
        <h1>{esc(g['h1'])}</h1>
        <p>{esc(g['lead'])}</p>
        <div class="article-meta-bar">
          <span>Updated: {esc(max(g['date_iso'], DATE_PHASE4))}</span>
          <span>&bull;</span>
          <span>Author: {esc(AUTHOR_SARAH['name'])}, Export Manager</span>
          <span>&bull;</span>
          <span>Zhejiang MingTu Engineering Team</span>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:940px;">
        <div class="geo-tldr-box">
          <span class="geo-tldr-label">Executive Summary &bull; Key Engineering Takeaway</span>
          <p>{esc(g['tldr'])}</p>
        </div>

        <article class="prose" style="max-width:none;">
          {g['body_html']}
        </article>

        <div style="margin-top:44px;">
          <span class="section-eyebrow">Quick Answers</span>
          <h2 style="margin-bottom:18px;">Frequently Asked Questions</h2>
          <div class="accordion-list">{faq_html}</div>
        </div>

        {render_author_bio()}

        <div class="cta-band" style="margin-top:40px;">
          <div>
            <h2>Ready to Audit MingTu or Request a Factory Quotation?</h2>
            <p>Send your OE cross-reference list to Sarah Song for 24-hour pricing, PPAP Level 3 samples, or a live video factory tour.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/contact-us-now/">Request a Quote</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Continue Reading</span>
          <h2>More B2B Suspension Engineering &amp; Sourcing Guides</h2>
        </div>
        <div class="grid-3">
          {other_cards}
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=g["title"],
        description=g["description"],
        canonical_path=canonical,
        active_nav="news",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Home", "/"), ("Engineering Guides", "/guides/"), (g["h1"], canonical)]),
            article_ld,
            faq_ld,
        ],
        og_image=img_og_src(g["photo"]),
        og_image_alt=g["h1"],
        preload_image=img_src(g["photo"]),
    )

# ==========================================================================
# 14. PHASE 5 MULTILINGUAL SPANISH (/es/) PAGES (13 Pages with hreflang)
# ==========================================================================
def build_es_home():
    website_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Zhejiang MingTu Auto Parts Co., Ltd.",
        "url": f"{SITE_URL}/es/",
        "inLanguage": "es",
        "potentialAction": {
            "@type": "SearchAction",
            "target": f"{SITE_URL}/es/productos/?q={{search_term_string}}",
            "query-input": "required name=search_term_string",
        },
    }
    home_ld = [website_ld, make_breadcrumb_ld([("Inicio", "/es/")])]

    ptype_cards = []
    for pt in ES_PRODUCT_TYPES:
        cnt = sum(1 for r in ALL_CATALOG_ROWS if r.get("item") in pt["item_matches"])
        ptype_cards.append(f"""
        <a class="brand-card" href="/es/productos/{pt['es_slug']}/">
          <div class="brand-card-top">
            <h3 style="margin:0; font-size:17px;">{esc(pt['short_name'])}</h3>
            <span class="sku-badge">{cnt:,} SKUs</span>
          </div>
          <p>{esc(pt['lead'])}</p>
          <span class="brand-card-cta">Ver Especificaciones &rarr;</span>
        </a>
        """)
    ptype_cards.append("""
        <a class="brand-card" href="/es/productos/vehiculos-electricos-chinos/">
          <div class="brand-card-top">
            <h3 style="margin:0; font-size:17px;">Autos El&eacute;ctricos Chinos (EV)</h3>
            <span class="sku-badge">30+ Nuevos 2026</span>
          </div>
          <p>Brazos de control forjados para BYD, Zeekr 007, NIO ET5/ES6, Li Auto L6, Hongqi H5/H9/HS5 y Xpeng.</p>
          <span class="brand-card-cta">Ver Cat&aacute;logo EV Chino &rarr;</span>
        </a>
    """)

    brand_cards = []
    for eb in ES_BRAND_PAGES:
        en_slug = eb["en_slug"]
        b_meta = BRAND_CARDS_META[en_slug]
        b_sum = next(x for x in CATALOG_SUMMARY if x["slug"] == en_slug)
        photo_cnt = count_brand_photos(en_slug)
        icon_url = b_meta.get("catalog_icon")
        grid_icon_url = icon_url
        if icon_url and icon_url.endswith(".webp"):
            cand = icon_url[:-5] + "-thumb.webp"
            if os.path.exists(os.path.join(ROOT, cand.lstrip("/"))):
                grid_icon_url = cand
        icon_html = (
            f'<div class="brand-card-icon"><img src="{asset_url(grid_icon_url)}" alt="{esc(eb["brand_es"])} — brazos de control de aluminio forjado" loading="lazy" decoding="async" width="144" height="108" /></div>'
            if grid_icon_url
            else ""
        )
        brand_cards.append(f"""
        <a class="brand-card has-icon" href="/es/productos/{eb['es_slug']}/">
          <div class="brand-card-body-row">
            <div class="brand-card-info">
              <div class="brand-card-top">
                <h3 style="margin:0; font-size:17px;">{esc(eb['brand_es'])}</h3>
                <span class="sku-badge">{b_sum['count']} SKUs</span>
              </div>
              <p>{esc(eb['models_es'])}</p>
            </div>
            {icon_html}
          </div>
          <div class="brand-card-footer">
            <span class="brand-card-cta">Ver Cat&aacute;logo y N&deg; OE &rarr;</span>
            <span class="photo-count-badge">{photo_cnt} Fotos Reales</span>
          </div>
        </a>
        """)

    body = f"""
    <section class="hero">
      {img_tag('hero-home', 'Brazos de control de aluminio forjado, rótulas, terminales y bieletas fabricados por Zhejiang MingTu', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container hero-content">
        <span class="hero-kicker">F&aacute;brica Certificada IATF 16949:2016 &bull; Ruian, Zhejiang, China</span>
        <h1>Fabricante de Brazos de Control de Aluminio Forjado</h1>
        <p class="hero-lead">
          Proveedor directo para marcas OEM y distribuidores aftermarket con m&aacute;s de 7,000 SKUs ({TOTAL_SKUS:,} en l&iacute;nea) de brazos de control, bieletas, r&oacute;tulas, terminales de direcci&oacute;n y bujes. Prensas de forjado de 650T&ndash;3,000T, CNC de 4/5 ejes (&plusmn;0.02 mm) y laboratorio propio.
        </p>
        <div class="hero-actions">
          <a class="btn btn-primary" href="/es/productos/">Buscar {TOTAL_SKUS:,} SKUs en L&iacute;nea</a>
          <a class="btn btn-outline-light" href="/es/contacto/">Solicitar Cotizaci&oacute;n (RFQ)</a>
          <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp Directo</a>
        </div>
        <form id="hero-oe-search-form" data-search-base="/es/productos/" class="hero-search" role="search">
          <input id="hero-oe-search-input" type="search" placeholder="Buscar N&deg; OE / MT o veh&iacute;culo" aria-label="Buscar número OE o MT" />
          <button type="submit" class="btn btn-primary">Buscar Cat&aacute;logo</button>
        </form>
        <div class="hero-search-hint">
          B&uacute;squedas populares:
          <button type="button" data-sample-q="1044321-00-F">1044321-00-F (Tesla)</button>
          <button type="button" data-sample-q="31126777851">31126777851 (BMW E46)</button>
          <button type="button" data-sample-q="8E0407505A">8E0407505A (Audi A4)</button>
          <button type="button" data-sample-q="2023302607">2023302607 (Mercedes)</button>
        </div>
      </div>
    </section>

    <section class="spec-strip" aria-label="Especificaciones Clave de Fábrica">
      <div class="container">
        <div class="spec-grid">
          <div class="spec-item">
            <div class="spec-val">30,000<span> m&sup2;</span></div>
            <div class="spec-label">Planta Propia Integrada</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">7,000<span>+</span></div>
            <div class="spec-label">SKUs en 5 L&iacute;neas &bull; MOQ 1 Caja</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">650T&ndash;3,000<span>T</span></div>
            <div class="spec-label">Prensas de Forjado en Caliente</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">&plusmn;0.02<span>mm</span></div>
            <div class="spec-label">40+ Centros CNC de 4 y 5 Ejes</div>
          </div>
          <div class="spec-item">
            <div class="spec-val">24<span> Meses</span></div>
            <div class="spec-label">Garant&iacute;a o 100,000 km</div>
          </div>
        </div>
      </div>
    </section>

    {render_trust_strip("es")}

    <section class="section">
      <div class="container">
        <div class="prose" style="max-width:920px;">
          <span class="section-eyebrow">Sobre Nosotros &bull; Zhejiang MingTu Auto Parts Co., Ltd.</span>
          <h2>Respaldados por el Mercado Interno Chino y Confiables para Clientes Globales</h2>
          <p>Somos un fabricante chino cuyo negocio ha crecido desde el mercado interno. Contamos con una operaci&oacute;n s&oacute;lida en China, donde nuestros productos gozan de una excelente reputaci&oacute;n y disponemos de agentes establecidos en las principales ciudades del pa&iacute;s.</p>
          <p>Creemos que esto constituye un indicador importante de la fiabilidad y consistencia de nuestros productos. Una f&aacute;brica que ha atendido al mercado interno chino durante muchos a&ntilde;os, con calidad constante y responsabilidad, ha sido puesta a prueba por la demanda local a largo plazo. En contraste, una f&aacute;brica que produce &uacute;nicamente para exportaci&oacute;n no siempre demuestra el mismo nivel de constancia en su calidad.</p>
          <p>Por ello, nuestra presencia consolidada en China tambi&eacute;n refleja la estabilidad y confiabilidad de nuestra fabricaci&oacute;n. Invitamos con total confianza a clientes nuevos y actuales de todo el mundo a ponerse en contacto con nosotros.</p>
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Marcas de Mayor Demanda con Fotos Reales de F&aacute;brica</span>
            <h2>Cat&aacute;logos Principales por Plataforma Vehicular</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/es/productos/">Ver Todos los {TOTAL_SKUS:,} SKUs &rarr;</a>
        </div>
        <div class="grid-2">
          {''.join(brand_cards)}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Suministro Integral de Chasis y Suspensi&oacute;n</span>
          <h2>5 L&iacute;neas de Producto + Programa EV Chino 2026</h2>
        </div>
        <div class="grid-3">
          {''.join(ptype_cards)}
        </div>
      </div>
    </section>

    {render_why_mingtu_table("es")}

    {render_gated_catalog_section("es", "es-home-download-catalog")}

    <section class="section section-alt">
      <div class="container">
        <div class="cta-band">
          <div>
            <h2>&iquest;Necesita Cotizaci&oacute;n Directa de F&aacute;brica?</h2>
            <p>Env&iacute;e su listado de n&uacute;meros OE o c&oacute;digos MT a Sarah Song (sarah@controlarmcn.com / sarah@zjmingtu.com) y reciba precios FOB, CIF o DDP en 24 horas.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/es/contacto/">Solicitar Cotizaci&oacute;n</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Fabricante de Brazos de Control de Aluminio Forjado (IATF 16949) | Zhejiang MingTu",
        description="Fábrica IATF 16949 en China de brazos de control forjados y suspensión (7,000+ SKUs). MOQ 1 caja stock, ODM 100 pzas brazos / 200 otras piezas.",
        canonical_path="/es/",
        active_nav="home",
        body_html=body,
        json_ld=home_ld,
        preload_image=img_src("hero-home"),
        lang="es",
    )


def build_es_products():
    brand_cards = []
    for eb in ES_BRAND_PAGES:
        en_slug = eb["en_slug"]
        b_meta = BRAND_CARDS_META[en_slug]
        b_sum = next(x for x in CATALOG_SUMMARY if x["slug"] == en_slug)
        photo_cnt = count_brand_photos(en_slug)
        icon_url = b_meta.get("catalog_icon")
        grid_icon_url = icon_url
        if icon_url and icon_url.endswith(".webp"):
            cand = icon_url[:-5] + "-thumb.webp"
            if os.path.exists(os.path.join(ROOT, cand.lstrip("/"))):
                grid_icon_url = cand
        icon_html = (
            f'<div class="brand-card-icon"><img src="{asset_url(grid_icon_url)}" alt="{esc(eb["brand_es"])} — catálogo de suspensión forjada" loading="lazy" decoding="async" width="144" height="108" /></div>'
            if grid_icon_url
            else ""
        )
        brand_cards.append(f"""
        <a class="brand-card has-icon" href="/es/productos/{eb['es_slug']}/">
          <div class="brand-card-body-row">
            <div class="brand-card-info">
              <div class="brand-card-top">
                <h3 style="margin:0; font-size:17px;">{esc(eb['brand_es'])}</h3>
                <span class="sku-badge">{b_sum['count']} SKUs</span>
              </div>
              <p>{esc(eb['models_es'])}</p>
            </div>
            {icon_html}
          </div>
          <div class="brand-card-footer">
            <span class="brand-card-cta">Explorar Cat&aacute;logo &rarr;</span>
            <span class="photo-count-badge">{photo_cnt} Fotos Reales</span>
          </div>
        </a>
        """)

    ptype_cards = []
    for pt in ES_PRODUCT_TYPES:
        cnt = sum(1 for r in ALL_CATALOG_ROWS if r.get("item") in pt["item_matches"])
        ptype_cards.append(f"""
        <a class="brand-card" href="/es/productos/{pt['es_slug']}/">
          <div class="brand-card-top">
            <h3 style="margin:0; font-size:17px;">{esc(pt['short_name'])}</h3>
            <span class="sku-badge">{cnt:,} SKUs</span>
          </div>
          <p>{esc(pt['lead'])}</p>
          <span class="brand-card-cta">Ver Especificaciones &rarr;</span>
        </a>
        """)
    ptype_cards.append("""
        <a class="brand-card" href="/es/productos/vehiculos-electricos-chinos/">
          <div class="brand-card-top">
            <h3 style="margin:0; font-size:17px;">Autos El&eacute;ctricos Chinos (EV)</h3>
            <span class="sku-badge">30+ Nuevos 2026</span>
          </div>
          <p>Brazos de control forjados para BYD, Zeekr 007, NIO ET5/ES6, Li Auto L6, Hongqi y Xpeng.</p>
          <span class="brand-card-cta">Explorar Cat&aacute;logo EV &rarr;</span>
        </a>
    """)

    body = f"""
    <section class="page-banner">
      {img_tag('products-1', 'Catálogo de brazos de control y suspensión forjada Zhejiang MingTu', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/es/">Inicio</a><span>/</span><span>Productos</span>
        </nav>
        <h1>Cat&aacute;logo de Brazos de Control y Piezas de Suspensi&oacute;n</h1>
        <p>M&aacute;s de 7,000 SKUs totales de suministro directo de f&aacute;brica ({TOTAL_SKUS:,} SKUs en l&iacute;nea con referencias cruzadas OE). Filtre por n&uacute;mero OE, c&oacute;digo MT, marca o tipo de pieza y agregue a su cotizaci&oacute;n RFQ.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Explorar por L&iacute;nea de Producto</span>
          <h2>5 L&iacute;neas de Suspensi&oacute;n + Serie EV China</h2>
        </div>
        <div class="grid-3">{''.join(ptype_cards)}</div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Marcas Principales en Espa&ntilde;ol</span>
          <h2>Cat&aacute;logos Destacados con Fotograf&iacute;a Real de Planta</h2>
          <p>Tambi&eacute;n cubrimos <a href="/products/land-rover-jaguar-suspension-parts/">Land Rover &amp; Jaguar</a>, <a href="/products/volvo-suspension-parts/">Volvo</a>, <a href="/products/ford-lincoln-suspension-parts/">Ford / Lincoln / Mazda</a>, <a href="/products/chevrolet-suspension-parts/">Chevrolet / GM</a>, <a href="/products/chrysler-dodge-jeep/">Chrysler / Dodge / Jeep</a>, <a href="/products/japanese-car-suspension-parts/">Autos Japoneses</a> y <a href="/products/hyundai-and-kia-suspension-parts/">Hyundai / Kia</a>.</p>
        </div>
        <div class="grid-2">{''.join(brand_cards)}</div>
      </div>
    </section>

    <section class="section" id="busqueda-global">
      <div class="container">
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Buscador en Vivo de Referencias Cruzadas OE</span>
            <h2>Buscar en los {TOTAL_SKUS:,} SKUs en L&iacute;nea</h2>
            <p style="margin:0;">Haga clic en <strong>+ Quote</strong> en cualquier pieza para sumarla a su lista RFQ o exporte los resultados filtrados a CSV.</p>
          </div>
          <a class="btn btn-primary" href="/es/contacto/">Solicitar Excel Completo (7,000+ SKUs)</a>
        </div>
        {render_catalog_widget("/data/catalog/all-parts.json", "All Brands", is_global=True)}
      </div>
    </section>

    {render_gated_catalog_section("es", "es-products-download-catalog")}
    """
    return render_layout(
        title=f"Catálogo de Brazos de Control y Suspensión ({TOTAL_SKUS:,} SKUs en Línea) | MingTu",
        description=f"Busque entre {TOTAL_SKUS:,} SKUs en línea (7,000+ en fábrica) de brazos de control forjados, bieletas, rótulas, terminales y bujes para Tesla, Audi, BMW y Mercedes.",
        canonical_path="/es/productos/",
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=make_breadcrumb_ld([("Inicio", "/es/"), ("Productos", "/es/productos/")]),
        preload_image=img_src("products-1"),
        lang="es",
    )


def build_es_contact():
    body = f"""
    <section class="page-banner">
      {img_tag('home-factory-1', 'Planta de Zhejiang MingTu Auto Parts en Ruian, Zhejiang', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/es/">Inicio</a><span>/</span><span>Contacto y Cotizaci&oacute;n</span></nav>
        <h1>Contacto y Solicitud de Cotizaci&oacute;n (RFQ)</h1>
        <p>Atenci&oacute;n directa de f&aacute;brica con soporte t&eacute;cnico en exportaci&oacute;n. Comparta sus n&uacute;meros OE, cantidades estimadas o planos 3D para recibir cotizaci&oacute;n en menos de 24 horas.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="grid-2 grid-contact">
          <div class="card">
            <div class="card-body card-body-lg">
              <span class="section-eyebrow">Cotizaci&oacute;n Directa de F&aacute;brica</span>
              <h2 style="margin-bottom:8px;">Env&iacute;e su Solicitud de Repuestos</h2>
              <p style="font-size:14.5px; margin-bottom:22px;">Las piezas que haya a&ntilde;adido con <strong>+ Quote</strong> se precargan autom&aacute;ticamente abajo. Su solicitud llega directamente a <strong>sarah@controlarmcn.com</strong> (CC: <strong>sarah@zjmingtu.com</strong>) o puede enviarla por WhatsApp.</p>

              <form id="mt-rfq-form">
                <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none;" aria-hidden="true" />
                <div class="form-grid">
                  <div class="form-field">
                    <label for="rfq-name">Su Nombre *</label>
                    <input id="rfq-name" type="text" class="input" required placeholder="Ej. Carlos M&eacute;ndez" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-company">Nombre de la Empresa *</label>
                    <input id="rfq-company" type="text" class="input" required placeholder="Ej. Autopartes del Norte S.A." />
                  </div>
                  <div class="form-field">
                    <label for="rfq-email">Correo Empresarial *</label>
                    <input id="rfq-email" type="email" class="input" required placeholder="compras@empresa.com" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-phone">WhatsApp / Tel&eacute;fono</label>
                    <input id="rfq-phone" type="tel" class="input" placeholder="+52 / +34 / +1 / +57 ..." />
                  </div>
                  <div class="form-field">
                    <label for="rfq-country">Pa&iacute;s / Puerto de Destino</label>
                    <input id="rfq-country" type="text" class="input" placeholder="Ej. M&eacute;xico (Manzanillo) / Espa&ntilde;a (Valencia)" />
                  </div>
                  <div class="form-field">
                    <label for="rfq-incoterm">Incoterm Preferido</label>
                    <select id="rfq-incoterm" class="select">
                      <option value="FOB Ningbo / Shanghai">FOB Ningbo / Shanghai</option>
                      <option value="CIF">CIF (Costo, Seguro y Flete)</option>
                      <option value="DDP">DDP (Entregado Derechos Pagados)</option>
                      <option value="EXW">EXW (En F&aacute;brica)</option>
                    </select>
                  </div>
                  <div class="form-field full">
                    <label for="rfq-parts">N&uacute;meros OE / C&oacute;digos MT / Cantidades / Requisitos *</label>
                    <textarea id="rfq-parts" class="textarea" required placeholder="Ejemplo:&#10;1. OE 1044321-00-F (Tesla Model 3 Superior Izq) - 100 pzas&#10;2. OE 31126777851 (BMW E46 Inferior Izq) - 200 pzas"></textarea>
                  </div>
                </div>
                <div id="rfq-status" class="rfq-status" style="margin-top:14px;" role="status" aria-live="polite"></div>
                <div style="display:flex; flex-wrap:wrap; gap:10px; margin-top:20px;">
                  <button type="submit" id="rfq-submit-btn" class="btn btn-primary">Enviar Cotizaci&oacute;n por Correo</button>
                  <button type="button" id="rfq-send-whatsapp" class="btn btn-whatsapp">Enviar por WhatsApp</button>
                  <button type="button" id="rfq-copy-btn" class="btn btn-outline">Copiar Texto</button>
                </div>
              </form>
            </div>
          </div>

          <div style="display:flex; flex-direction:column; gap:20px;">
            <div class="contact-card">
              <span class="section-eyebrow">Sede de F&aacute;brica</span>
              <h2 style="margin-bottom:8px; font-size:1.25rem;">Zhejiang MingTu Auto Parts Co., Ltd.</h2>
              <div class="contact-row">
                <span class="contact-label">Direcci&oacute;n de Planta</span>
                <span class="contact-val">No.655, Dongyi Rd., Nanbing Street, Ruian City, Zhejiang, China</span>
              </div>
              <div class="contact-row">
                <span class="contact-label">Ventas Internacionales (Sarah Song)</span>
                <span class="contact-val">
                  <a href="mailto:sarah@controlarmcn.com?cc=sarah@zjmingtu.com">sarah@controlarmcn.com</a><br />
                  <a href="mailto:sarah@zjmingtu.com?cc=sarah@controlarmcn.com">sarah@zjmingtu.com</a>
                </span>
              </div>
              <div class="contact-row">
                <span class="contact-label">WhatsApp Directo</span>
                <span class="contact-val"><a href="https://wa.me/8613587992001" target="_blank" rel="noopener">+86-13587992001</a></span>
              </div>
              <div class="contact-row">
                <span class="contact-label">Tel&eacute;fono</span>
                <span class="contact-val"><a href="tel:+8657766751198">+86-577-66751198</a> / <a href="tel:+8657766751197">66751197</a></span>
              </div>
              <div class="contact-row">
                <span class="contact-label">Puertos de Embarque</span>
                <span class="contact-val">Ningbo, Shanghai y Guangzhou</span>
              </div>
            </div>

            <div class="card">
              <div class="map-frame">
                <iframe
                  title="Ubicación de fábrica Zhejiang MingTu Auto Parts — Ruian, Zhejiang, China"
                  src="https://maps.google.com/maps?q=27.683518,120.681785+(Zhejiang+MingTu+Auto+Parts+Co.,+Ltd.)&amp;t=&amp;z=15&amp;ie=UTF8&amp;iwloc=B&amp;output=embed"
                  loading="lazy"
                  referrerpolicy="no-referrer-when-downgrade"
                  allowfullscreen></iframe>
              </div>
              <div class="card-body">
                <h3 style="margin-bottom:4px; font-size:1.05rem;">Visite Nuestra Planta en Ruian, Zhejiang</h3>
                <p style="font-size:13.5px; margin:0;">No.655, Dongyi Rd., Nanbing Street, Ruian Hi-Tech Industrial Park (浙江名途汽车配件有限公司). Recibimos auditor&iacute;as presenciales, inspecciones SGS/TUV y recorridos en vivo por videollamada.</p>
                <div class="map-actions">
                  <a class="btn btn-primary btn-sm" href="https://www.google.com/maps/search/?api=1&amp;query=27.683518,120.681785" target="_blank" rel="noopener">Abrir en Google Maps</a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title="Contacto y Cotización Directa de Fábrica (RFQ) | Zhejiang MingTu",
        description="Cotice brazos de control forjados directo de fábrica en Ruian, China. Correo sarah@controlarmcn.com / sarah@zjmingtu.com o WhatsApp +86-13587992001.",
        canonical_path="/es/contacto/",
        active_nav="contact",
        body_html=body,
        json_ld=make_breadcrumb_ld([("Inicio", "/es/"), ("Contacto", "/es/contacto/")]),
        preload_image=img_src("home-factory-1"),
        lang="es",
    )


def build_es_brand_page(eb):
    es_slug = eb["es_slug"]
    en_slug = eb["en_slug"]
    brand_es = eb["brand_es"]
    canonical = f"/es/productos/{es_slug}/"
    b_sum = next(x for x in CATALOG_SUMMARY if x["slug"] == en_slug)
    meta = BRAND_CARDS_META[en_slug]
    count = b_sum["count"]
    brand_rows = BRAND_CATALOGS.get(en_slug, [])
    photo_rows = [r for r in brand_rows if r.get("img")]

    pills = "\n".join(
        f'<a class="brand-pill {"active" if x["es_slug"] == es_slug else ""}" href="/es/productos/{x["es_slug"]}/">{esc(x["brand_es"])}</a>'
        for x in ES_BRAND_PAGES
    ) + ' <a class="brand-pill" href="/es/productos/vehiculos-electricos-chinos/">EV Chinos</a> <a class="brand-pill" href="/es/productos/">Todos los SKUs</a>'

    cards_html = []
    for r in photo_rows[:24]:
        oe_primary = re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
        w_attr = f' width="{int(r["w"])}"' if r.get("w") else ""
        h_attr = f' height="{int(r["h"])}"' if r.get("h") else ""
        part_url = r.get("part_url") or f"/products/{en_slug}/"
        cards_html.append(
            f"""<figure class="sku-seo-card" data-seo-mt="{esc(r['mt'])}">
              <div class="sku-seo-img-wrap">
                <img src="{esc(r['img'])}" alt="{esc(brand_es)} {esc(r['item'])} OE {esc(oe_primary)} — MT {esc(r['mt'])}"{w_attr}{h_attr} loading="lazy" decoding="async" />
              </div>
              <figcaption class="sku-seo-cap">
                <span class="sku-seo-mt">{esc(r['mt'])} &middot; {esc(r['item'])}</span>
                <span class="sku-seo-oe">OE: {esc(oe_primary)}</span>
                <span class="sku-seo-app">{esc(r['app'])}</span>
                <a class="sku-seo-link" href="{esc(part_url)}">Ver Ficha T&eacute;cnica &rarr;</a>
              </figcaption>
            </figure>"""
        )

    icon_url = meta.get("catalog_icon")
    og_icon = meta.get("catalog_icon_og")
    icon_alt = f"Serie de brazos de control forjados para {brand_es} — Zhejiang MingTu"
    banner_icon_html = (
        f"""<button type="button" class="banner-icon-card" data-lightbox-static="{esc(asset_url(icon_url))}" data-lightbox-title="{esc(brand_es)}" data-lightbox-caption="{esc(icon_alt)}" aria-label="Ampliar foto de catálogo {esc(brand_es)}">
              <img src="{esc(asset_url(icon_url))}" alt="{esc(icon_alt)}" width="360" height="270" fetchpriority="high" decoding="async" />
              <span class="banner-icon-caption">Serie de F&aacute;brica &bull; Clic para Ampliar</span>
            </button>"""
        if icon_url
        else ""
    )
    banner_inner_cls = "container page-banner-inner page-banner-split" if icon_url else "container page-banner-inner"

    es_faqs = [
        (
            f"¿Cuál es el pedido mínimo (MOQ) y la garantía para brazos de control {brand_es}?",
            f"Para referencias {brand_es} en inventario, el pedido mínimo (MOQ) es de solo 1 caja completa para facilitar pruebas de mercado. Para desarrollos ODM o lotes dedicados, el MOQ es de 100 piezas para brazos de control y 200 piezas para terminales de dirección, bieletas, bujes y rótulas. Todos nuestros productos cuentan con garantía de fábrica de 24 meses o 100,000 km.",
        ),
        (
            f"¿Qué aleación y proceso utilizan en los brazos de suspensión {brand_es}?",
            "Utilizamos lingotes certificados de aluminio 6061-T6 y 6082-T6 forjados en caliente en nuestras prensas de 650T–3,000T, con tratamiento térmico T6 en planta, mecanizado CNC de 4 y 5 ejes (±0.02 mm) y verificación 3D CMM bajo certificación IATF 16949:2016 (NQA #0559540).",
        ),
        (
            f"¿Ofrecen envíos DDP y marca privada para distribuidores en Latinoamérica, España y EE. UU.?",
            "Sí. Exportamos bajo términos FOB (Ningbo/Shanghai/Guangzhou), CIF, EXW y DDP puerta a puerta, con grabado láser de su marca y cajas impresas personalizadas.",
        ),
    ]
    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(es_faqs)
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in es_faqs
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag('hero-home', eb['h1'], cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="{banner_inner_cls}">
        <div class="page-banner-copy">
          <nav class="breadcrumbs" aria-label="Breadcrumb">
            <a href="/es/">Inicio</a><span>/</span>
            <a href="/es/productos/">Productos</a><span>/</span>
            <span>{esc(brand_es)}</span>
          </nav>
          <h1>{esc(eb['h1'])}</h1>
          <p>{esc(eb['lead'])}</p>
          <div class="banner-actions">
            <a class="btn btn-primary btn-sm" href="#fotos-fabrica">Ver Fotos Reales ({len(photo_rows)} SKUs) &darr;</a>
            <a class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
        {banner_icon_html}
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills" aria-label="Cambiar marca vehicular">{pills}</div>
        {render_catalog_widget(f"/data/catalog/{en_slug}.json", b_sum["brand"], is_global=False)}
      </div>
    </section>

    <section class="section section-alt" id="fotos-fabrica" style="content-visibility:auto; contain-intrinsic-size: 900px;">
      <div class="container">
        <span class="section-eyebrow">Fotograf&iacute;a Real de F&aacute;brica</span>
        <h2>Muestra de Piezas {esc(brand_es)} Fotografiadas en Planta ({len(photo_rows)} SKUs con Foto)</h2>
        <p>Piezas reales de aluminio forjado fabricadas en nuestra planta de Ruian, Zhejiang. Haga clic en cualquier ficha t&eacute;cnica para ver referencias cruzadas OE y a&ntilde;adir a su cotizaci&oacute;n RFQ.</p>
        <div class="sku-seo-gallery">{''.join(cards_html)}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="prose" style="max-width:920px;">
          <span class="section-eyebrow">Gu&iacute;a T&eacute;cnica y Suministro B2B</span>
          {eb['prose_html']}
        </div>
      </div>
    </section>

    <section class="section section-alt">
      <div class="container" style="max-width:920px;">
        <span class="section-eyebrow">Preguntas Frecuentes Mayoristas</span>
        <h2>Preguntas Frecuentes &mdash; Suspensi&oacute;n {esc(brand_es)}</h2>
        <div class="accordion-list">{faq_html}</div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="cta-band">
          <div>
            <h2>&iquest;Desea Lista de Precios de F&aacute;brica para {esc(brand_es)}?</h2>
            <p>Env&iacute;e sus c&oacute;digos OE a Sarah Song (sarah@controlarmcn.com / sarah@zjmingtu.com) para recibir disponibilidad de stock y cotizaci&oacute;n FOB/CIF/DDP en 24 horas.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/es/contacto/">Solicitar Cotizaci&oacute;n</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=eb["title"],
        description=eb["description"],
        canonical_path=canonical,
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=[
            make_breadcrumb_ld([("Inicio", "/es/"), ("Productos", "/es/productos/"), (brand_es, canonical)]),
            faq_ld,
        ],
        og_image=og_icon,
        og_image_alt=icon_alt if og_icon else None,
        og_image_dims=(1200, 900) if og_icon else None,
        preload_image=asset_url(icon_url) if icon_url else img_src("hero-home"),
        lang="es",
    )


def build_es_product_type_page(pt):
    es_slug = pt["es_slug"]
    canonical = f"/es/productos/{es_slug}/"
    matching_rows = [r for r in ALL_CATALOG_ROWS if r.get("item") in pt["item_matches"]]
    total_cnt = len(matching_rows)

    # Pick 12 representative SKUs across brands (photographed first)
    featured = []
    seen_urls = set()
    for photo_first in (True, False):
        for r in matching_rows:
            if len(featured) >= 12:
                break
            if bool(r.get("img")) != photo_first:
                continue
            pu = r.get("part_url")
            if not pu or pu in seen_urls:
                continue
            seen_urls.add(pu)
            featured.append(r)

    feat_cards = []
    for r in featured:
        oe_primary = re.split(r"[/,\s]+", str(r.get("oe") or "").strip())[0]
        mt_lbl = str(r.get("mt") or "").strip() or "Bajo pedido"
        thumb_html = (
            f'<div class="sku-seo-img-wrap" style="margin-bottom:10px; border-radius:8px; overflow:hidden;"><img src="{esc(r["img"])}" alt="{esc(pt["short_name"])} {esc(r["brand"])} OE {esc(oe_primary)}" width="{int(r.get("w") or 400)}" height="{int(r.get("h") or 300)}" loading="lazy" decoding="async" /></div>'
            if r.get("img")
            else ""
        )
        feat_cards.append(f"""
        <a class="part-related-card" href="{esc(r['part_url'])}">
          <div>
            {thumb_html}
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
              <span class="sku-badge">MT {esc(mt_lbl)}</span>
              <span style="font-size:12px; color:var(--ink-500);">{esc(r['brand'])}</span>
            </div>
            <div style="font-family:var(--font-mono); font-size:12.5px; font-weight:600; color:var(--ink-900); margin-bottom:4px; word-break:break-word;">OE: {esc(oe_primary)}</div>
            <div style="font-size:13px; color:var(--ink-700); margin-bottom:6px;">{esc(r.get('desc'))}</div>
            <div style="font-size:12.5px; color:var(--ink-500); margin-bottom:10px;">{esc(r.get('app'))}</div>
          </div>
          <span class="brand-card-cta">Ver Ficha T&eacute;cnica &rarr;</span>
        </a>
        """)

    pills = "\n".join(
        f'<a class="brand-pill {"active" if x["es_slug"] == es_slug else ""}" href="/es/productos/{x["es_slug"]}/">{esc(x["short_name"])}</a>'
        for x in ES_PRODUCT_TYPES
    ) + ' <a class="brand-pill" href="/es/productos/vehiculos-electricos-chinos/">EV Chinos</a>'

    es_faqs = [
        (
            f"¿Qué certificaciones respaldan los {pt['short_name'].lower()} de Zhejiang MingTu?",
            "Toda nuestra producción se realiza en nuestra planta integrada de 30,000 m² en Ruian, Zhejiang, certificada IATF 16949:2016 (NQA #0559540, vigente hasta el 19 de diciembre de 2027), ISO 14001:2015 e ISO 45001:2018.",
        ),
        (
            f"¿Cuál es el pedido mínimo (MOQ) y la garantía en {pt['short_name'].lower()}?",
            (
                "Ofrecemos MOQ desde 1 caja completa en referencias en stock. Para producción dedicada/ODM, el MOQ es de 100 piezas por modelo en brazos de control (200 piezas en terminales de dirección, bieletas, bujes y rótulas), con garantía de fábrica de 24 meses o 100,000 km."
                if es_slug == "brazos-de-control"
                else "Ofrecemos MOQ desde 1 caja completa en referencias en stock. Para producción dedicada/ODM, el MOQ es de 200 piezas por modelo en terminales de dirección, bieletas, bujes y rótulas (100 piezas en brazos de control), con garantía de fábrica de 24 meses o 100,000 km."
            ),
        ),
    ]
    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(es_faqs)
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in es_faqs
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag(pt['hero_img'], pt['h1'], cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/es/">Inicio</a><span>/</span>
          <a href="/es/productos/">Productos</a><span>/</span>
          <span>{esc(pt['short_name'])}</span>
        </nav>
        <h1>{esc(pt['h1'])}</h1>
        <p>{esc(pt['lead'])} &mdash; <strong>{total_cnt:,} SKUs verificados en l&iacute;nea</strong> dentro de nuestro cat&aacute;logo total de 7,000+ referencias.</p>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="brand-pills">{pills}</div>
        <div class="prose" style="max-width:920px;">
          <span class="section-eyebrow">Ingenier&iacute;a de Chasis IATF 16949:2016</span>
          {pt['body_html']}
        </div>
      </div>
    </section>

    <section class="section section-alt" id="featured-parts" style="content-visibility:auto; contain-intrinsic-size: 900px;">
      <div class="container">
        <div class="section-header-row" style="margin-bottom:24px;">
          <div>
            <span class="section-eyebrow">Fichas T&eacute;cnicas Destacadas</span>
            <h2>SKUs Verificados de {esc(pt['short_name'])}</h2>
          </div>
          <a class="btn btn-outline btn-sm" href="/es/productos/">Buscar Todos ({total_cnt:,}) &rarr;</a>
        </div>
        <div class="grid-3">{''.join(feat_cards)}</div>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:920px;">
        <span class="section-eyebrow">Preguntas Frecuentes</span>
        <h2>Consultas Frecuentes sobre {esc(pt['short_name'])}</h2>
        <div class="accordion-list">{faq_html}</div>
        <div class="cta-band" style="margin-top:40px;">
          <div>
            <h2>Solicite Cotizaci&oacute;n de {esc(pt['short_name'])}</h2>
            <p>Env&iacute;e sus n&uacute;meros OE a Sarah Song para recibir precios de f&aacute;brica, plazos de entrega y opciones FOB/CIF/DDP.</p>
          </div>
          <div style="display:flex; gap:12px; flex-wrap:wrap;">
            <a class="btn btn-primary" href="/es/contacto/">Solicitar Cotizaci&oacute;n</a>
            <a class="btn btn-whatsapp" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
          </div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=pt["title"],
        description=pt["description"],
        canonical_path=canonical,
        active_nav="products",
        body_html=body,
        json_ld=[
            make_breadcrumb_ld([("Inicio", "/es/"), ("Productos", "/es/productos/"), (pt["short_name"], canonical)]),
            faq_ld,
        ],
        preload_image=img_src(pt["hero_img"]),
        lang="es",
    )


def build_es_chinese_ev():
    ev = ES_CHINESE_EV
    canonical = f"/es/productos/{ev['es_slug']}/"
    ch_total = len(BRAND_CATALOGS.get("chinese-ev-suspension-parts", []))
    launch_trs = "\n".join(
        f'<tr><td><strong>{esc(b)}</strong></td><td>{esc(m)}</td><td class="oe-cell">{esc(ref)}</td><td>{esc(scope)}</td><td><span class="sku-badge">{esc(st)}</span></td></tr>'
        for b, m, ref, scope, st in CHINESE_EV_PAGE["new_launch_rows"]
    )
    es_faqs = [
        (
            "¿Qué marcas de autos y vehículos eléctricos chinos incluye el catálogo en línea de MingTu?",
            f"Publicamos {ch_total:,} SKUs en línea para 10 marcas chinas: Chery (215 SKUs incl. Tiggo/Arrizo/Jetour/Exeed), BYD (119 SKUs incl. Atto 3, Dolphin, Seagull, Song Plus, Qin Plus y F3), Dongfeng Aeolus (72), Geely (63), JAC (63), Changan (62), NIO (41), BAIC (37), Wuling/Baojun (35) y Xpeng (19), además de los moldes 2026 para Zeekr 007, Li Auto L6 y Hongqi.",
        ),
        (
            "¿Pueden cotizar referencias que aún muestran 'On request' en el código de fábrica MT?",
            "Sí. Publicamos el catálogo por número OE y modelo vehicular para que pueda cotizar de inmediato mientras finalizamos los códigos internos MT y fotos de estudio. Solo haga clic en '+ Add to RFQ' o envíenos el número OE por WhatsApp.",
        ),
    ]
    faq_html = "\n".join(
        f"""<details class="accordion-item"{' open' if i == 0 else ''}>
              <summary>{esc(q)}</summary>
              <div class="accordion-body"><p>{esc(a)}</p></div>
            </details>"""
        for i, (q, a) in enumerate(es_faqs)
    )
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in es_faqs
        ],
    }

    body = f"""
    <section class="page-banner">
      {img_tag('news-4', 'Brazos de control y suspensión para autos y vehículos eléctricos chinos BYD Chery NIO Xpeng Geely Changan JAC', cls='hero-bg', lazy=False, fetch_high=True)}
      <div class="hero-overlay"></div>
      <div class="container page-banner-inner">
        <nav class="breadcrumbs" aria-label="Breadcrumb">
          <a href="/es/">Inicio</a><span>/</span>
          <a href="/es/productos/">Productos</a><span>/</span>
          <span>Autos y EV Chinos</span>
        </nav>
        <h1>{esc(ev['h1'])}</h1>
        <p>{esc(ev['lead'])}</p>
        <div class="banner-actions">
          <a class="btn btn-primary btn-sm" href="#catalogo-autos-chinos">Buscar {ch_total:,} SKUs en L&iacute;nea &darr;</a>
          <a class="btn btn-whatsapp btn-sm" href="https://wa.me/8613587992001" target="_blank" rel="noopener">WhatsApp +86-13587992001</a>
        </div>
      </div>
    </section>

    <section class="section" id="catalogo-autos-chinos">
      <div class="container">
        <div class="brand-pills">
          <a class="brand-pill" href="/es/productos/brazos-de-control/">Brazos de Control</a>
          <a class="brand-pill" href="/es/productos/tesla/">Tesla EV (31 SKUs)</a>
          <a class="brand-pill active" href="/es/productos/vehiculos-electricos-chinos/">Autos y EV Chinos ({ch_total:,})</a>
          <a class="brand-pill" href="/es/productos/">Todos los {TOTAL_SKUS:,} SKUs</a>
        </div>
        <div class="section-header-row">
          <div>
            <span class="section-eyebrow">Buscador en Vivo &bull; 10 Marcas Chinas</span>
            <h2>Cat&aacute;logo Interactivo ({ch_total:,} SKUs para BYD, Chery, NIO, Xpeng, Geely y M&aacute;s)</h2>
            <p style="margin:0;">Filtre por marca, tipo de pieza o n&uacute;mero OE y a&ntilde;ada directamente a su lista RFQ. Los c&oacute;digos internos MT y fotograf&iacute;as de estudio se ir&aacute;n incorporando progresivamente.</p>
          </div>
          <a class="btn btn-primary" href="/es/contacto/">Solicitar Cotizaci&oacute;n Directa</a>
        </div>
        {render_catalog_widget("/data/catalog/chinese-ev-suspension-parts.json", "Chinese Cars & EVs", is_global=True)}
      </div>
    </section>

    <section class="section section-alt">
      <div class="container">
        <div class="section-header">
          <span class="section-eyebrow">Nuevo Lanzamiento 2026 &mdash; 30+ Moldes Nuevos</span>
          <h2>Matriz de Referencias EV y Autos Chinos de Alta Demanda</h2>
          <p>Fabricados en nuestra planta integrada de 30,000 m&sup2; certificada IATF 16949:2016 (NQA #0559540) con prensas de 650T&ndash;3,000T y m&aacute;s de 40 centros CNC de 4 y 5 ejes.</p>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Marca / Grupo</th>
                <th>Modelos y Plataformas</th>
                <th>Referencias MT / OE de Muestra</th>
                <th>Alcance de Componentes</th>
                <th>Estado</th>
              </tr>
            </thead>
            <tbody>{launch_trs}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container" style="max-width:920px;">
        <div class="prose" style="max-width:none;">
          <h2>Suministro Directo para Flotas BYD, Chery, Geely, Changan, JAC, NIO y Xpeng en M&eacute;xico, Latinoam&eacute;rica y Europa</h2>
          <p>El r&aacute;pido crecimiento de autos y veh&iacute;culos el&eacute;ctricos chinos en M&eacute;xico, Brasil, Chile, Colombia, Per&uacute;, Espa&ntilde;a y Europa ha generado una fuerte demanda de repuestos de suspensi&oacute;n con calidad de equipo original. Zhejiang MingTu ofrece MOQ desde <strong>1 caja completa</strong> en referencias disponibles (ODM <strong>100 pzas</strong> en brazos de control / <strong>200 pzas</strong> en terminales, bieletas, bujes y r&oacute;tulas), desarrollo de moldes nuevos en <strong>20&ndash;35 d&iacute;as</strong>, garant&iacute;a de <strong>24 meses / 100,000 km</strong> y env&iacute;os FOB, CIF, EXW o DDP.</p>
        </div>
        <div style="margin-top:36px;">
          <span class="section-eyebrow">Preguntas Frecuentes</span>
          <h2>Consultas sobre Repuestos para Autos y EV Chinos</h2>
          <div class="accordion-list">{faq_html}</div>
        </div>
      </div>
    </section>
    """
    return render_layout(
        title=ev["title"],
        description=ev["description"],
        canonical_path=canonical,
        active_nav="products",
        body_html=body,
        extra_scripts=f'<script src="{asset_url("/assets/js/catalog.js")}" defer></script>',
        json_ld=[
            make_breadcrumb_ld([("Inicio", "/es/"), ("Productos", "/es/productos/"), ("Autos y EV Chinos", canonical)]),
            faq_ld,
        ],
        preload_image=img_src("news-4"),
        lang="es",
    )


# ==========================================================================
# GENERATE ALL FILES
# ==========================================================================
def write_sitemaps(urls_for_sitemap, chunk_size=5000):
    """Write sitemap.xml directly, or auto-split into a sitemap index + chunk files if > 5,000 URLs.
    Each item in urls_for_sitemap is a (url, lastmod_iso) tuple derived from real git/data dates."""
    if len(urls_for_sitemap) <= chunk_size:
        url_entries = "\n".join(
            f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{esc(lm)}</lastmod>\n  </url>"
            for u, lm in urls_for_sitemap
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
            f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{esc(lm)}</lastmod>\n  </url>"
            for u, lm in chunk
        )
        chunk_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{url_entries}
</urlset>
"""
        write_page(fname, chunk_xml)
        chunk_lastmod = max(lm for _, lm in chunk) if chunk else DATE_BUILD
        index_entries.append(
            f"  <sitemap>\n    <loc>{SITE_URL}/{fname}</loc>\n    <lastmod>{esc(chunk_lastmod)}</lastmod>\n  </sitemap>"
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

    def emit(file_rel, canonical, content, add_redirect=True, lastmod=None):
        write_page(file_rel, content)
        urls_for_sitemap.append((f"{SITE_URL}{canonical}", lastmod or DATE_BUILD))
        if add_redirect:
            top_canonical_paths.append(canonical)

    date_home = git_file_date("scripts/build.py", "scripts/phase5_content.py")
    date_all_parts = git_file_date("data/catalog/all-parts.json")

    emit("index.html", "/", build_home("/"), lastmod=date_home)
    emit("about-us/index.html", "/about-us/", build_home("/about-us/"), lastmod=date_home)
    emit(
        "visit-mt-factory/index.html",
        "/visit-mt-factory/",
        build_manufacturing_page("/visit-mt-factory/", "Visit MT Factory", "Visit MT Factory"),
        lastmod=DATE_BUILD,
    )
    emit(
        "visit-mt-factory/manufacturing-process/index.html",
        "/visit-mt-factory/manufacturing-process/",
        build_manufacturing_page("/visit-mt-factory/manufacturing-process/", "Manufacturing Process", "Manufacturing Process"),
        lastmod=DATE_BUILD,
    )
    emit("visit-mt-factory/quality-gate/index.html", "/visit-mt-factory/quality-gate/", build_quality_gate(), lastmod=DATE_BUILD)
    emit("products/index.html", "/products/", build_products_index(), lastmod=max(DATE_BUILD, date_all_parts))

    # 5 Product-Type Landing Pages + Chinese EV Suspension Page
    for pt in PRODUCT_TYPES:
        emit(
            f"products/{pt['slug']}/index.html",
            f"/products/{pt['slug']}/",
            build_product_type_page(pt),
            lastmod=DATE_PHASE4,
        )
    date_chinese = git_file_date("data/catalog/chinese-ev-suspension-parts.json", fallback="2026-12-31")
    emit(
        f"products/{CHINESE_EV_PAGE['slug']}/index.html",
        f"/products/{CHINESE_EV_PAGE['slug']}/",
        build_chinese_ev_page(),
        lastmod=max(DATE_PHASE4, date_chinese),
    )

    for b in CATALOG_SUMMARY:
        if b["slug"] == "chinese-ev-suspension-parts":
            continue  # Built above with full interactive catalog + 10-brand index by build_chinese_ev_page()
        b_lastmod = git_file_date(f"data/catalog/{b['slug']}.json", "data/articles.json")
        emit(f"products/{b['slug']}/index.html", f"/products/{b['slug']}/", build_brand_page(b), lastmod=b_lastmod)

    emit("faqs/index.html", "/faqs/", build_faqs(), lastmod=DATE_BUILD)
    emit("industry-news/index.html", "/industry-news/", build_industry_news(), lastmod=DATE_PHASE4)
    emit("industry-news/mt-events/index.html", "/industry-news/mt-events/", build_mt_events(), lastmod=DATE_PHASE4)
    emit("industry-news/blog/index.html", "/industry-news/blog/", build_blog(), lastmod=DATE_ARTICLES)

    # 8 Individual News Article Pages (/industry-news/{slug}/)
    for art in NEWS_ARTICLES:
        art_lm = max(art["date_iso"], DATE_PHASE4)
        emit(
            f"industry-news/{art['slug']}/index.html",
            f"/industry-news/{art['slug']}/",
            build_news_article_page(art),
            lastmod=art_lm,
        )

    # Guides Hub + 4 GEO Engineering Guides (/guides/{slug}/)
    emit("guides/index.html", "/guides/", build_guides_hub(), lastmod=DATE_PHASE4)
    for g in GEO_GUIDES:
        g_lm = max(g["date_iso"], DATE_PHASE4)
        emit(f"guides/{g['slug']}/index.html", f"/guides/{g['slug']}/", build_geo_guide_page(g), lastmod=g_lm)

    emit("contact-us-now/index.html", "/contact-us-now/", build_contact(), lastmod=DATE_BUILD)
    write_page("thank-you/index.html", build_thank_you())
    write_page("404.html", build_404())

    # Phase 5: 13 Spanish (/es/) Pages with bidirectional hreflang
    es_pages_built = 0
    emit("es/index.html", "/es/", build_es_home(), add_redirect=True, lastmod=DATE_PHASE5)
    es_pages_built += 1
    emit("es/productos/index.html", "/es/productos/", build_es_products(), add_redirect=True, lastmod=DATE_PHASE5)
    es_pages_built += 1
    emit("es/contacto/index.html", "/es/contacto/", build_es_contact(), add_redirect=True, lastmod=DATE_PHASE5)
    es_pages_built += 1
    for eb in ES_BRAND_PAGES:
        eb_lm = git_file_date("scripts/phase5_content.py", f"data/catalog/{eb['en_slug']}.json")
        emit(
            f"es/productos/{eb['es_slug']}/index.html",
            f"/es/productos/{eb['es_slug']}/",
            build_es_brand_page(eb),
            add_redirect=True,
            lastmod=eb_lm,
        )
        es_pages_built += 1
    for pt in ES_PRODUCT_TYPES:
        emit(
            f"es/productos/{pt['es_slug']}/index.html",
            f"/es/productos/{pt['es_slug']}/",
            build_es_product_type_page(pt),
            add_redirect=True,
            lastmod=DATE_PHASE5,
        )
        es_pages_built += 1
    emit(
        f"es/productos/{ES_CHINESE_EV['es_slug']}/index.html",
        f"/es/productos/{ES_CHINESE_EV['es_slug']}/",
        build_es_chinese_ev(),
        add_redirect=True,
        lastmod=max(DATE_PHASE5, date_chinese),
    )
    es_pages_built += 1

    # Phase 5: Auto-generate full zero-price B2B CSV export
    csv_path = os.path.join(ROOT, "assets", "docs", f"MingTu-Online-Catalog-{TOTAL_SKUS}-SKUs.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as cf:
        writer = csv.writer(cf)
        writer.writerow(["MT No.", "OE Reference", "Brand", "Part Type", "Position / Description", "Vehicle Application", "Spec Page URL"])
        for r in ALL_CATALOG_ROWS:
            mt_val = str(r.get("mt") or "").strip() or "On request - send RFQ"
            oe_val = str(r.get("oe") or "").strip() or "On request"
            writer.writerow([
                mt_val,
                oe_val,
                str(r.get("brand") or "").strip(),
                str(r.get("item") or "").strip(),
                str(r.get("desc") or "").strip(),
                str(r.get("app") or "").strip(),
                f"{SITE_URL}{r.get('part_url') or '/products/'}",
            ])

    # Pre-scan part title keys so duplicate (brand, part_type, primary_oe) pairs disambiguate cleanly
    from collections import Counter
    part_title_counts = Counter()
    for b in CATALOG_SUMMARY:
        cslug = b["slug"]
        for row in BRAND_CATALOGS[cslug]:
            sb = short_brand_for_seo(cslug, row.get("app", ""))
            item_n = str(row.get("item") or "Control Arm").strip()
            oes_r = split_oes(row.get("oe", ""))
            mt_first = re.split(r"[/,\s]+", str(row.get("mt") or "").strip())[0] if str(row.get("mt") or "").strip() else ""
            oe1 = oes_r[0] if oes_r else (mt_first or "")
            part_title_counts[(sb, item_n, oe1)] += 1
    dup_title_keys = {k for k, v in part_title_counts.items() if v > 1}
    seen_part_titles = set()
    seen_part_descs = set()

    # Generate static SKU part pages (/parts/{brand}/{slug}/) with real per-brand/photo git lastmod
    parts_built = 0
    pilot_brands_photo = {"audi-suspension-parts", "bmw-suspension-parts", "mercedes-suspension-parts"}
    for b in CATALOG_SUMMARY:
        cslug = b["slug"]
        brand_rows = BRAND_CATALOGS[cslug]
        brand_json_rel = f"data/catalog/{cslug}.json"
        brand_json_date = git_file_date(brand_json_rel, fallback="2026-12-31")
        for row in brand_rows:
            if pilot_only:
                if cslug != "tesla-suspension-parts" and not (cslug in pilot_brands_photo and row.get("img")):
                    continue
            related = pick_related_parts(row, brand_rows, limit=6)
            rel_file = row["part_url"].lstrip("/") + "index.html"
            row_lm = brand_json_date
            if row.get("img"):
                row_lm = max(row_lm, git_file_date(row["img"]))
            emit(
                rel_file,
                row["part_url"],
                build_part_page(
                    row,
                    b,
                    related,
                    dup_title_keys=dup_title_keys,
                    seen_titles=seen_part_titles,
                    seen_descs=seen_part_descs,
                ),
                add_redirect=False,
                lastmod=row_lm,
            )
            parts_built += 1

    # Generate No-JS A–Z / 0–9 OE Cross-Reference Index pages
    oe_pages, total_oe_entries = build_oe_index_pages(ALL_CATALOG_ROWS)
    for rel_file, canonical, content in oe_pages:
        emit(rel_file, canonical, content, add_redirect=True, lastmod=max(date_all_parts, date_chinese))

    # Cloudflare Workers Static Assets _redirects (keep well below 2,000 static rule limit):
    # Explicit 301 permanent redirects for legacy Google Sites URLs, split news paths, top pages & OE index
    redirect_lines = [
        "# Preserve legacy Google Sites URLs, split news paths & enforce trailing-slash canonicals with 301",
        "/home / 301",
        "/home/ / 301",
        "/contact-us /contact-us-now/ 301",
        "/contact-us/ /contact-us-now/ 301",
        "/products/japaness-car-suspension-parts /products/japanese-car-suspension-parts/ 301",
        "/products/japaness-car-suspension-parts/ /products/japanese-car-suspension-parts/ 301",
        "/products/chrysler-dodge-jeep-suspension-parts /products/chrysler-dodge-jeep/ 301",
        "/products/chrysler-dodge-jeep-suspension-parts/ /products/chrysler-dodge-jeep/ 301",
        f"/assets/docs/MingTu-Online-Catalog-1837-SKUs.csv /assets/docs/MingTu-Online-Catalog-{TOTAL_SKUS}-SKUs.csv 301",
    ]
    for art in NEWS_ARTICLES:
        anc = art["legacy_anchor"]
        if anc and anc != art["slug"]:
            redirect_lines.append(f"/industry-news/mt-events/{anc} /industry-news/{art['slug']}/ 301")
            redirect_lines.append(f"/industry-news/mt-events/{anc}/ /industry-news/{art['slug']}/ 301")
        redirect_lines.append(f"/industry-news/mt-events/{art['slug']} /industry-news/{art['slug']}/ 301")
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

    ch_ev_cnt = len(BRAND_CATALOGS.get("chinese-ev-suspension-parts", []))
    ptype_lines = [
        f"- [{pt['name']}]({SITE_URL}/products/{pt['slug']}/): {sum(1 for r in ALL_CATALOG_ROWS if r.get('item') in pt['item_matches']):,} online SKUs — {pt['lead']}"
        for pt in PRODUCT_TYPES
    ] + [
        f"- [Chinese Car & EV Suspension Parts]({SITE_URL}/products/{CHINESE_EV_PAGE['slug']}/): {ch_ev_cnt:,} online SKUs across 10 Chinese vehicle brands — Chery (215), BYD (119), Dongfeng Aeolus (72), Geely (63), JAC (63), Changan (62), NIO (41), BAIC (37), Wuling (35), Xpeng (19) — plus 2026 molds for Zeekr 007 (MTK8515/8516), Li Auto L6 (MTK8405/8406) & Hongqi H5/H9/HS5"
    ]
    guide_lines = [
        f"- [{g['h1']}]({SITE_URL}/guides/{g['slug']}/): {g['lead']}"
        for g in GEO_GUIDES
    ]
    news_lines = [
        f"- [{a['title']}]({SITE_URL}/industry-news/{a['slug']}/) ({a['date_iso']})"
        for a in NEWS_ARTICLES
    ]
    es_lines = [
        f"- [Inicio en Español]({SITE_URL}/es/)",
        f"- [Catálogo Completo en Español ({TOTAL_SKUS:,} SKUs)]({SITE_URL}/es/productos/)",
        f"- [Contacto y Cotización Directa RFQ]({SITE_URL}/es/contacto/)",
    ] + [
        f"- [Brazos de Control {eb['brand_es']}]({SITE_URL}/es/productos/{eb['es_slug']}/)"
        for eb in ES_BRAND_PAGES
    ] + [
        f"- [{pt['short_name']}]({SITE_URL}/es/productos/{pt['es_slug']}/)"
        for pt in ES_PRODUCT_TYPES
    ] + [
        f"- [Autos y Vehículos Eléctricos Chinos ({ch_ev_cnt:,} SKUs: BYD, Chery, NIO, Xpeng, Geely, Changan, JAC, BAIC, Aeolus, Wuling)]({SITE_URL}/es/productos/{ES_CHINESE_EV['es_slug']}/)"
    ]

    llms_txt = f"""# Zhejiang MingTu Auto Parts Co., Ltd. (MT)

> Direct IATF 16949:2016 certified forged aluminum control arm and suspension parts manufacturer in Ruian, Zhejiang, China (founded 2015). 7,000+ total SKUs ({TOTAL_SKUS:,} dedicated static SKU pages online covering {total_oe_entries:,} OE cross-reference numbers across 12 vehicle catalogs including {ch_ev_cnt:,} Chinese car & EV SKUs), MOQ 1 full carton for stocked SKUs, ODM MOQ 100 pcs (control arms) / 200 pcs (tie rod ends, stabilizer links, bushings, ball joints), 24-month / 100,000 km warranty, and global DDP / FOB / CIF / EXW export.

## Company Fact Sheet
Zhejiang MingTu Auto Parts Co., Ltd. (founded 2015, No.655 Dongyi Rd., Nanbing Street, Ruian City, Zhejiang 325409, China) is a vertically integrated Chinese automotive chassis manufacturer whose business has grown from a substantial domestic business across China (with agents established in major cities nationwide). Operating a 30,000 m² production campus with 150+ staff (including 30+ R&D engineers), 650T–3,000T closed-die hot-forging presses, in-house T6 solution heat treatment, 40+ sets of 4-axis and 5-axis CNC machining centers (±0.02mm tolerance), a 3-step Sa 2.5 sand-blasting and acid passivation line (720–1,000h+ ASTM B117 salt spray), and an in-house 3D CMM, fatigue, and metallurgical testing laboratory. Certified to IATF 16949:2016 (NQA Cert #0559540, valid to Dec 19, 2027), ISO 14001, and ISO 45001:2018, MingTu supplies 7,000+ SKUs ({TOTAL_SKUS:,} online across 12 automotive catalogs including 726 SKUs for 10 Chinese vehicle brands: BYD, Chery, NIO, Xpeng, Geely, Dongfeng Aeolus, JAC, Changan, BAIC, and Wuling) of forged 6061-T6 / 6082-T6 / 7075 aluminum control arms, stabilizer links, ball joints, tie rod ends, rack ends, and bushings with MOQ 1 full carton (stocked) / ODM 100 pcs (control arms) and 200 pcs (tie rod ends, stabilizer links, bushings, ball joints), 20–35 day first-article mold development, a 24-month / 100,000 km warranty, and FOB / CIF / EXW / DDP shipping exported to 35+ countries across Europe (Germany, Finland, Switzerland, Italy, Czech Republic, United Kingdom, France, Spain, Netherlands, Poland, Sweden, Ukraine, Georgia), North America (United States, Canada, Mexico), South America (Brazil, Argentina, Chile, Colombia, Peru), Middle East (United Arab Emirates, Saudi Arabia, Qatar, Kuwait, Oman, Bahrain), Asia (India, Pakistan, Bangladesh, Indonesia, Thailand, Vietnam, Malaysia, Philippines), and Africa (South Africa, Egypt, Morocco). Direct factory contact: Sarah Song (Export Manager) at sarah@controlarmcn.com / sarah@zjmingtu.com, WhatsApp +86-13587992001, Tel +86-577-66751198 / 66751197.

## Product-Type Landing Pages & Chinese EV Program
{chr(10).join(ptype_lines)}

## Engineering & B2B Sourcing Guides
- [All Engineering & Sourcing Guides]({SITE_URL}/guides/)
{chr(10).join(guide_lines)}

## Key Website Pages
- [Homepage & Global OE Search]({SITE_URL}/)
- [Full Searchable Suspension Catalog ({TOTAL_SKUS:,} Online SKUs)]({SITE_URL}/products/)
- [No-JS OE Number Cross-Reference Index ({total_oe_entries:,} OE Numbers)]({SITE_URL}/oe-index/)
- [Individual Part Specification Pages ({parts_built:,} Static SKU Pages)]({SITE_URL}/parts/tesla/mtk4702l/)
- [Visit MT Factory & Manufacturing Process]({SITE_URL}/visit-mt-factory/)
- [Quality Gate & In-House Testing Lab]({SITE_URL}/visit-mt-factory/quality-gate/)
- [Wholesale & Technical FAQs]({SITE_URL}/faqs/)
- [Industry News & Trade Shows]({SITE_URL}/industry-news/)
- [Request Factory Quote (RFQ)]({SITE_URL}/contact-us-now/)
- [Download Full Online SKU CSV ({TOTAL_SKUS:,} SKUs, No Prices)]({SITE_URL}/assets/docs/MingTu-Online-Catalog-{TOTAL_SKUS}-SKUs.csv)

## Vehicle Platform Catalogs
{chr(10).join(brand_lines)}

## Spanish Pages (/es/) — Versión en Español
{chr(10).join(es_lines)}

## Recent News, Trade Shows & Product Launches
{chr(10).join(news_lines)}
"""
    write_page("llms.txt", llms_txt)

    sitemap_files = write_sitemaps(urls_for_sitemap)
    mode_lbl = "PILOT" if pilot_only else "FULL"
    print(f"[{mode_lbl}] Built {len(urls_for_sitemap)} indexable pages ({parts_built} SKU part pages + {len(oe_pages)} OE index pages + {len(PRODUCT_TYPES)+1} product-type/EV pages + {len(NEWS_ARTICLES)} news articles + {len(GEO_GUIDES)+1} guide pages + {es_pages_built} Spanish /es/ pages) + thank-you + 404.html + CSV ({TOTAL_SKUS} SKUs) + llms.txt + {sitemap_files} sitemap file(s) + robots.txt + _redirects ({len(redirect_lines)-1} rules) + _headers.")

if __name__ == "__main__":
    main()


