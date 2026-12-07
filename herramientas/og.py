#!/usr/bin/env python3
"""Compone la imagen Open Graph a partir del wordmark aprobado. No redibuja el logo."""
import pathlib
from PIL import Image, ImageDraw, ImageFont

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LOGO = RAIZ / "img/marca/carmagister-4A-franjas-gruesas-transparente-texto-blanco.png"
SALIDA = RAIZ / "img/og-carmagister.png"
ANCHO, ALTO = 1200, 630
FONDO = (14, 17, 22)
ROJO = (227, 38, 46)
CREMA = (245, 243, 238)


def main():
    marca = Image.open(LOGO).convert("RGBA")
    caja = marca.getbbox()
    if caja:
        marca = marca.crop(caja)
    ancho_logo = 860
    alto_logo = round(marca.height * ancho_logo / marca.width)
    marca = marca.resize((ancho_logo, alto_logo), Image.Resampling.LANCZOS)

    lienzo = Image.new("RGB", (ANCHO, ALTO), FONDO)
    dibujo = ImageDraw.Draw(lienzo)
    dibujo.rectangle((0, 0, ANCHO, 12), fill=ROJO)

    x = (ANCHO - ancho_logo) // 2
    y = 168
    lienzo.paste(marca, (x, y), marca)

    fuente = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", 32)
    fuente_chica = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 22)
    lema = "Noticias y opinión del mercado de autos en Estados Unidos"
    dominio = "carmagister.com"
    caja_lema = dibujo.textbbox((0, 0), lema, font=fuente)
    caja_dom = dibujo.textbbox((0, 0), dominio, font=fuente_chica)
    dibujo.text(((ANCHO - (caja_lema[2] - caja_lema[0])) / 2, y + alto_logo + 48), lema, font=fuente, fill=CREMA)
    dibujo.text(((ANCHO - (caja_dom[2] - caja_dom[0])) / 2, ALTO - 78), dominio, font=fuente_chica, fill=ROJO)

    SALIDA.parent.mkdir(exist_ok=True)
    lienzo.save(SALIDA, "PNG", optimize=True)
    print(f"OG {lienzo.size} -> {SALIDA}")


if __name__ == "__main__":
    main()
