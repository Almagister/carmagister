#!/usr/bin/env python3
"""
Generador del sitio Carmagister. Sin dependencias: solo Python 3.

Uso:   python3 herramientas/generar.py
Lee:   contenido/*.md  (un archivo por artículo, con encabezado entre '---')
       js/config.js    (nombre de la marca, lema y redes)
Crea:  index.html, paginas de sección, articulos/<slug>.html, img/<slug>.svg,
       acerca.html, 404.html, sitemap.xml, robots.txt y site.webmanifest

El resultado es HTML estático. En Render se publica la raíz del repositorio,
sin compilar.
"""
import html
import json
import re
import pathlib
import datetime

RAIZ = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://carmagister.com"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio",
         "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

WORDMARK_OSCURO = "img/marca/carmagister-4A-franjas-gruesas-transparente-texto-oscuro.svg"
WORDMARK_BLANCO = "img/marca/carmagister-4A-franjas-gruesas-transparente-texto-blanco.svg"
OG_IMAGE = "/img/og-carmagister.png"

# ---------- Indicadores de la barra superior (editar cada semana) ----------
INDICADORES = [
    {"et": "Índice Manheim (noviembre)", "val": "207.0", "var": "+0.1% en el mes; +0.8% anual", "clase": "sube", "slug": "manheim-noviembre-207"},
    {"et": "Black Book (semana 28 nov.)", "val": "-0.49%", "var": "mayoreo semanal; conversión 60%", "clase": "baja", "slug": "black-book-semana-28-noviembre-049"},
    {"et": "Gasolina regular (AAA, 7 dic.)", "val": "$3.48/gal", "var": "diésel $5.46/gal", "clase": "baja", "slug": "aaa-gasolina-348-diesel-546"},
    {"et": "Ventas de autos nuevos (nov.)", "val": "15.7M", "var": "SAAR; volumen 1.2 millones", "clase": "neutro", "slug": "cox-ventas-noviembre-saar-157"},
]

# Dos mundos, y solo dos. La clave interna de cada nota es "autos" o "subastas".
CATEGORIAS = {
    "autos": {"nombre": "Autos", "colores": ("#3a4250", "#0E1116"), "acento": "#F5F3EE"},
    "subastas": {"nombre": "Subastas de autos", "colores": ("#E3262E", "#0E1116"), "acento": "#F5F3EE"},
}

# Páginas viejas que siguen existiendo para no dejar un 404. Apuntan a la sección.
REDIRECCIONES = [
    ("autos-nuevos.html", "autos.html", "Autos"),
    ("modelos.html", "autos.html", "Autos"),
    ("articulos/gm-tercer-trimestre-2026.html", "autos.html", "Autos"),
    ("articulos/copart-opcion-ceo-adair-20-millones.html", "subastas.html", "Subastas de autos"),
]

# Orden fijo. La lista es la única fuente de iconos: no hay otras redes.
REDES = [
    ("youtube", "YouTube", "Desnudando los Negocios",
     '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M23.5 6.2a3 3 0 0 0-2.1-2.1C19.5 3.6 12 3.6 12 3.6s-7.5 0-9.4.5A3 3 0 0 0 .5 6.2 31 31 0 0 0 0 12a31 31 0 0 0 .5 5.8 3 3 0 0 0 2.1 2.1c1.9.5 9.4.5 9.4.5s7.5 0 9.4-.5a3 3 0 0 0 2.1-2.1A31 31 0 0 0 24 12a31 31 0 0 0-.5-5.8z"/><path fill="#0E1116" d="M9.8 15.5v-7l6.2 3.5-6.2 3.5z"/></svg>'),
    ("tiktok", "TikTok", "@dlosnegocios",
     '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M14 3v11a4 4 0 1 1-4-4"/><path d="M14 3c.5 3 2.5 5 6 5"/></svg>'),
    ("facebook", "Facebook", "Desnudando los Negocios",
     '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="4"/><path d="M15 8h-2a2 2 0 0 0-2 2v11M9 13h6"/></svg>'),
    ("instagram", "Instagram", "@desnudandolosnegocios",
     '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor"/></svg>'),
    ("x", "X", "@DesnudandoN",
     '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M14.7 10.3 22.4 2h-1.8l-6.7 7.2L8.2 2H2l8.1 11.1L2 22h1.8l7.1-7.6L15.8 22H22l-7.3-11.7Zm-2.5 2.7-.8-1.1L4.6 3.3h2.8l5.3 7.1.8 1.1 6.9 9.2h-2.8l-5.4-7.7Z"/></svg>'),
]

