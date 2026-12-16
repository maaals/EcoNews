# EcoNews

Una app privada que cada mañana cuenta en español las noticias económicas más importantes del mundo, con palabras sencillas. Se instala en el móvil desde el navegador y no tiene cuentas.

> **No es asesoramiento financiero.** Los textos los escribe una inteligencia artificial a partir de titulares y entradillas, y puede equivocarse. Cada noticia enlaza a sus fuentes.

## Cómo funciona

Cada madrugada, GitHub ejecuta estos pasos:

1. **Recoge** los titulares económicos del último día. La mayoría vienen de [GDELT](https://www.gdeltproject.org/), una base de datos abierta de noticias; el resto, de 28 feeds de organismos oficiales y medios con licencia abierta.
2. **Filtra**: un modelo barato (Haiku) puntúa cada titular y traduce los importantes.
3. **Agrupa** los titulares que hablan del mismo hecho y elige unas 30 noticias de todas las regiones.
4. **Redacta** cada noticia (Sonnet): hechos, por qué importa, cómo puede notarse en casa, palabras difíciles y, si hay base, sectores que podrían salir ganando o perdiendo. Son escenarios, nunca recomendaciones de compra o venta.
5. **Comprueba** sin IA que las cifras estén en las fuentes, que no se copien frases y que no haya consejos de inversión. Lo que no pasa se corrige o se quita.
6. **Cifra y publica**. Si algo falla, se queda la edición anterior y la app lo avisa.

Nunca se entra en los artículos: la IA solo ve titulares y, en los feeds abiertos, una entradilla recortada. Por eso los resúmenes son breves.

Horario (Madrid): primer intento a las 3:17 y segundo a las 4:47, que no repite ni gasta si el primero fue bien.

## Puesta en marcha

En la página del repositorio en GitHub:

1. **Settings → Secrets and variables → Actions**, crea dos secretos:
   - `ANTHROPIC_API_KEY`: la clave de la API de Claude.
   - `ECONEWS_FRASE`: la frase de acceso. Usa al menos seis palabras al azar (24 caracteres o más). No importan las mayúsculas, pero sí las tildes.
2. **Settings → Pages → Source**: elige *GitHub Actions*.
3. **Actions → Edición diaria → Run workflow**: con `comprobar` se prueba la recogida sin gastar; con `publicar` se genera la edición.

Ninguna clave debe escribirse en un archivo del proyecto.

### Instalar en el iPhone

Abre la dirección en Safari, pulsa **Compartir → Añadir a pantalla de inicio** y escribe la frase de acceso al abrir la app por primera vez.

### Noticias guardadas

Se quedan solo en cada dispositivo, con su nota. Desde «Guardadas» se puede hacer una copia en un archivo y recuperarla en otro móvil.

## Privacidad

El repositorio y la web son públicos, pero las ediciones están cifradas: sin la frase no se pueden leer. Cualquiera puede descargar los archivos cifrados e intentar adivinarla, así que debe ser larga y no repetirse en otros sitios.

Para cambiar la frase hay que borrar la rama `datos` y cambiar el secreto: se empieza un archivo nuevo. Quien hubiera copiado las ediciones antiguas podría seguir leyéndolas con la frase anterior.

## Cambiar las fuentes

- **Quitar un medio:** borra su línea en `config/medios.yaml` (GDELT) o en `config/fuentes.yaml` (feeds).
- **Añadir un medio de GDELT:** escribe su dominio y su nombre en la región que toque.
- **Añadir un feed:** copia una línea de `config/fuentes.yaml` y cambia sus datos. Antes, lee sus condiciones de uso.

Los medios de GDELT se eligieron con dos filtros: sus condiciones no prohibían este uso, si las habíamos leído, y su web no bloquea a la IA de Claude. **No es un permiso de cada medio.** Para repetir el segundo filtro:

```
python -m herramientas.revisar_medios
```

Antes de abrir la app a más personas hay que revisar las condiciones de todas las fuentes, mejor con un abogado. Más detalles en [docs/fuentes-compatibles.md](docs/fuentes-compatibles.md).

## Coste

Cada edición guarda lo que ha costado, y la app lo enseña al final de la página con la media y una estimación mensual. El proceso deja de llamar a la IA antes de superar 1,50 $ por ejecución (`config/ajustes.yaml`). El cálculo usa los precios de ese archivo: si cambian, actualízalos.

## Ejecutar en tu ordenador

Hace falta Python 3.14.

```
pip install -r requirements-dev.txt
python -m pytest
python -m proceso.edicion --prueba
python herramientas/montar_web.py salida/datos salida/web
python -m http.server 8765 --directory salida/web
```

El modo `--prueba` recoge noticias reales, pero no usa la IA ni gasta: los resúmenes son de relleno. Después abre <http://localhost:8765> y entra con `frase de prueba para econews`.

## Carpetas

| Carpeta | Contenido |
|---|---|
| `config/` | Medios, feeds, etiquetas y ajustes |
| `proceso/` | El programa que crea la edición; `prompts/` tiene las instrucciones para la IA |
| `app/` | La app del móvil |
| `herramientas/` | Montaje de la web, iconos y revisión de medios |
| `pruebas/` | Pruebas automáticas |
| `lector-rss/` | Lista de periódicos para un lector de RSS normal, sin IA |

La rama `datos` guarda las ediciones y la memoria del proceso, todo cifrado.
