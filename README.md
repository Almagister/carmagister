# Carmagister

Noticias y opinión del mercado de autos en Estados Unidos, en español. Sitio de Antonio Estaba y el equipo de Desnudando los Negocios.

HTML, CSS y un poco de JavaScript. No hay compilación: las páginas ya están generadas en el repositorio.

## Publicar en Render

Sitio estático. **Publicar la raíz del repositorio** (`.`).

| Ajuste | Valor |
| --- | --- |
| Tipo | Static Site |
| Directorio de publicación (`staticPublishPath`) | `.` |
| Comando de build | Ninguno. El `render.yaml` usa `true`, un no-op que exige la especificación de Blueprints y termina al instante. No instala dependencias ni genera archivos. |
| Dominio previsto | `carmagister.com` (se agrega después en el panel, cuando el DNS esté listo) |

`SKIP_INSTALL_DEPS=true` evita que Render busque un instalador. El HTML, las imágenes y el CSS que hay que servir ya están en git.

Hay un `render.yaml` en la raíz por si se crea el servicio con un Blueprint. Las vistas previas de pull request quedan en automático.

## Estructura

- `index.html` — portada
- `subastas.html`, `autos-nuevos.html`, `todas.html` — archivos
- `acerca.html` — qué es Carmagister
- `404.html` — página para direcciones que no existen
- `articulos/` — una página por nota
- `contenido/` — el texto de cada nota en Markdown (fuente de verdad; no se inventan cifras)
- `img/` — ilustraciones SVG generadas y el wordmark aprobado en `img/marca/`
- `css/estilos.css`, `js/config.js`, `js/main.js`
- `sitemap.xml`, `robots.txt`
- `herramientas/generar.py` — regenera el HTML a partir de `contenido/` y `js/config.js`
- `herramientas/og.py` — recompone `img/og-carmagister.png` con el wordmark aprobado (usa Pillow; no hace falta para publicar)

El favicon y el icono de Apple son la marca CM de `4E-perfil-CM`, copiada sin cambios a `favicon.svg` y `apple-touch-icon.png`. El encabezado usa el wordmark 4A con texto oscuro; el pie, el mismo wordmark con texto blanco.

## Cambiar la marca o las redes

Edite `js/config.js` y ejecute:

```bash
python3 herramientas/generar.py
```

## Agregar una nota

1. Copie un archivo de `contenido/` y cámbiele el nombre (`AAAA-MM-DD-tema.md`).
2. Edite el encabezado: `slug`, `titulo`, `categoria` (`subastas` o `autos-nuevos`), `fecha`, `resumen`, `dato`, `icono` (`martillo`, `grafica`, `gasolina`, `podio`, `auto`, `hoja`), `fuente_nombre`, `fuente_url` y, si hace falta, líneas `extra: Nombre|URL`. Ponga `destacado: si` en la nota principal y quítelo de la anterior.
3. Escriba el texto: párrafos separados por una línea en blanco, `## Subtítulo` y listas con `- `.
4. Si la nota necesita una foto nueva, ejecute `python3 herramientas/fotos.py`. Baja una imagen de Wikimedia Commons con licencia de uso comercial, la guarda en `img/fotos/` y anota el crédito en `img/creditos.json`.
5. Ejecute `python3 herramientas/generar.py` y suba los archivos generados.

Los indicadores de la barra superior se editan en la lista `INDICADORES` de `herramientas/generar.py`.

## Ver en local

```bash
python3 -m http.server 8765
```

Abrir http://127.0.0.1:8765/
