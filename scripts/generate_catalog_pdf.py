#!/usr/bin/env python3
"""
Generates a clean, zero-price B2B PDF catalog summary for gated download:
  assets/docs/MingTu-Master-Suspension-Catalog-2026.pdf
Uses headless Google Chrome --print-to-pdf for crisp vector text & branding.
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "assets" / "docs" / "MingTu-Master-Suspension-Catalog-2026.pdf"
OUT_PDF.parent.mkdir(parents=True, exist_ok=True)

summary = json.loads((ROOT / "data/catalog/summary.json").read_text(encoding="utf-8"))
all_rows = json.loads((ROOT / "data/catalog/all-parts.json").read_text(encoding="utf-8"))
total_skus = len(all_rows)

# Build brand breakdown rows
brand_rows_html = ""
for b in summary:
    brows = json.loads((ROOT / f"data/catalog/{b['slug']}.json").read_text(encoding="utf-8"))
    sample_oes = ", ".join(
        str(r.get("oe") or "").split("/")[0].strip()
        for r in brows[:4]
        if r.get("oe")
    )
    brand_rows_html += (
        f"<tr>"
        f"<td><strong>{b['brand']}</strong></td>"
        f"<td style='text-align:center; font-weight:700; color:#C8440A;'>{b['count']}</td>"
        f"<td style='font-family:monospace; font-size:9.5pt;'>{sample_oes}</td>"
        f"<td style='font-size:9pt;'>www.controlarmcn.com/products/{b['slug']}/</td>"
        f"</tr>"
    )

# Pick top 40 popular OE cross-reference rows across top brands (strictly NO prices)
featured_skus = []
for slug in ("tesla-suspension-parts", "audi-suspension-parts", "bmw-suspension-parts", "mercedes-suspension-parts", "land-rover-jaguar-suspension-parts", "volvo-suspension-parts"):
    brows = json.loads((ROOT / f"data/catalog/{slug}.json").read_text(encoding="utf-8"))
    picked = [r for r in brows if r.get("mt")][:7]
    featured_skus.extend(picked)

sku_rows_html = ""
for r in featured_skus[:40]:
    oe1 = str(r.get("oe") or "").split("/")[0].strip()
    sku_rows_html += (
        f"<tr>"
        f"<td style='font-family:monospace; font-weight:700;'>{r.get('mt')}</td>"
        f"<td style='font-family:monospace;'>{oe1}</td>"
        f"<td>{r.get('brand')}</td>"
        f"<td>{r.get('item')}</td>"
        f"<td>{r.get('desc')}</td>"
        f"<td>{str(r.get('app') or '')[:46]}</td>"
        f"</tr>"
    )

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Zhejiang MingTu Auto Parts — 2026 Master Suspension Catalog Summary</title>
<style>
  @page {{ size: A4; margin: 14mm 14mm 16mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Arial, Helvetica, sans-serif; color: #16191F; font-size: 10pt; line-height: 1.45; margin: 0; }}
  .cover {{ background: #16191F; color: #FFF; padding: 26px 28px; border-radius: 8px; border-left: 6px solid #EA5513; margin-bottom: 18px; }}
  .kicker {{ color: #FFB088; font-size: 8.5pt; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 6px; }}
  h1 {{ margin: 0 0 8px; font-size: 20pt; line-height: 1.15; }}
  .lead {{ color: #E2E6EC; font-size: 10pt; margin: 0 0 14px; }}
  .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-top: 12px; }}
  .stat {{ background: rgba(255,255,255,0.08); padding: 10px 12px; border-radius: 6px; }}
  .stat b {{ display: block; font-size: 13pt; color: #FFB088; }}
  .stat span {{ font-size: 8pt; color: #D5DCE6; }}
  h2 {{ font-size: 12.5pt; color: #16191F; border-bottom: 2px solid #EA5513; padding-bottom: 4px; margin: 16px 0 10px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 8.8pt; margin-bottom: 14px; }}
  th {{ background: #16191F; color: #FFF; text-align: left; padding: 6px 8px; font-weight: 700; }}
  td {{ border-bottom: 1px solid #E2E6EC; padding: 5.5px 8px; vertical-align: top; }}
  tr:nth-child(even) td {{ background: #F8F9FB; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }}
  .box {{ border: 1px solid #D9DEE7; border-radius: 6px; padding: 12px 14px; background: #FAFBFD; }}
  .box h3 {{ margin: 0 0 6px; font-size: 10.5pt; color: #C8440A; }}
  .box ul {{ margin: 0; padding-left: 16px; font-size: 9pt; }}
  .box li {{ margin-bottom: 3px; }}
  .footer-bar {{ margin-top: 14px; padding: 12px 16px; background: #16191F; color: #FFF; border-radius: 6px; font-size: 9pt; }}
  .footer-bar strong {{ color: #FFB088; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>
  <div class="cover">
    <div class="kicker">IATF 16949:2016 Certified Manufacturer &bull; Founded 2015 &bull; Ruian, Zhejiang, China</div>
    <h1>Zhejiang MingTu Auto Parts Co., Ltd.</h1>
    <p class="lead">2026 Master B2B Suspension Catalog Summary &mdash; Forged Aluminum Control Arms, Stabilizer Links, Ball Joints, Tie Rod Ends &amp; Bushings (7,000+ Total SKUs | {total_skus:,} Online).</p>
    <div class="stats">
      <div class="stat"><b>30,000 m&sup2;</b><span>Integrated Plant</span></div>
      <div class="stat"><b>650T&ndash;3,000T</b><span>Hot Forging Presses</span></div>
      <div class="stat"><b>40+ Sets</b><span>4/5-Axis CNC (&plusmn;0.02mm)</span></div>
      <div class="stat"><b>24 Mo / 100k km</b><span>Factory Warranty</span></div>
    </div>
  </div>

  <div class="two-col">
    <div class="box">
      <h3>Verified Certifications &amp; Metallurgy</h3>
      <ul>
        <li><strong>IATF 16949:2016</strong> (NQA Cert #0559540, valid to Dec 19, 2027)</li>
        <li><strong>ISO 14001:2015</strong> &amp; <strong>ISO 45001:2018</strong> Certified</li>
        <li><strong>Alloys:</strong> Certified 6061-T6, 6082-T6 &amp; 7075 aluminum</li>
        <li><strong>In-House T6:</strong> Solution heat treatment &amp; hardness verification</li>
        <li><strong>Surface:</strong> Sa 2.5 blast + passivation (720&ndash;1,000h+ ASTM B117)</li>
        <li><strong>Inspection:</strong> 3D CMM, 1,000,000+ cycle fatigue, 100% crack check</li>
      </ul>
    </div>
    <div class="box">
      <h3>B2B Commercial Terms &amp; Export Contact</h3>
      <ul>
        <li><strong>MOQ:</strong> 1 carton (stocked) / ODM: 100 pcs (control arms), 200 pcs (tie rods, links, bushings, ball joints)</li>
        <li><strong>Lead Time:</strong> 7&ndash;15 days (stocked) / 30&ndash;45 days (production)</li>
        <li><strong>Custom Tooling:</strong> 20&ndash;35 days first-article sample</li>
        <li><strong>Shipping:</strong> FOB Ningbo/Shanghai/Guangzhou, CIF, DDP, EXW (35+ countries across Europe, North &amp; South America, Middle East, Asia &amp; Africa)</li>
        <li><strong>Email:</strong> sarah@controlarmcn.com &bull; sarah@zjmingtu.com</li>
        <li><strong>WhatsApp:</strong> +86-13587992001 &bull; <strong>Tel:</strong> +86-577-66751198</li>
      </ul>
    </div>
  </div>

  <h2>12 Vehicle Platform Catalogs (Including 10 Chinese Car &amp; EV Brands)</h2>
  <table>
    <thead>
      <tr><th>Vehicle Platform</th><th style="text-align:center;">Online SKUs</th><th>Sample OE Cross-References</th><th>Online Catalog URL</th></tr>
    </thead>
    <tbody>
      {brand_rows_html}
      <tr>
        <td><strong>Chinese EV / NEV</strong></td>
        <td style="text-align:center; font-weight:700; color:#C8440A;">30+ New</td>
        <td style="font-family:monospace; font-size:9.5pt;">2904025-HT01, MTK8515, MTK8800, MTK8405</td>
        <td style="font-size:9pt;">www.controlarmcn.com/products/chinese-ev-suspension-parts/</td>
      </tr>
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>Selected Popular OE Cross-References (Full {total_skus:,}-SKU CSV &amp; 7,000+ SKU Excel Available on Request)</h2>
  <table>
    <thead>
      <tr><th>MT No.</th><th>Primary OE</th><th>Brand</th><th>Part Type</th><th>Position</th><th>Vehicle Fitment</th></tr>
    </thead>
    <tbody>
      {sku_rows_html}
    </tbody>
  </table>

  <div class="footer-bar">
    <strong>Request Full 7,000+ SKU Excel Cross-Reference &amp; Factory Pricing:</strong>
    Email <strong>sarah@controlarmcn.com</strong> (CC <strong>sarah@zjmingtu.com</strong>) &bull;
    WhatsApp <strong>+86-13587992001</strong> &bull;
    Factory: No.655 Dongyi Rd., Nanbing Street, Ruian City, Zhejiang 325409, China &bull;
    <strong>https://www.controlarmcn.com</strong>
  </div>
</body>
</html>
"""

with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
    tf.write(html)
    tmp_html = tf.name

try:
    cmd = [
        "/usr/bin/google-chrome",
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--print-to-pdf-no-header",
        f"--print-to-pdf={OUT_PDF}",
        f"file://{tmp_html}",
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    size_kb = OUT_PDF.stat().st_size / 1024
    print(f"Generated {OUT_PDF} ({size_kb:.1f} KB)")
finally:
    os.unlink(tmp_html)
