#!/usr/bin/env python3
"""
Phase 5 structured content module for www.controlarmcn.com (Zhejiang MingTu Auto Parts Co., Ltd.).
Contains:
  - HREFLANG_PAIRS: Bidirectional EN <-> ES URL pairs (13 translated Spanish pages)
  - WHY_MINGTU_ROWS: Factory vs Typical Trader comparison table (EN & ES)
  - CASE_STUDY_PLACEHOLDERS & TESTIMONIAL_PLACEHOLDERS (clearly marked, ZERO invented data)
  - ES_BRAND_PAGES (Tesla, Audi, BMW, Mercedes-Benz)
  - ES_PRODUCT_TYPES (5 product-type landing pages in natural B2B automotive Spanish)
  - ES_CHINESE_EV (Chinese EV / NEV Spanish page)
All verified factory facts match sitewide hard rules (ZERO prices, BOTH emails preserved).
"""

HREFLANG_PAIRS = [
    ("/", "/es/"),
    ("/products/", "/es/productos/"),
    ("/contact-us-now/", "/es/contacto/"),
    ("/products/tesla-suspension-parts/", "/es/productos/tesla/"),
    ("/products/audi-suspension-parts/", "/es/productos/audi/"),
    ("/products/bmw-suspension-parts/", "/es/productos/bmw/"),
    ("/products/mercedes-suspension-parts/", "/es/productos/mercedes/"),
    ("/products/chinese-ev-suspension-parts/", "/es/productos/vehiculos-electricos-chinos/"),
    ("/products/control-arms/", "/es/productos/brazos-de-control/"),
    ("/products/stabilizer-links/", "/es/productos/bieletas-estabilizadoras/"),
    ("/products/ball-joints/", "/es/productos/rotulas-de-suspension/"),
    ("/products/tie-rod-ends/", "/es/productos/terminales-de-direccion/"),
    ("/products/bushings/", "/es/productos/bujes-de-suspension/"),
]

EN_TO_ES = {en: es for en, es in HREFLANG_PAIRS}
ES_TO_EN = {es: en for en, es in HREFLANG_PAIRS}

# ==========================================================================
# VERIFIED GLOBAL EXPORT FOOTPRINT (~35+ / 38 COUNTRIES ACROSS 6 REGIONS)
# ==========================================================================
EXPORT_REGIONS_EN = [
    ("Europe", "Germany, Finland, Switzerland, Italy, Czech Republic, United Kingdom, France, Spain, Netherlands, Poland, Sweden, Ukraine, Georgia"),
    ("North America", "United States, Canada, Mexico"),
    ("South America", "Brazil, Argentina, Chile, Colombia, Peru"),
    ("Middle East", "United Arab Emirates, Saudi Arabia, Qatar, Kuwait, Oman, Bahrain"),
    ("Asia", "India, Pakistan, Bangladesh, Indonesia, Thailand, Vietnam, Malaysia, Philippines"),
    ("Africa", "South Africa, Egypt, Morocco"),
]

EXPORT_REGIONS_ES = [
    ("Europa", "Alemania, Finlandia, Suiza, Italia, República Checa, Reino Unido, Francia, España, Países Bajos, Polonia, Suecia, Ucrania, Georgia"),
    ("Norteamérica", "Estados Unidos, Canadá, México"),
    ("Sudamérica", "Brasil, Argentina, Chile, Colombia, Perú"),
    ("Medio Oriente", "Emiratos Árabes Unidos, Arabia Saudita, Catar, Kuwait, Omán, Baréin"),
    ("Asia", "India, Pakistán, Bangladés, Indonesia, Tailandia, Vietnam, Malasia, Filipinas"),
    ("África", "Sudáfrica, Egipto, Marruecos"),
]