e = lambda s: html.escape(s, quote=True)


def leer_config():
    txt = (RAIZ / "js" / "config.js").read_text(encoding="utf-8")
    marca = re.search(r'marca:\s*"([^"]+)"', txt)
    lema = re.search(r'lema:\s*"([^"]+)"', txt)
    sitio = re.search(r'sitio:\s*"([^"]+)"', txt)
    bloque = re.search(r"redes:\s*\{([^}]+)\}", txt)
    redes = {}
    if bloque:
        redes = dict(re.findall(r'(\w+):\s*"([^"]+)"', bloque.group(1)))
    return (
        marca.group(1) if marca else "Carmagister",
        lema.group(1) if lema else "",
        (sitio.group(1).rstrip("/") if sitio else BASE),
        redes,
    )


MARCA, LEMA, SITIO, REDES_URL = leer_config()


def fecha_larga(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def canon(ruta):
    if not ruta or ruta in ("index.html", "/"):
        return SITIO + "/"
    return SITIO + "/" + ruta.lstrip("/")


def json_ld(data):
    texto = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{texto}</script>'


# ---------- Lectura de artículos ----------
def leer_articulo(ruta):
    txt = ruta.read_text(encoding="utf-8")
    _, cab, cuerpo = txt.split("---", 2)
    meta = {"extra": []}
    for linea in cab.strip().splitlines():
        clave, _, valor = linea.partition(":")
        clave, valor = clave.strip(), valor.strip()
        if clave == "extra":
            nombre, _, url = valor.partition("|")
            meta["extra"].append((nombre.strip(), url.strip()))
        else:
            meta[clave] = valor
    meta["cuerpo"] = cuerpo.strip()
    meta["palabras"] = len(re.findall(r"\w+", re.sub(r"^#+ ", "", cuerpo, flags=re.M)))
    return meta


def md_a_html(md):
    """Markdown mínimo: párrafos, '## subtítulos' y listas '- '."""
    salida = []
    for bloque in re.split(r"\n\s*\n", md.strip()):
        bloque = bloque.strip()
        if bloque.startswith("## "):
            salida.append(f"<h2>{e(bloque[3:])}</h2>")
        elif all(l.strip().startswith("- ") for l in bloque.splitlines()):
            items = "".join(f"<li>{e(l.strip()[2:])}</li>" for l in bloque.splitlines())
            salida.append(f"<ul>{items}</ul>")
        else:
            salida.append(f"<p>{e(' '.join(bloque.split()))}</p>")
    return "\n".join(salida)


# ---------- Imágenes SVG generadas (sin derechos de autor) ----------
ICONOS = {
    "martillo": '<g transform="translate(560 120) rotate(-35)"><rect x="-70" y="-38" width="140" height="76" rx="14" fill="#fff"/><rect x="-14" y="38" width="28" height="190" rx="10" fill="#fff"/></g><rect x="470" y="330" width="230" height="34" rx="10" fill="#fff" opacity=".9"/>',
    "grafica": '<polyline points="420,330 500,260 560,290 640,180 720,220" fill="none" stroke="#fff" stroke-width="18" stroke-linecap="round" stroke-linejoin="round"/><circle cx="720" cy="220" r="16" fill="#fff"/><line x1="410" y1="360" x2="740" y2="360" stroke="#fff" stroke-width="8" opacity=".6"/>',
    "gasolina": '<rect x="480" y="150" width="150" height="220" rx="18" fill="#fff"/><rect x="505" y="180" width="100" height="60" rx="8" fill="currentColor" opacity=".35"/><path d="M630 200 h40 a20 20 0 0 1 20 20 v110 a20 20 0 0 1 -40 0 v-60" fill="none" stroke="#fff" stroke-width="14" stroke-linecap="round"/>',
    "podio": '<rect x="440" y="250" width="100" height="120" rx="8" fill="#fff" opacity=".8"/><rect x="545" y="180" width="100" height="190" rx="8" fill="#fff"/><rect x="650" y="290" width="100" height="80" rx="8" fill="#fff" opacity=".65"/><circle cx="595" cy="140" r="22" fill="#fff"/>',
    "auto": '<path d="M410 330 q0-40 40-48 l60-12 l60-60 q12-12 30-12 h120 q22 0 34 18 l40 54 q40 8 40 50 v20 h-424z" fill="#fff"/><circle cx="480" cy="352" r="34" fill="#fff" stroke="currentColor" stroke-width="14"/><circle cx="740" cy="352" r="34" fill="#fff" stroke="currentColor" stroke-width="14"/>',
    "hoja": '<path d="M600 130 C 740 150 760 300 640 370 C 560 410 470 360 470 280 C 470 200 520 140 600 130z" fill="#fff"/><path d="M500 370 C 560 300 600 250 660 190" stroke="currentColor" stroke-width="12" fill="none" stroke-linecap="round" opacity=".5"/>',
}


def crear_svg(a):
    cat = CATEGORIAS[a["categoria"]]
    c1, c2 = cat["colores"]
    icono = ICONOS.get(a.get("icono", "auto"), ICONOS["auto"])
    dato = a.get("dato", "")
    if len(dato) <= 8:
        fs = 92
    elif len(dato) <= 12:
        fs = 68
    else:
        fs = 52
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" role="img" aria-label="{e(a["titulo"])}">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
    <pattern id="p" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#fff" stroke-opacity=".07"/></pattern>
  </defs>
  <rect width="800" height="450" fill="url(#g)"/>
  <rect width="800" height="450" fill="url(#p)"/>
  <circle cx="680" cy="80" r="220" fill="#fff" opacity=".06"/>
  <g color="{c2}" opacity=".95">{icono}</g>
  <text x="48" y="96" font-family="system-ui,Segoe UI,Arial" font-size="26" font-weight="800" fill="{cat["acento"]}" letter-spacing="4">{e(cat["nombre"].upper())}</text>
  <text x="44" y="250" font-family="system-ui,Segoe UI,Arial" font-size="{fs}" font-weight="900" fill="#fff">{e(dato)}</text>
  <text x="48" y="400" font-family="system-ui,Segoe UI,Arial" font-size="20" font-weight="600" fill="#fff" opacity=".75">{e(MARCA)}</text>
</svg>
'''


def logo_html(prefijo):
    return (
        f'<a class="logo" href="{prefijo}index.html">'
        f'<span class="logo-marco">'
        f'<img class="logo-img logo-para-claro" src="{prefijo}{WORDMARK_OSCURO}" alt="{e(MARCA)}">'
        f'<img class="logo-img logo-para-oscuro" src="{prefijo}{WORDMARK_BLANCO}" alt="{e(MARCA)}">'
        f'</span></a>'
    )


def nav_html(prefijo, seccion):
    items = [
        ("autos", "Autos", f"{prefijo}autos.html"),
        ("subastas", "Subastas de autos", f"{prefijo}subastas.html"),
        ("todas", "Todas", f"{prefijo}todas.html"),
        ("acerca", "Acerca", f"{prefijo}acerca.html"),
    ]
    partes = []
    for clave, nombre, href in items:
        cls = ' class="activo" aria-current="page"' if clave == seccion else ""
        partes.append(f'<a{cls} href="{href}">{nombre}</a>')
    yt = REDES_URL.get("youtube", "#")
    partes.append(
        f'<a class="cta" data-red="youtube" href="{e(yt)}" target="_blank" rel="noopener">YouTube</a>'
    )
    return "\n    ".join(partes)


def cargar_fotos():
    ruta = RAIZ / "img" / "creditos.json"
    if not ruta.exists():
        return {}
    return json.loads(ruta.read_text(encoding="utf-8"))


def asignar_foto(a, fotos):
    foto = fotos.get(a["slug"])
    if foto and (RAIZ / foto["archivo"]).exists():
        a["foto"] = foto


def pieza_imagen(a, prefijo):
    foto = a.get("foto")
    if foto:
        return f'<img src="{prefijo}{foto["archivo"]}" alt="{e(foto["alt"])}">'
    return ""


def credito_corto(a):
    foto = a.get("foto")
    if not foto:
        return ""
    return f'<span class="credito-mini">Foto: {e(foto["autor"])}, {e(foto["licencia"])}</span>'


def credito_largo(a, prefijo_no_usado=""):
    foto = a.get("foto")
    if not foto:
        return ""
    return (
        f'<figcaption class="credito">Foto: {e(foto["autor"])}. '
        f'<a href="{e(foto["fuente_url"])}" target="_blank" rel="noopener">{e(foto["fuente"])}</a>, '
        f'<a href="{e(foto["licencia_url"])}" target="_blank" rel="noopener">{e(foto["licencia"])}</a>.</figcaption>'
    )


def imagen_og(a):
    foto = a.get("foto")
    if foto:
        return SITIO + "/" + foto["archivo"], foto["alt"], 1200, 675
    return SITIO + OG_IMAGE, MARCA, 1200, 630


def cabeza(titulo, descripcion, prefijo, ruta, seccion=None, tipo="website", fecha=None, noindex=False, og=None):
    url = canon(ruta)
    if og:
        imagen, alt_img, ancho, alto = og
    else:
        imagen, alt_img, ancho, alto = SITIO + OG_IMAGE, MARCA, 1200, 630
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    publicado = f'<meta property="article:published_time" content="{e(fecha)}">\n' if fecha else ""
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{e(url)}">
{robots}<meta property="og:locale" content="es">
<meta property="og:site_name" content="{e(MARCA)}">
<meta property="og:type" content="{e(tipo)}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(imagen)}">
<meta property="og:image:width" content="{ancho}">
<meta property="og:image:height" content="{alto}">
<meta property="og:image:alt" content="{e(alt_img)}">
{publicado}<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@DesnudandoN">
<meta name="twitter:title" content="{e(titulo)}">
<meta name="twitter:description" content="{e(descripcion)}">
<meta name="twitter:image" content="{e(imagen)}">
<meta name="theme-color" content="#0E1116">
<link rel="icon" href="{prefijo}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{prefijo}apple-touch-icon.png" type="image/png">
<link rel="apple-touch-icon" href="{prefijo}apple-touch-icon.png">
<link rel="manifest" href="{prefijo}site.webmanifest">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Source+Sans+3:ital,wght@0,400;0,600;0,700;1,400&family=Source+Serif+4:opsz,wght@8..60,500;8..60,650;8..60,700&display=swap">
<link rel="stylesheet" href="{prefijo}css/estilos.css">
</head>
<body>
<a class="saltar" href="#contenido">Saltar al contenido</a>
<div class="barra-top"><div class="contenedor"><span data-lema>{e(LEMA)}</span></div></div>
<header class="encabezado"><div class="contenedor">
  {logo_html(prefijo)}
  <button class="menu-boton" aria-expanded="false" aria-controls="nav" aria-label="Abrir menú">Menú</button>
  <nav class="nav-principal" id="nav" aria-label="Principal">
    {nav_html(prefijo, seccion)}
  </nav>
</div></header>
'''


def pie(prefijo):
    enlaces = "".join(
        f'<li><a data-red="{r}" href="{e(REDES_URL.get(r, "#"))}" target="_blank" rel="noopener">{n}</a></li>'
        for r, n, _, _ in REDES
    )
    return f'''<footer class="pie"><div class="contenedor">
  <div>
    {logo_html(prefijo)}
    <p>Noticias y opinión, en español, sobre dos mundos del mercado de autos en Estados Unidos: los autos y las subastas de autos.</p>
  </div>
  <div><h2>Secciones</h2><ul>
    <li><a href="{prefijo}autos.html">Autos</a></li>
    <li><a href="{prefijo}subastas.html">Subastas de autos</a></li>
    <li><a href="{prefijo}todas.html">Todas las noticias</a></li>
    <li><a href="{prefijo}acerca.html">Acerca de</a></li>
  </ul></div>
  <div><h2>Síguenos</h2><ul>
    {enlaces}
  </ul></div>
  <div class="pie-legal">
    <span>© <span data-anio>2026</span> <span data-marca>{e(MARCA)}</span>. Todos los derechos reservados.</span>
    <span>Cada nota enlaza a su fuente original. Las cifras corresponden a la fecha de publicación.</span>
  </div>
</div></footer>
<script src="{prefijo}js/config.js"></script>
<script src="{prefijo}js/main.js"></script>
</body>
</html>
'''


def tarjeta(a, prefijo):
    return f'''<a class="tarjeta" href="{prefijo}articulos/{a["slug"]}.html">
  <div class="imagen">{pieza_imagen(a, prefijo)}</div>
  {credito_corto(a)}
  <div class="cuerpo">
    <span><span class="etiqueta {a["categoria"]}">{CATEGORIAS[a["categoria"]]["nombre"]}</span></span>
    <h3>{e(a["titulo"])}</h3>
    <p>{e(a["resumen"])}</p>
    <span class="meta"><time datetime="{a["fecha"]}">{fecha_larga(a["fecha"])}</time></span>
  </div>
</a>'''


def bloque_redes():
    redes = "".join(
        f'<a class="red {r}" data-red="{r}" href="{e(REDES_URL.get(r, "#"))}" target="_blank" rel="noopener">{ic}<span>{n}<small>{d}</small></span></a>'
        for r, n, d, ic in REDES
    )
    return f'''<section class="contenedor seccion" id="redes">
  <div class="boletin">
    <div>
      <h2>El resumen de la semana</h2>
      <p>Lanzamientos, precios y recalls, y lo que pasa en Copart, IAA y Manheim. Gratis y en español, en YouTube y en las redes de Desnudando los Negocios.</p>
    </div>
    <div class="redes">{redes}</div>
  </div>
</section>'''


def org_ld():
    return {
        "@context": "https://schema.org",
        "@type": "NewsMediaOrganization",
        "name": MARCA,
        "url": SITIO + "/",
        "description": LEMA,
        "logo": SITIO + "/apple-touch-icon.png",
        "sameAs": [REDES_URL[r] for r, _, _, _ in REDES if r in REDES_URL],
    }


def pagina_inicio(arts):
    dest = next((a for a in arts if a.get("destacado") == "si"), arts[0])
    autos = [a for a in arts if a["categoria"] == "autos"][:6]
    subastas = [a for a in arts if a["categoria"] == "subastas"][:6]
    n_aut = sum(1 for a in arts if a["categoria"] == "autos")
    n_sub = sum(1 for a in arts if a["categoria"] == "subastas")
    ind = "".join(
        f'<a class="indicador" href="articulos/{i["slug"]}.html"><div class="et">{e(i["et"])}</div><div class="val">{e(i["val"])}</div><div class="var {i["clase"]}">{e(i["var"])}</div></a>'
        for i in INDICADORES
    )
    titulo = f"{MARCA} | {LEMA}"
    descripcion = "Noticias y opinión, en español, sobre dos mundos: autos (lanzamientos, tecnología, ventas, precios y recalls) y subastas de autos (Copart, IAA, Manheim, ACV y OPENLANE) en Estados Unidos."
    h = cabeza(titulo, descripcion, "", "index.html")
    h += json_ld(org_ld()) + "\n"
    h += f'<section class="indicadores" aria-label="Indicadores del mercado"><div class="contenedor">{ind}</div></section>\n<main id="contenido">\n'
    h += f'''<section class="contenedor destacado" aria-label="Noticia destacada">
  <a class="destacado-tarjeta" href="articulos/{dest["slug"]}.html">
    <div class="imagen">{pieza_imagen(dest, "")}</div>
    <div class="cuerpo">
      <span><span class="etiqueta {dest["categoria"]}">Destacado · {CATEGORIAS[dest["categoria"]]["nombre"]}</span></span>
      <h1>{e(dest["titulo"])}</h1>
      <p>{e(dest["resumen"])}</p>
      <span class="meta"><time datetime="{dest["fecha"]}">{fecha_larga(dest["fecha"])}</time></span>
      <span class="leer">Leer la nota →</span>
      {credito_corto(dest)}
    </div>
  </a>
</section>
<section class="contenedor seccion" id="autos">
  <div class="seccion-cabecera"><h2><span class="punto"></span>Autos</h2><p>Lanzamientos, tecnología, ventas, precios, recalls y gasolina · <a class="ver-todas" href="autos.html">Ver las {n_aut} →</a></p></div>
  <div class="rejilla">{"".join(tarjeta(a, "") for a in autos)}</div>
</section>
<section class="contenedor seccion" id="subastas">
  <div class="seccion-cabecera"><h2><span class="punto"></span>Subastas de autos</h2><p>Copart · IAA · Manheim · ACV · OPENLANE · precios de subasta · <a class="ver-todas" href="subastas.html">Ver las {n_sub} →</a></p></div>
  <div class="rejilla">{"".join(tarjeta(a, "") for a in subastas)}</div>
</section>
{bloque_redes()}
</main>
'''
    h += pie("")
    return h


def relacionados(a, arts):
    misma = [x for x in arts if x is not a and x["categoria"] == a["categoria"]]
    otras = [x for x in arts if x is not a and x["categoria"] != a["categoria"]]
    return (misma + otras)[:3]


def pagina_articulo(a, arts):
    cat = CATEGORIAS[a["categoria"]]
    extras = ""
    if a["extra"]:
        extras = "<ul>" + "".join(
            f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(n)}</a></li>' for n, u in a["extra"]
        ) + "</ul>"
    rel = relacionados(a, arts)
    ruta = f'articulos/{a["slug"]}.html'
    titulo = f'{a["titulo"]} | {MARCA}'
    og = imagen_og(a)
    h = cabeza(titulo, a["resumen"], "../", ruta, seccion=a["categoria"], tipo="article", fecha=a["fecha"], og=og)
    h += json_ld({
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": a["titulo"],
        "description": a["resumen"],
        "datePublished": a["fecha"],
        "dateModified": a["fecha"],
        "inLanguage": "es",
        "image": og[0],
        "mainEntityOfPage": canon(ruta),
        "author": {"@type": "Organization", "name": MARCA},
        "publisher": {
            "@type": "Organization",
            "name": MARCA,
            "logo": {"@type": "ImageObject", "url": SITIO + "/apple-touch-icon.png"},
        },
    }) + "\n"
    h += json_ld({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": SITIO + "/"},
            {"@type": "ListItem", "position": 2, "name": cat["nombre"], "item": canon(a["categoria"] + ".html")},
            {"@type": "ListItem", "position": 3, "name": a["titulo"], "item": canon(ruta)},
        ],
    }) + "\n"
    minutos = max(1, round(a["palabras"] / 200))
    h += f'''<main id="contenido">
<article class="articulo">
  <figure class="portada-figura"><div class="portada">{pieza_imagen(a, "../")}</div>{credito_largo(a)}</figure>
  <div class="contenido">
    <div class="migas"><a href="../index.html">Inicio</a> · <a href="../{a["categoria"]}.html">{cat["nombre"]}</a></div>
    <span class="etiqueta {a["categoria"]}">{cat["nombre"]}</span>
    <h1>{e(a["titulo"])}</h1>
    <p class="bajada">{e(a["resumen"])}</p>
    <div class="linea-meta meta"><span><time datetime="{a["fecha"]}">{fecha_larga(a["fecha"])}</time></span><span>Redacción <span data-marca>{e(MARCA)}</span></span><span>{minutos} min de lectura</span></div>
    <div class="texto">
{md_a_html(a["cuerpo"])}
    </div>
    <aside class="fuente">
      <strong>Fuente</strong>
      <a href="{e(a["fuente_url"])}" target="_blank" rel="noopener">{e(a["fuente_nombre"])}</a>
      {('<div style="margin-top:8px"><strong>Fuentes adicionales</strong>' + extras + '</div>') if extras else ''}
    </aside>
    <p class="nota-ia">Nota redactada con información pública de las fuentes citadas. Las cifras corresponden a la fecha de publicación.</p>
  </div>
</article>
<section class="contenedor seccion relacionados">
  <div class="seccion-cabecera"><h2><span class="punto"></span>Más noticias</h2><p><a href="../todas.html">Ver todas →</a></p></div>
  <div class="rejilla">{"".join(tarjeta(x, "../") for x in rel)}</div>
</section>
{bloque_redes()}
</main>
'''
    h += pie("../")
    return h


