#!/usr/bin/env python3
"""
Descarga una foto principal por artículo desde Wikimedia Commons.

Solo acepta licencias que permiten uso comercial y adaptación
(dominio público, CC0, CC BY, CC BY-SA). Recorta a 1200×675 WebP,
por debajo de 200 KB, y escribe img/creditos.json.

Uso: python3 herramientas/fotos.py
No hace falta ejecutarlo para publicar: las fotos ya van en el repositorio.
"""
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "img" / "fotos"
CREDITOS = RAIZ / "img" / "creditos.json"
API = "https://commons.wikimedia.org/w/api.php"
AGENTE = "Carmagister/1.0 (https://carmagister.com; seleccion editorial de fotos libres)"
ANCHO, ALTO = 1200, 675


def consultas(slug):
    reglas = [
        (("rav4",), ["Toyota RAV4", "Toyota RAV4 Hybrid"]),
        (("camry",), ["Toyota Camry", "Toyota Camry Hybrid"]),
        (("toyota-bz", "bz-2027"), ["Toyota bZ4X", "Toyota electric SUV"]),
        (("rogue",), ["Nissan Rogue", "Nissan Rogue SUV"]),
        (("prelude",), ["Honda Prelude", "Honda coupe"]),
        (("elantra",), ["Hyundai Elantra", "Hyundai sedan"]),
        (("mach-e",), ["Ford Mustang Mach-E", "Ford Mustang Mach E"]),
        (("forester",), ["Subaru Forester"]),
        (("bolt",), ["Chevrolet Bolt EV", "Chevy Bolt"]),
        (("equinox-ev",), ["Chevrolet Equinox", "Chevy Equinox SUV"]),
        (("ix3", "bmw-ix3"), ["BMW iX3", "BMW electric SUV"]),
        (("ev3",), ["Kia EV6", "Kia EV9"]),
        (("rivian",), ["Rivian R1S", "Rivian electric SUV"]),
        (("gasolina", "diesel"), ["gasoline fuel dispenser", "petrol pump forecourt", "gas pump nozzle"]),
        (("inund", "carfax"), ["flooded automobile", "car in flood", "flooded street car"]),
        (("land-cruiser",), ["Toyota Land Cruiser", "Toyota off-road"]),
        (("corolla",), ["Toyota RAV4", "Toyota C-HR", "Toyota crossover"]),
        (("lexus",), ["Lexus SUV", "Lexus car"]),
        (("honda-cr-v", "cr-v"), ["Honda CR-V", "Honda crossover"]),
        (("honda-civic", "civic"), ["Honda Civic", "Honda sedan"]),
        (("passport",), ["Honda SUV", "midsize SUV"]),
        (("sorento", "kia"), ["Kia Sorento", "Kia SUV"]),
        (("maverick",), ["Ford Ranger pickup", "modern pickup truck"]),
        (("ram-1500", "stellantis"), ["Ram pickup truck", "pickup truck"]),
        (("hyundai",), ["Hyundai automobile", "Hyundai dealership"]),
        (("electr", "cox-ev"), ["electric car charging", "electric vehicle"]),
        (("recall", "faros"), ["auto repair garage", "car mechanic workshop"]),
        (("arancel", "flete", "dispatch"), ["car carrier truck", "auto transport truck"]),
        (("equifax",), ["car dealership showroom", "auto loan dealership"]),
        (("kbb", "pronostico", "ventas-noviembre", "ventas-tercer", "gm-tercer"), ["new cars dealership", "row of new cars"]),
        (("openlane", "carmax", "car-mart", "usados"), ["used car dealership", "used cars for sale lot"]),
        (("copart", "acv", "rb-global", "iaa"), ["crushed cars junkyard", "damaged cars salvage yard", "automobile wrecking yard"]),
        (("manheim", "black-book", "indice-manheim"), ["Mannheim Auto Auction", "Mecum auction cars", "cars at auto auction"]),
    ]
    for claves, qs in reglas:
        if any(c in slug for c in claves):
            return qs
    return ["parked automobiles", "cars on a street"]