# ==========================================================================
# WHY MINGTU VS TYPICAL TRADERS COMPARISON TABLE (EN & ES)
# ==========================================================================
WHY_MINGTU_ROWS_EN = [
    ("Forging Ownership", "In-house 650T–3,000T closed-die hot forging presses inside our 30,000 m² Ruian plant", "Outsourced to rotating sub-tier workshops with inconsistent billet sources"),
    ("T6 Heat Treatment", "In-house automated T6 solution quenching & aging furnaces with Brinell hardness logs", "Third-party mixed-batch heat treatment; high risk of soft or brittle arms"),
    ("CNC Machining Precision", "40+ sets of 4-axis & 5-axis CNC centers holding ±0.02mm bore & taper tolerances", "Subcontracted machining with loose fitment tolerances and alignment drift"),
    ("PPAP & Traceability", "Full PPAP Level 3 documentation + laser-etched batch codes tied to raw billet heat lots", "Generic commercial invoices with zero metallurgical or batch traceability"),
    ("Crack & Lab Inspection", "100% crack inspection, 3D CMM check, 1,000,000+ cycle fatigue & 1,000h+ salt-spray lab", "Visual spot checks only; defects discovered only after customer installation"),
    ("Warranty & Commercial Terms", "24-month / 100,000 km factory warranty • MOQ 1 carton (stocked) • Direct factory pricing", "Unclear warranty claims • Trading-company markups & slow engineering support"),
]

WHY_MINGTU_ROWS_ES = [
    ("Forjado Propio", "Prensas propias de forjado en caliente de 650T–3,000T en planta integrada de 30,000 m²", "Subcontratado a talleres externos con aleaciones inconsistentes"),
    ("Tratamiento Térmico T6", "Hornos propios automatizados de solubilización y envejecimiento T6 con control de dureza", "Tratamiento térmico externo en lotes mixtos; riesgo de deformación"),
    ("Precisión CNC", "Más de 40 centros CNC de 4 y 5 ejes con tolerancia de ±0.02 mm en alojamientos y conos", "Mecanizado tercerizado con holguras que afectan la alineación"),
    ("PPAP y Trazabilidad", "Documentación PPAP Nivel 3 completa y código láser de lote trazable hasta el lingote", "Facturas genéricas sin trazabilidad metalúrgica ni respaldo técnico"),
    ("Inspección de Grietas y Lab", "Inspección de grietas al 100%, CMM 3D, fatiga >1,000,000 ciclos y cámara salina >1,000 h", "Solo revisión visual básica; fallas detectadas tras la instalación"),
    ("Garantía y Condiciones", "Garantía de fábrica de 24 meses / 100,000 km • MOQ 1 caja (stock) • Precio directo de fábrica", "Reclamos de garantía lentos y márgenes ocultos de intermediarios"),
]

# ==========================================================================
# CLEARLY MARKED PLACEHOLDERS FOR TESTIMONIALS & CASE STUDIES (ZERO INVENTED STATS)
# ==========================================================================
TESTIMONIALS_EN = [
    {
        "tag": "European Aftermarket Distributor • [Region Pending Confirmation]",
        "quote": "[Placeholder — Verified distributor quote to be provided by Sarah Song covering forged aluminum fitment accuracy, winter salt-spray durability, and container consolidation.]",
        "author": "[Distributor Title & Country Pending Confirmation]",
    },
    {
        "tag": "North American EV & Luxury Importer • [Region Pending Confirmation]",
        "quote": "[Placeholder — Verified importer quote to be provided by Sarah Song covering Tesla Model 3/Y upper control arms, MOQ 1 carton trial orders, and DDP delivery reliability.]",
        "author": "[Importer Title & Country Pending Confirmation]",
    },
    {
        "tag": "Private-Label Chassis Brand • [Region Pending Confirmation]",
        "quote": "[Placeholder — Verified ODM partner quote to be provided by Sarah Song covering laser-etched branding, custom retail boxes, and 20–35 day new mold development.]",
        "author": "[Brand Partner Title & Country Pending Confirmation]",
    },
]