def pagina_archivo(arts, titulo, descripcion, ruta, filtro_cat=None):
    if filtro_cat:
        lista = [a for a in arts if a["categoria"] == filtro_cat]
    else:
        lista = list(arts)
    h = cabeza(f"{titulo} | {MARCA}", descripcion, "", ruta, seccion=filtro_cat or "todas")
    h += "<main id=\"contenido\">\n"
    h += f"""<section class="contenedor seccion archivo">
  <div class="seccion-cabecera">
    <h1><span class="punto"></span>{e(titulo)}</h1>
    <p>{len(lista)} noticia{"s" if len(lista) != 1 else ""} · <a class="ver-todas" href="index.html">Volver al inicio</a></p>
  </div>
  <div class="rejilla">{"".join(tarjeta(a, "") for a in lista)}</div>
</section>
{bloque_redes()}
</main>
"""
    h += pie("")
    return h


def pagina_acerca():
    titulo = f"Acerca de {MARCA}"
    descripcion = "Carmagister es un sitio de noticias y opinión sobre el mercado de autos en Estados Unidos, del equipo detrás de Desnudando los Negocios."
    redes = "".join(
        f'<li><a data-red="{r}" href="{e(REDES_URL.get(r, "#"))}" target="_blank" rel="noopener">{n} — {d}</a></li>'
        for r, n, d, _ in REDES
    )
    h = cabeza(f"{titulo} | {MARCA}", descripcion, "", "acerca.html", seccion="acerca")
    h += json_ld(org_ld()) + "\n"
    h += f'''<main id="contenido">
<article class="articulo acerca">
  <div class="contenido">
    <p class="kicker">El sitio</p>
    <h1>Acerca de {e(MARCA)}</h1>
    <p class="bajada">{e(LEMA)}.</p>
    <div class="texto">
      <p>{e(MARCA)} es un sitio de noticias y opinión sobre el mercado de autos en Estados Unidos. Cubre dos mundos: los autos y las subastas de autos.</p>
      <p>Lo publica el equipo detrás de Desnudando los Negocios, el canal de YouTube de Antonio Estaba. Las notas están en español y cada una enlaza a la fuente de la que salen las cifras.</p>
      <h2>Qué cubre</h2>
      <ul>
        <li>Autos: lanzamientos, modelos y tecnología, ventas, precios, recalls, gasolina y aranceles.</li>
        <li>Subastas de autos: Copart, IAA, Manheim, ACV y OPENLANE, precios de subasta, autos de salvamento e inundados, y el mercado de concesionarios y mayoreo.</li>
      </ul>
      <h2>Cómo se escribe cada nota</h2>
      <p>Partimos de información pública: comunicados, informes de precios, registros oficiales y páginas de las propias empresas. La explicamos en español, con la fecha de la nota. Las cifras pueden cambiar después de publicarse. Antes de comprar un auto en subasta o en un lote, conviene verificar el vehículo y la fuente original.</p>
      <p>{e(MARCA)} informa y opina. No es un concesionario, no vende autos y no ofrece asesoría financiera ni legal.</p>
      <h2>Dónde seguirnos</h2>
      <ul>
        {redes}
      </ul>
    </div>
  </div>
</article>
</main>
'''
    h += pie("")
    return h