def alt_de(slug, titulo):
    if "gasolina" in slug or "diesel" in slug:
        base = "Estación de servicio"
    elif "inund" in slug or "carfax" in slug:
        base = "Auto alcanzado por una inundación"
    elif "recall" in slug or "faros" in slug:
        base = "Taller mecánico"
    elif "copart" in slug or "acv" in slug or "rb-global" in slug:
        base = "Patio de autos de salvamento"
    elif "manheim" in slug or "black-book" in slug:
        base = "Autos reunidos para una subasta"
    elif "electr" in slug or "cox-ev" in slug:
        base = "Auto eléctrico"
    elif any(m in slug for m in ("honda", "toyota", "kia", "lexus", "hyundai", "ford", "ram", "gm", "stellantis")):
        base = "Automóvil en la calle o en un concesionario"
    else:
        base = "Autos en un lote o en la calle"
    return f"{base}. Imagen de la nota: {titulo}"


def leer_notas():
    notas = []
    for ruta in sorted((RAIZ / "contenido").glob("*.md")):
        texto = ruta.read_text(encoding="utf-8")
        _, cab, _ = texto.split("---", 2)
        meta = {}
        for linea in cab.strip().splitlines():
            clave, _, valor = linea.partition(":")
            meta[clave.strip()] = valor.strip()
        notas.append(meta)
    return notas


def licencia_ok(nombre):
    n = (nombre or "").lower().replace("_", " ")
    if any(x in n for x in ("noncommercial", "non-commercial", " nc", "-nc", "noderiv", "-nd")):
        return False
    return any(x in n for x in ("public domain", "cc0", "cc by"))


def limpiar(texto):
    texto = re.sub(r"<[^>]+>", "", texto or "")
    texto = html.unescape(texto).replace("\xa0", " ")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto[:180] or "Autor no indicado"


def pedir(params):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return json.loads(resp.read().decode("utf-8"))


BLOQUEAR = (
    "munch", "geirnaert", "media stage", "bénin", "benin", "1969", "1963 meteor",
    "merkur", "painting", "oil on canvas", "seized goods", "grimsr",
    "crosstrek", "kia ray", "ray ev",
)


def titulo_bloqueado(titulo):
    bajo = titulo.lower()
    return any(x in bajo for x in BLOQUEAR)


def titulo_relevante(titulo):
    bajo = titulo.lower()
    claves = (
        "car", "auto", "truck", "vehicle", "honda", "toyota", "ford", "kia", "hyundai",
        "lexus", "pickup", "suv", "civic", "ranger", "rav", "gas", "petrol", "pump",
        "fuel", "junk", "wreck", "salvage", "dealer", "charging", "electric", "taxi",
        "cab", "mecum", "mannheim", "dodge", "chevrolet", "nissan", "bmw", "mercedes",
        "motor", "sedan", "wagon", "coupe", "subaru", "forester", "prelude",
        "rogue", "nissan", "rivian", "elantra", "camry", "rav4", "bolt",
        "equinox", "mustang", "hyundai", "chevrolet", "chevy",
    )
    return any(c in bajo for c in claves)


def candidatos(consulta):
    data = pedir({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrlimit": "20",
        "gsrsearch": f"filetype:bitmap {consulta}",
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": "1600",
    })
    paginas = (data.get("query") or {}).get("pages") or {}
    salida = []
    for pagina in paginas.values():
        info = (pagina.get("imageinfo") or [None])[0]
        if not info:
            continue
        meta = info.get("extmetadata") or {}
        licencia = (meta.get("LicenseShortName") or {}).get("value", "")
        if not licencia_ok(licencia):
            continue
        if info.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        if info.get("width", 0) < 1000:
            continue
        titulo = pagina.get("title", "")
        if not titulo_relevante(titulo):
            continue
        bajo = titulo.lower()
        if titulo_bloqueado(titulo) or any(x in bajo for x in ("logo", "icon", "flag", "map", "diagram", "chart", "graph", "coat", "signature", "scan", "screenshot", ".svg", "poster", "stamp", "painting")):
            continue
        url = info.get("thumburl") or info.get("url")
        if not url:
            continue
        salida.append({
            "titulo": titulo,
            "url": url,
            "pagina": info.get("descriptionurl") or ("https://commons.wikimedia.org/wiki/" + urllib.parse.quote(titulo.replace(" ", "_"))),
            "autor": limpiar((meta.get("Artist") or {}).get("value", "")),
            "licencia": limpiar(licencia),
            "licencia_url": (meta.get("LicenseUrl") or {}).get("value") or "https://commons.wikimedia.org/wiki/Commons:Copyright_tags",
            "ancho": info.get("width", 0),
            "alto": info.get("height", 0),
        })
    salida.sort(key=lambda c: c["ancho"] >= c["alto"], reverse=True)
    return salida