CASE_STUDIES_EN = [
    {
        "label": "Case Study 01 • European Multi-Link Program",
        "title": "[Anonymous Distributor Profile Pending Confirmation]",
        "metrics": [
            ("Active SKU Scope", "[e.g., Audi / BMW / Mercedes SKUs — Pending Confirmation]"),
            ("Partnership Length", "[Pending Confirmation]"),
            ("Reported Return Rate", "[Pending Real Verified Metric]"),
        ],
        "summary": "[Placeholder — Short factual summary of container consolidation, 6082-T6 forged quality, and warranty performance to be confirmed with Sarah Song.]",
    },
    {
        "label": "Case Study 02 • EV Control Arm Expansion",
        "title": "[Anonymous EV Importer Profile Pending Confirmation]",
        "metrics": [
            ("Active SKU Scope", "[e.g., Tesla Model 3/Y/S/X SKUs — Pending Confirmation]"),
            ("Partnership Length", "[Pending Confirmation]"),
            ("Reported Return Rate", "[Pending Real Verified Metric]"),
        ],
        "summary": "[Placeholder — Short factual summary of trial order from MOQ 1 carton scaling into repeat stocked replenishment to be confirmed with Sarah Song.]",
    },
    {
        "label": "Case Study 03 • Private-Label ODM Program",
        "title": "[Anonymous Brand Owner Profile Pending Confirmation]",
        "metrics": [
            ("Active SKU Scope", "[e.g., Private-Label Laser + Custom Box SKUs — Pending]"),
            ("Partnership Length", "[Pending Confirmation]"),
            ("Reported Return Rate", "[Pending Real Verified Metric]"),
        ],
        "summary": "[Placeholder — Short factual summary of custom ODM tooling, PPAP Level 3 documentation, and DDP logistics to be confirmed with Sarah Song.]",
    },
]

TESTIMONIALS_ES = [
    {
        "tag": "Distribuidor Aftermarket Europeo • [Región por Confirmar]",
        "quote": "[Espacio reservado — Testimonio real de distribuidor pendiente de confirmación por Sarah Song sobre ajuste CNC ±0.02 mm, resistencia anticorrosiva y consolidación de contenedores.]",
        "author": "[Cargo y País del Distribuidor por Confirmar]",
    },
    {
        "tag": "Importador de Repuestos EV y Lujo • [Región por Confirmar]",
        "quote": "[Espacio reservado — Testimonio real de importador pendiente de confirmación por Sarah Song sobre brazos de control Tesla Model 3/Y, MOQ de 1 caja y envíos DDP.]",
        "author": "[Cargo y País del Importador por Confirmar]",
    },
    {
        "tag": "Marca Privada OEM/ODM • [Región por Confirmar]",
        "quote": "[Espacio reservado — Testimonio real de cliente ODM pendiente de confirmación por Sarah Song sobre grabado láser, empaque personalizado y desarrollo de moldes en 20–35 días.]",
        "author": "[Cargo y País de Marca Privada por Confirmar]",
    },
]