def pagina_404():
    titulo = f"Página no encontrada | {MARCA}"
    descripcion = "Esta dirección no corresponde a ninguna página de Carmagister."
    h = cabeza(titulo, descripcion, "/", "404.html", noindex=True)
    h += '''<main id="contenido">
<section class="contenedor error-pagina">
  <p class="kicker">Error 404</p>
  <h1>No encontramos esta página</h1>
  <p>La dirección no corresponde a ninguna nota ni sección de Carmagister.</p>
  <a class="boton" href="/index.html">Volver al inicio</a>
</section>
</main>
'''
    h += pie("/")
    return h


def pagina_redirect(destino, nombre, prefijo):
    """Página mínima: meta refresh y enlace canónico a la sección que la reemplaza."""
    canon_url = canon(destino)
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(nombre)} | {e(MARCA)}</title>
<meta http-equiv="refresh" content="0; url=/{destino}">
<link rel="canonical" href="{e(canon_url)}">
<meta name="robots" content="noindex">
<link rel="icon" href="{prefijo}favicon.svg" type="image/svg+xml">
</head>
<body>
<p>Esta página ahora está en <a href="/{destino}">{e(nombre)}</a>.</p>
</body>
</html>
'''


def escribir_sitemap(arts):
    urls = [("index.html", max(a["fecha"] for a in arts))]
    for ruta, filtro in (("autos.html", "autos"), ("subastas.html", "subastas"), ("todas.html", None)):
        fechas = [a["fecha"] for a in arts if filtro is None or a["categoria"] == filtro]
        urls.append((ruta, max(fechas)))
    urls.append(("acerca.html", "2026-12-07"))
    for a in arts:
        urls.append((f'articulos/{a["slug"]}.html', a["fecha"]))
    lineas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for ruta, fecha in urls:
        lineas.append("  <url>")
        lineas.append(f"    <loc>{e(canon(ruta))}</loc>")
        lineas.append(f"    <lastmod>{fecha}</lastmod>")
        lineas.append("  </url>")
    lineas.append("</urlset>\n")
    (RAIZ / "sitemap.xml").write_text("\n".join(lineas), encoding="utf-8")


def escribir_robots():
    (RAIZ / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /herramientas/\n"
        "Disallow: /contenido/\n"
        "\n"
        f"Sitemap: {SITIO}/sitemap.xml\n",
        encoding="utf-8",
    )


def escribir_manifest():
    data = {
        "name": MARCA,
        "short_name": MARCA,
        "lang": "es",
        "start_url": "/",
        "display": "browser",
        "background_color": "#F5F3EE",
        "theme_color": "#0E1116",
        "icons": [
            {"src": "/apple-touch-icon.png", "sizes": "1080x1080", "type": "image/png", "purpose": "any"}
        ],
    }
    (RAIZ / "site.webmanifest").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    arts = [leer_articulo(p) for p in sorted((RAIZ / "contenido").glob("*.md"))]
    fotos = cargar_fotos()
    for a in arts:
        asignar_foto(a, fotos)
    arts.sort(key=lambda a: (a["fecha"], a.get("destacado") == "si"), reverse=True)
    (RAIZ / "articulos").mkdir(exist_ok=True)
    (RAIZ / "img").mkdir(exist_ok=True)
    for a in arts:
        (RAIZ / "img" / f'{a["slug"]}.svg').write_text(crear_svg(a), encoding="utf-8")
        (RAIZ / "articulos" / f'{a["slug"]}.html').write_text(pagina_articulo(a, arts), encoding="utf-8")
        print(f'  {a["palabras"]:>4} palabras  {a["categoria"]:<13} {a["fecha"]}  {a["slug"]}')
    (RAIZ / "index.html").write_text(pagina_inicio(arts), encoding="utf-8")
    (RAIZ / "autos.html").write_text(
        pagina_archivo(arts, "Autos", "Lanzamientos, modelos, tecnología, ventas, precios, recalls, gasolina y aranceles en Estados Unidos.", "autos.html", "autos"),
        encoding="utf-8")
    (RAIZ / "subastas.html").write_text(
        pagina_archivo(arts, "Subastas de autos", "Copart, IAA, Manheim, ACV, OPENLANE, precios de subasta, salvamento e inundados, y el mercado de concesionarios y mayoreo.", "subastas.html", "subastas"),
        encoding="utf-8")
    for origen, destino, nombre in REDIRECCIONES:
        prefijo = "../" if "/" in origen else ""
        (RAIZ / origen).write_text(pagina_redirect(destino, nombre, prefijo), encoding="utf-8")
    (RAIZ / "todas.html").write_text(
        pagina_archivo(arts, "Todas las noticias", "Archivo de notas sobre el mercado de autos en Estados Unidos.", "todas.html"),
        encoding="utf-8")
    (RAIZ / "acerca.html").write_text(pagina_acerca(), encoding="utf-8")
    (RAIZ / "404.html").write_text(pagina_404(), encoding="utf-8")
    escribir_sitemap(arts)
    escribir_robots()
    escribir_manifest()
    print(f"Listo: {len(arts)} artículos + portada, secciones, acerca, 404, sitemap (marca: {MARCA})")


if __name__ == "__main__":
    main()