def a_webp(origen, destino):
    im = Image.open(origen).convert("RGB")
    # Recorte central 16:9 y ancho de 1200 px.
    objetivo = ANCHO / ALTO
    w, h = im.size
    if w / h > objetivo:
        nuevo = int(h * objetivo)
        x = (w - nuevo) // 2
        im = im.crop((x, 0, x + nuevo, h))
    else:
        nuevo = int(w / objetivo)
        y = (h - nuevo) // 2
        im = im.crop((0, y, w, y + nuevo))
    im = im.resize((ANCHO, ALTO), Image.Resampling.LANCZOS)
    for calidad in (76, 68, 60, 52, 44):
        im.save(destino, "WEBP", quality=calidad, method=6)
        if destino.stat().st_size <= 200 * 1024:
            return destino.stat().st_size
    return destino.stat().st_size


def descargar(url, destino_tmp):
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=60) as resp:
        destino_tmp.write_bytes(resp.read())


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    creditos = json.loads(CREDITOS.read_text(encoding="utf-8")) if CREDITOS.exists() else {}
    usados = {c.get("commons") for c in creditos.values()}
    notas = leer_notas()
    for nota in notas:
        slug = nota["slug"]
        destino = SALIDA / f"{slug}.webp"
        previo = creditos.get(slug, {}).get("commons", "")
        if slug in creditos and destino.exists() and destino.stat().st_size <= 200 * 1024 and not titulo_bloqueado(previo) and titulo_relevante(previo):
            print(f"  ya está  {slug}")
            continue
        creditos.pop(slug, None)
        elegido = None
        for consulta in consultas(slug):
            time.sleep(0.35)
            try:
                lista = candidatos(consulta)
            except Exception as exc:
                print(f"  error búsqueda {slug} ({consulta}): {exc}")
                time.sleep(2)
                continue
            for item in lista:
                if item["titulo"] in usados:
                    continue
                elegido = item
                break
            if elegido:
                break
        if not elegido:
            raise SystemExit(f"Sin foto libre para {slug}")
        tmp = SALIDA / f".{slug}.orig"
        descargar(elegido["url"], tmp)
        peso = a_webp(tmp, destino)
        tmp.unlink(missing_ok=True)
        if peso > 200 * 1024:
            raise SystemExit(f"{slug} pesa {peso} bytes")
        creditos[slug] = {
            "archivo": f"img/fotos/{slug}.webp",
            "alt": alt_de(slug, nota["titulo"]),
            "autor": elegido["autor"],
            "fuente": "Wikimedia Commons",
            "fuente_url": elegido["pagina"],
            "licencia": elegido["licencia"],
            "licencia_url": elegido["licencia_url"],
            "commons": elegido["titulo"],
        }
        usados.add(elegido["titulo"])
        CREDITOS.write_text(json.dumps(creditos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  {peso//1024:>3} KB  {slug}  <=  {elegido['titulo']}")
    faltan = [n["slug"] for n in notas if n["slug"] not in creditos]
    if faltan:
        raise SystemExit("Faltan fotos: " + ", ".join(faltan))
    print(f"Listo: {len(creditos)} fotos")


if __name__ == "__main__":
    main()