# ==========================================================================
# SPANISH (/es/) BRAND PAGES (Tesla, Audi, BMW, Mercedes-Benz)
# ==========================================================================
ES_BRAND_PAGES = [
    {
        "es_slug": "tesla",
        "en_slug": "tesla-suspension-parts",
        "brand_es": "Tesla",
        "title": "Brazos de Control y Suspensión Tesla Model 3, Y, S y X | Zhejiang MingTu",
        "description": "Fabricante IATF 16949 de brazos de control de aluminio forjado 6061-T6 / 6082-T6 para Tesla Model 3, Model Y, Model S y Model X. 31 SKUs en línea, MOQ 1 caja.",
        "h1": "Brazos de Control y Piezas de Suspensión para Tesla (Model 3 / Y / S / X)",
        "lead": "Brazos de control de aluminio forjado de alta resistencia diseñados para soportar el peso de baterías EV y el par instantáneo de Tesla, con mecanizado CNC ±0.02 mm y garantía de 24 meses / 100,000 km.",
        "models_es": "Tesla Model 3 (5YJ3), Model Y (5YJY), Model S (5YJS) y Model X (5YJX)",
        "prose_html": """
        <h2>Ingeniería de Aluminio Forjado para el Alto Desgaste de Suspensión en Vehículos Tesla</h2>
        <p>Los vehículos eléctricos Tesla combinan un peso vehicular superior al de sedanes convencionales con entregas instantáneas de par y frenado regenerativo constante. Por ello, los brazos superiores delanteros (por ejemplo, OE <strong>1044321-00-F / MTK4702L</strong> y <strong>1044326-00-F / MTK4702R</strong>) y los brazos inferiores de convergencia sufren desgaste prematuro en rótulas y bujes cuando se instalan repuestos fundidos de baja calidad.</p>
        <p>En <strong>Zhejiang MingTu Auto Parts Co., Ltd.</strong> (planta integrada de 30,000 m&sup2; en Ruian, Zhejiang, certificada <strong>IATF 16949:2016</strong> NQA #0559540 vigente hasta el 19 de diciembre de 2027), forjamos en caliente aleaciones certificadas <strong>6061-T6 y 6082-T6</strong> en prensas de <strong>650T–3,000T</strong>, realizamos tratamiento térmico T6 propio y mecanizamos en más de <strong>40 centros CNC de 4 y 5 ejes</strong> con tolerancia de ±0.02 mm.</p>
        <ul>
          <li><strong>Sellado Reforzado Contra Agua y Polvo:</strong> Guardapolvos de cloropreno (CR) con doble anillo de retención y grasa sintética de alta temperatura para evitar chirridos prematuros en la rótula superior.</li>
          <li><strong>Bujes de Caucho Natural Virgen:</strong> Calibrados según dureza Shore-A de equipo original para controlar la estabilidad de frenado y el confort NVH en cabinas eléctricas silenciosas.</li>
          <li><strong>Pedido Inicial Flexible:</strong> MOQ desde <strong>1 caja completa</strong> en SKUs en stock, kits completos delanteros de 6 piezas, marca privada con grabado láser y envíos <strong>FOB, CIF, EXW o DDP puerta a puerta</strong> hacia México, EE. UU., España, Latinoamérica y Europa.</li>
        </ul>
        """,
    },
    {
        "es_slug": "audi",
        "en_slug": "audi-suspension-parts",
        "brand_es": "Audi, VW y Porsche",
        "title": "Brazos de Control de Aluminio Forjado para Audi, VW y Porsche | MingTu",
        "description": "Fábrica IATF 16949 de brazos de control forjados 6082-T6 y bujes para Audi A4, A5, A6, A7, A8, Q5, Q7, VW Passat/Touareg y Porsche Macan/Cayenne. 231 SKUs en línea.",
        "h1": "Brazos de Control y Suspensión Multibrazo para Audi, VW y Porsche",
        "lead": "231 SKUs verificados en línea (77 con fotografía real de fábrica) en aleación forjada 6082-T6 / 6061-T6 para plataformas MLB, MQB y SUVs premium del Grupo VAG.",
        "models_es": "Audi A4/A5/A6/A7/A8, Q5/Q7/Q8, VW Passat/Tiguan/Touareg, Porsche Macan/Cayenne/Panamera",
        "prose_html": """
        <h2>Especialistas en Suspensión Multibrazo de Aluminio para Plataformas Audi y VAG</h2>
        <p>El eje delantero multibrazo de cuatro enlaces de Audi (A4 B5–B9, A5, A6 C5–C8, Q5, Q7 y Porsche Macan) depende de geometría exacta en cada rótula y buje para mantener una dirección firme sin vibraciones al frenar. Como fabricante directo con <strong>231 SKUs Audi/VW/Porsche publicados en línea</strong> dentro de nuestro archivo de más de 7,000 SKUs, Zhejiang MingTu ofrece tanto brazos individuales y bujes como kits completos delanteros de 8, 10 y 12 piezas con tornillería.</p>
        <p>Cada brazo se forja en caliente en nuestras líneas de <strong>650T–3,000T</strong>, pasa por tratamiento térmico T6 en planta y recibe nuestro <strong>tratamiento superficial de 3 pasos</strong> (granallado Sa 2.5, acabado vibratorio y pasivado ácido probado por 720–1,000+ horas en cámara de niebla salina ASTM B117).</p>
        <ul>
          <li><strong>Compatibilidad OE 1:1:</strong> Verificación tridimensional en máquina CMM 3D y precisión CNC ±0.02 mm.</li>
          <li><strong>Bujes Hidráulicos y Reforzados:</strong> Opciones con buje hidráulico OE o caucho sólido reforzado (HD) para carreteras exigentes en Latinoamérica y Europa.</li>
          <li><strong>Garantía y Consolidación:</strong> 24 meses / 100,000 km de garantía y MOQ desde 1 caja en inventario disponible.</li>
        </ul>
        """,
    },
    {
        "es_slug": "bmw",
        "en_slug": "bmw-suspension-parts",
        "brand_es": "BMW",
        "title": "Brazos de Control de Aluminio Forjado para BMW (Series E, F y G) | MingTu",
        "description": "Fabricante certificado IATF 16949 de brazos de control, bieletas y rótulas para BMW Serie 3, 5, 7 y X3/X5/X6/X7. 262 SKUs en línea, 64 con fotos reales.",
        "h1": "Brazos de Control y Suspensión de Precisión para BMW (Series E, F y G)",
        "lead": "262 SKUs verificados en línea (64 con fotografía real de planta) en aluminio forjado 6082-T6 / 6061-T6 para BMW Serie 1/3/5/7 y SUVs X1/X3/X5/X6/X7.",
        "models_es": "BMW Serie 1, 3 (E46/E90/F30/G20), 5 (E60/F10/G30), 7 (F01/G11) y X1/X3/X5/X6/X7",
        "prose_html": """
        <h2>Precisión Dinámica y Bujes Hidráulicos para Chasis BMW</h2>
        <p>La reconocida precisión de manejo de BMW exige tirantes de empuje (<em>tension struts</em>) y brazos inferiores transversales libres de holguras. Cuando un buje hidráulico delantero se agrieta o una rótula pierde precarga, el conductor percibe de inmediato vibración en el volante al frenar. Zhejiang MingTu fabrica <strong>262 SKUs BMW en línea</strong> (incluyendo referencias clave como OE <strong>31126760181 / MTK1320L</strong> y <strong>31126777851</strong>) bajo control estricto <strong>IATF 16949:2016</strong>.</p>
        <ul>
          <li><strong>Aleación 6082-T6 / 6061-T6 Forjada:</strong> Grano metalúrgico continuo resistente a fatiga superior a 1,000,000 de ciclos.</li>
          <li><strong>Kits de Renovación y Marca Privada:</strong> Suministro por pieza o en kits de eje completo con grabado láser de su marca y cajas impresas personalizadas.</li>
          <li><strong>Exportación Directa:</strong> MOQ 1 caja en referencias en stock, documentación PPAP Nivel 3 disponible y envíos FOB, CIF, EXW o DDP.</li>
        </ul>
        """,
    },
    {
        "es_slug": "mercedes",
        "en_slug": "mercedes-suspension-parts",
        "brand_es": "Mercedes-Benz",
        "title": "Brazos de Control Forjados para Mercedes-Benz Clase C, E, S, GLC y GLE | MingTu",
        "description": "Fábrica IATF 16949 de brazos de control y suspensión para Mercedes-Benz W204/W205, W212/W213, W221/W222, GLC, GLE y GLS. 272 SKUs en línea, 74 con fotos reales.",
        "h1": "Brazos de Control de Aluminio Forjado para Mercedes-Benz",
        "lead": "272 SKUs verificados en línea (74 con fotografías reales de fábrica) para Mercedes-Benz Clase C, E, S, GLC, GLE, GLS y Sprinter bajo estándar IATF 16949:2016.",
        "models_es": "Mercedes-Benz Clase C (W204/W205), E (W211/W212/W213), S (W221/W222), GLC, GLE (W166/W167) y GLS",
        "prose_html": """
        <h2>Cobertura Integral en Suspensión para Sedanes de Lujo y SUVs Mercedes-Benz</h2>
        <p>Las plataformas multibrazo de Mercedes-Benz (W204, W205, W212, W213, W222, X253 GLC y W166/W167 GLE) requieren brazos de control de aluminio forjado con alojamiento preciso para amortiguación neumática AIRMATIC y bujes de aislamiento acústico de alto confort. Zhejiang MingTu ofrece <strong>272 SKUs en línea</strong> con referencias cruzadas OE verificadas y fotografía directa de producción.</p>
        <ul>
          <li><strong>Control Total en Planta Propia (30,000 m&sup2;):</strong> Forjado 650T–3,000T, tratamiento T6 interno, mecanizado CNC de 4/5 ejes (±0.02 mm) e inspección CMM 3D.</li>
          <li><strong>Protección Anticorrosiva:</strong> Acabado pasivado probado 720–1,000+ horas en cámara salina ASTM B117.</li>
          <li><strong>Condiciones B2B Flexibles:</strong> MOQ desde 1 caja en stock, garantía de 24 meses / 100,000 km y logística global FOB / CIF / DDP.</li>
        </ul>
        """,
    },
]

# ==========================================================================
# SPANISH (/es/) PRODUCT-TYPE LANDING PAGES (5 Core Product Lines)
# ==========================================================================
ES_PRODUCT_TYPES = [
    {
        "es_slug": "brazos-de-control",
        "en_slug": "control-arms",
        "item_matches": ["Control Arm"],
        "hero_img": "home-cap-1",
        "short_name": "Brazos de Control",
        "title": "Fabricante de Brazos de Control de Aluminio Forjado (6061-T6 / 6082-T6) | MingTu",
        "description": "Fábrica IATF 16949 de brazos de control de aluminio forjado en China. 1,284+ SKUs en línea para Tesla, Audi, BMW, Mercedes, Land Rover y Volvo. MOQ 1 caja.",
        "h1": "Brazos de Control de Aluminio Forjado — Fabricante Directo OEM y Aftermarket",
        "lead": "Forjado en caliente en prensas de 650T–3,000T con aleaciones 6061-T6, 6082-T6 y 7075, tratamiento térmico T6 en planta y mecanizado CNC de 4 y 5 ejes (±0.02 mm).",
        "body_html": """
        <h2>Ventajas del Aluminio Forjado Frente a Brazos Fundidos o Estampados</h2>
        <p>El brazo de control (horquilla o brazo oscilante) conecta el portamangueta con el subchasis y absorbe continuamente cargas de frenado, curvas e impactos. A diferencia de las piezas fundidas por gravedad —que pueden presentar porosidad interna y fractura frágil—, los <strong>brazos de control forjados en caliente</strong> de Zhejiang MingTu alinean el flujo de grano metálico a lo largo de la geometría estructural bajo prensas de <strong>650T a 3,000T</strong>, logrando mayor resistencia a la fatiga con hasta 40–50% menos peso no suspendido que el acero.</p>
        <h2>Control Vertical Completo en Nuestra Planta de 30,000 m&sup2;</h2>
        <ul>
          <li><strong>Aleaciones Certificadas 6061-T6 / 6082-T6 / 7075:</strong> Verificadas por espectrometría óptica en cada lote de lingotes.</li>
          <li><strong>Tratamiento Térmico T6 Propio:</strong> Control térmico automatizado y prueba de dureza Brinell en planta.</li>
          <li><strong>Mecanizado CNC de 4 y 5 Ejes (40+ Centros):</strong> Tolerancia de ±0.02 mm en alojamientos de bujes y conos de rótula.</li>
          <li><strong>Tratamiento Superficial de 3 Pasos:</strong> Granallado Sa 2.5, acabado vibratorio y pasivado ácido con resistencia de 720–1,000+ horas en prueba salina ASTM B117.</li>
          <li><strong>Condiciones Comerciales B2B:</strong> MOQ 1 caja completa en stock / 200 pzas ODM, garantía de 24 meses / 100,000 km y envíos FOB, CIF, EXW o DDP.</li>
        </ul>
        """,
    },
    {
        "es_slug": "bieletas-estabilizadoras",
        "en_slug": "stabilizer-links",
        "item_matches": ["Stabilizer Link"],
        "hero_img": "home-cap-3",
        "short_name": "Bieletas Estabilizadoras",
        "title": "Fabricante de Bieletas de Barra Estabilizadora (IATF 16949) | MingTu",
        "description": "Fábrica IATF 16949 de bieletas estabilizadoras en aluminio forjado y acero de alta resistencia. 182+ SKUs en línea para BMW, Mercedes, Audi, Tesla y más.",
        "h1": "Bieletas de Barra Estabilizadora — Suministro Mayorista de Calidad OEM",
        "lead": "Bieletas en aluminio forjado 6061-T6 / 6082-T6 y acero aleado con pernos 40Cr bruñidos a espejo, asientos POM de baja fricción y guardapolvos CR sellados.",
        "body_html": """
        <h2>Operación Silenciosa y Larga Vida Útil Sin Golpeteos Prematuros</h2>
        <p>Las bieletas estabilizadoras (tirantes de barra estabilizadora) son uno de los componentes de mayor rotación en el mercado aftermarket. Para eliminar ruidos prematuros por ingreso de agua o juego axial, Zhejiang MingTu fabrica sus <strong>182+ SKUs en línea</strong> bajo el mismo sistema certificado <strong>IATF 16949:2016</strong> de nuestros brazos de control forjados.</p>
        <ul>
          <li><strong>Pernos de Acero Aleado 40Cr Bruñidos:</strong> Templado por inducción y acabado superficial espejo para conservar un torque rotacional uniforme.</li>
          <li><strong>Sellado Multicapa Contra Humedad:</strong> Guardapolvos de cloropreno (CR) con doble clip metálico y grasa sintética de complejo de litio.</li>
          <li><strong>Consolidación Sencilla:</strong> Combine bieletas desde MOQ 1 caja junto con brazos de control, bujes y terminales en un solo contenedor FOB, CIF o DDP.</li>
        </ul>
        """,
    },
    {
        "es_slug": "rotulas-de-suspension",
        "en_slug": "ball-joints",
        "item_matches": ["Ball Joint"],
        "hero_img": "qual-2",
        "short_name": "Rótulas de Suspensión",
        "title": "Fabricante de Rótulas de Suspensión Reforzadas (IATF 16949) | MingTu",
        "description": "Rótulas de suspensión certificadas IATF 16949 con pernos 40Cr endurecidos por inducción, mecanizado CNC ±0.02 mm y prueba de extracción axial. MOQ 1 caja.",
        "h1": "Rótulas de Suspensión — Forjadas y Validadas Contra Extracción Axial",
        "lead": "Rótulas superiores e inferiores críticas para la seguridad vial con carcasa forjada, perno 40Cr templado por inducción y validación de fuerza pull-out en laboratorio.",
        "body_html": """
        <h2>Ingeniería de Seguridad en Componentes de Carga Crítica</h2>
        <p>Una rótula de suspensión soporta directamente el peso de cada esquina del vehículo mientras articula el giro de dirección. En Zhejiang MingTu controlamos cada etapa crítica: mecanizado CNC de ±0.02 mm en diámetros de ajuste a presión y conos de montaje, templado diferencial del perno 40Cr (superficie esférica resistente al desgaste con núcleo dúctil anti-fractura) y pruebas destructivas de fuerza de extracción (<em>pull-out / push-out</em>) por lote.</p>
        <ul>
          <li><strong>Verificación 3D CMM y Detección de Grietas:</strong> Garantía de acople 1:1 en manguetas de aluminio y hierro fundido.</li>
          <li><strong>Tornillería Completa Incluida:</strong> Suministradas con tuercas autoblocantes, seguros y pernos anticorrosivos según especificación OE.</li>
          <li><strong>Respaldo Directo de Fábrica:</strong> Garantía de 24 meses / 100,000 km y MOQ desde 1 caja en stock.</li>
        </ul>
        """,
    },
    {
        "es_slug": "terminales-de-direccion",
        "en_slug": "tie-rod-ends",
        "item_matches": ["Tie Rod End", "Rack End", "Tie Rod Assy"],
        "hero_img": "proc-4",
        "short_name": "Terminales de Dirección",
        "title": "Terminales de Dirección, Axiales y Conjuntos Completos | MingTu",
        "description": "Fabricante IATF 16949 de terminales de dirección exteriores, axiales interiores y conjuntos completos. 169+ SKUs en línea para BMW, Mercedes, Audi y más.",
        "h1": "Terminales de Dirección, Axiales (Rack Ends) y Conjuntos Completos",
        "lead": "169+ SKUs en línea de terminales exteriores, barras axiales interiores y conjuntos preensamblados con roscas métricas CNC verificadas al 100%.",
        "body_html": """
        <h2>Alineación Exacta y Dirección Firme Sin Holguras</h2>
        <p>Incluso una holgura mínima en un terminal exterior o axial interior provoca desgaste irregular de neumáticos y fallas en la calibración de sistemas EPS y ADAS. Zhejiang MingTu produce <strong>169+ SKUs en línea</strong> (87 terminales exteriores, 43 axiales interiores y 39 conjuntos completos listos para instalar) con cuerpos forjados de alta resistencia al pandeo y verificación 100% con calibres Pasa/No-Pasa en todas las roscas izquierdas y derechas.</p>
        <ul>
          <li><strong>Protección Salina 720–1,000h+ (ASTM B117):</strong> Evita que las roscas de ajuste se agarroten por corrosión en climas húmedos o invernales.</li>
          <li><strong>Listos para Alineación:</strong> Torque de articulación calibrado a curva OEM, con contratuercas y caras planas para llave de taller.</li>
          <li><strong>Suministro Integral B2B:</strong> MOQ 1 caja en stock, empaque neutro o marca privada y envíos globales FOB / CIF / DDP.</li>
        </ul>
        """,
    },
    {
        "es_slug": "bujes-de-suspension",
        "en_slug": "bushings",
        "item_matches": ["Bushing", "Bushing Kit"],
        "hero_img": "qual-4",
        "short_name": "Bujes de Suspensión",
        "title": "Bujes de Brazo de Control y Bujes Hidráulicos (IATF 16949) | MingTu",
        "description": "Fabricante IATF 16949 de bujes de caucho natural virgen y bujes hidráulicos para brazos de control forjados. 171+ SKUs en línea para Audi, BMW, Mercedes y más.",
        "h1": "Bujes de Brazo de Control y Bujes Hidráulicos de Alta Durabilidad",
        "lead": "171+ SKUs en línea de bujes vulcanizados de caucho natural virgen e hidráulicos con casquillos CNC de ±0.02 mm para aislamiento NVH silencioso.",
        "body_html": """
        <h2>Adherencia Caucho-Metal y Tolerancia Exacta para Brazos de Aluminio</h2>
        <p>Los bujes definen la estabilidad al frenar y el silencio de marcha. Para evitar fisuras prematuras o desprendimiento del casquillo interno, MingTu formula compuestos de <strong>caucho natural virgen (NR)</strong> estables de -40&deg;C a +110&deg;C, vulcanizados con imprimación química de doble capa y verificados en dureza Shore-A, fatiga torsional y envejecimiento por ozono.</p>
        <ul>
          <li><strong>Opciones Hidráulicas OE y Sólidas Reforzadas (HD):</strong> Cobertura para brazos BMW, Audi, Mercedes-Benz, Land Rover, Volvo y Tesla.</li>
          <li><strong>Casquillo Exterior CNC ±0.02 mm:</strong> Ajuste a presión exacto que protege el ojo del brazo de aluminio forjado contra grietas durante el montaje.</li>
          <li><strong>Compra Flexible:</strong> Disponibles preinstalados en el brazo o como repuesto individual desde MOQ 1 caja.</li>
        </ul>
        """,
    },
]

ES_CHINESE_EV = {
    "es_slug": "vehiculos-electricos-chinos",
    "en_slug": "chinese-ev-suspension-parts",
    "title": "Suspensión y Brazos de Control para Vehículos Eléctricos Chinos (BYD, Zeekr, NIO, Li Auto, Hongqi, Xpeng) | MingTu",
    "description": "Fabricante IATF 16949 de brazos de control de aluminio forjado para BYD, Zeekr 007, NIO ET5/ES6, Li Auto L6, Hongqi H5/H9/HS5 y Xpeng. 30+ moldes nuevos 2026.",
    "h1": "Brazos de Control y Suspensión para Vehículos Eléctricos Chinos (BYD, Zeekr, NIO, Li Auto, Hongqi y Xpeng)",
    "lead": "Brazos de control de aluminio forjado 6061-T6 y 6082-T6 diseñados para las flotas en rápida expansión de autos eléctricos chinos en México, Latinoamérica, España, Europa y Medio Oriente.",
}
