"""Paso 1: reúne titulares de GDELT y de los feeds abiertos. No usa IA."""
from __future__ import annotations

import calendar
import io
import re
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin

import feedparser

from .comun import descargar, dominio, huella, limpiar

# La misma copia pública de GDELT, por conexión segura.
GDELT = "https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/{}.{}"
SUFIJOS = ("gkg.csv.zip", "translation.gkg.csv.zip")
TEMAS_ECONOMIA = re.compile(r"^(ECON_|EPU_ECONOMY$|WB_\d+_(MACRO|MONETARY|TRADE_POLICY|INFLATION))")
TEMAS_FUERTES = re.compile(
    r"^(ECON_(CENTRALBANK|INTEREST_RATES|INFLATION|STOCKMARKET|OILPRICE|DEBT|TAXATION|FREETRADE|"
    r"CURRENCY_EXCHANGE_RATE|HOUSING_PRICES|IPO|BUDGET_DEFICIT|BANKRUPTCY|SUBSIDIES)|WB_444_|WB_775_)"
)
MAX_DESCOMPRIMIDO = 400_000_000
MINUTOS_GDELT = 15  # pasado este tiempo, se sigue con lo que haya


def puntos_tema(temas: set[str]) -> int:
    return sum(3 if TEMAS_FUERTES.match(t) else 1 for t in temas if TEMAS_ECONOMIA.match(t))


def _fecha_gdelt(s: str) -> datetime | None:
    try:
        return datetime.strptime(s, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def medio_de(url: str, medios: dict[str, tuple[str, str, str]]) -> tuple[str, str, str] | None:
    """Busca el medio por dominio exacto o superior (pro.rp.pl -> rp.pl)."""
    partes = dominio(url).split(".")
    for i in range(len(partes) - 1):
        if m := medios.get(".".join(partes[i:])):
            return m
    return None


def leer_gkg(datos: bytes, medios: dict) -> list[dict]:
    """Extrae de un archivo de GDELT los titulares económicos de los medios aceptados."""
    salida = []
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        info = z.infolist()[0]
        if info.file_size > MAX_DESCOMPRIMIDO:
            raise ValueError("archivo de GDELT demasiado grande")
        texto = z.read(info).decode("utf-8", "replace")
    for linea in texto.split("\n"):
        c = linea.split("\t")
        if len(c) < 27 or not c[4].startswith(("http://", "https://")):
            continue
        medio = medio_de(c[4], medios)
        if not medio:
            continue
        puntos = puntos_tema({t for t in c[7].split(";") if t})
        if puntos < 2:
            continue
        t = re.search(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", c[26], re.S)
        titular = limpiar(t.group(1), 300) if t else ""
        if len(titular) < 12:
            continue
        idioma = re.search(r"srclc:(\w+)", c[25])
        visto = _fecha_gdelt(c[1])
        p = re.search(r"<PAGE_PRECISEPUBTIMESTAMP>(\d{14})", c[26])
        publicada = _fecha_gdelt(p.group(1)) if p else None
        if publicada and visto and publicada > visto:
            publicada = None
        id_medio, nombre, region = medio
        salida.append({
            "clave": huella(c[4]), "titular": titular, "entradilla": "", "url": c[4],
            "fuente": id_medio, "medio": nombre, "region": region,
            "idioma": idioma.group(1) if idioma else "eng",
            "publicada": (publicada or visto).isoformat() if (publicada or visto) else None,
            "fecha_estimada": publicada is None, "oficial": False, "licencia": None, "nota": None,
            "autor": None, "origen": "gdelt", "peso": puntos,
        })
    return salida


def recoger_gdelt(ahora: datetime, horas: int, medios_yaml: dict) -> tuple[list[dict], float]:
    """Devuelve los titulares y la parte de archivos que se pudo descargar (0 a 1)."""
    medios = {d: (d, nombre, region) for region, lista in medios_yaml.items() for d, nombre in lista.items()}
    fin = ahora.astimezone(timezone.utc) - timedelta(minutes=30)  # GDELT tarda en publicar
    fin = fin.replace(minute=fin.minute // 15 * 15, second=0, microsecond=0)
    trabajos = [GDELT.format((fin - timedelta(minutes=15 * i)).strftime("%Y%m%d%H%M%S"), s)
                for i in range(horas * 4) for s in SUFIJOS]

    tope = time.monotonic() + MINUTOS_GDELT * 60

    def tarea(url):
        if time.monotonic() > tope:
            return "SinTiempo"
        try:
            return leer_gkg(descargar(url, intentos=2), medios)
        except Exception as e:  # un archivo caído no debe parar la edición
            return type(e).__name__

    entradas, bien, limite = [], 0, ahora - timedelta(hours=horas + 24)
    with ThreadPoolExecutor(6) as ex:
        for i, r in enumerate(ex.map(tarea, trabajos), 1):
            if i % 50 == 0:
                print(f"  GDELT: {i} de {len(trabajos)} archivos", flush=True)
            if isinstance(r, list):
                bien += 1
                entradas += [e for e in r if not e["publicada"] or datetime.fromisoformat(e["publicada"]) >= limite]
    return entradas, bien / len(trabajos)


def leer_feed(fuente: dict, datos: bytes, ahora: datetime, horas: int, vistas: dict,
              maximo: int) -> tuple[list[dict], list[str]]:
    """Entradas nuevas de un feed. Las que no llevan fecha solo cuentan si no se habían visto antes."""
    d = feedparser.parse(datos)
    if d.bozo and not d.entries:
        raise ValueError("el feed no se entiende")
    salida, sin_fecha = [], []
    primera_vez = not any(k.startswith(fuente["id"] + ":") for k in vistas)
    for e in d.entries:
        url = urljoin(fuente["url"], e.get("link", ""))
        titular = limpiar(e.get("title", ""), 300)
        if not url.startswith(("http://", "https://")) or not titular:
            continue
        if (p := fuente.get("incluir_url")) and not re.search(p, url):
            continue
        if (p := fuente.get("excluir_url")) and re.search(p, url):
            continue
        autor = limpiar(" ".join([e.get("author", "")] + [a.get("name", "") for a in e.get("authors", [])[1:]]), 120)
        if (p := fuente.get("excluir_autor")) and re.search(p, autor, re.I):
            continue
        momento = e.get("published_parsed") or e.get("updated_parsed")
        if momento:
            fecha = datetime.fromtimestamp(calendar.timegm(momento), timezone.utc)
            if not ahora - timedelta(hours=horas) <= fecha <= ahora + timedelta(hours=2):
                continue
        else:
            marca = f"{fuente['id']}:{huella(url)}"
            sin_fecha.append(marca)
            if primera_vez or marca in vistas:
                continue
            fecha = ahora
        salida.append({
            "clave": huella(url), "titular": titular,
            "entradilla": "" if fuente.get("solo_titular") else limpiar(e.get("summary", ""), maximo),
            "url": url, "fuente": fuente["id"], "medio": fuente["medio"], "region": fuente["region"],
            "idioma": fuente["idioma"], "publicada": fecha.isoformat(), "fecha_estimada": not momento,
            "oficial": bool(fuente.get("oficial")), "licencia": fuente["licencia"], "nota": fuente.get("nota"),
            "autor": autor or None, "origen": "feed", "peso": 8,
        })
    return salida, sin_fecha


def recoger_feeds(ahora: datetime, aj: dict, fuentes: list[dict],
                  vistas: dict) -> tuple[list[dict], list[str], list[str]]:
    def tarea(f):
        try:
            return f, leer_feed(f, descargar(f["url"]), ahora, aj["horas_feeds"], vistas, aj["caracteres_entradilla"])
        except Exception as e:
            return f, type(e).__name__

    entradas, marcas, caidas = [], [], []
    with ThreadPoolExecutor(6) as ex:
        for f, r in ex.map(tarea, fuentes):
            if isinstance(r, str):
                caidas.append(f["medio"])
                print(f"  feed caído: {f['id']} ({r})")
            else:
                entradas += r[0]
                marcas += r[1]
    return entradas, marcas, sorted(set(caidas))


def depurar(entradas: list[dict], usadas: dict, max_medio: int, max_total: int) -> list[dict]:
    """Quita repetidas y ya publicadas, y limita cuánto aporta cada medio."""
    vistos_url, vistos_titulo, por_medio = set(), set(), defaultdict(list)
    for e in sorted(entradas, key=lambda e: (e["origen"] != "feed", -e["peso"])):
        titulo = (e["medio"], re.sub(r"\W+", "", e["titular"].lower())[:80])
        if e["clave"] in usadas or e["clave"] in vistos_url or titulo in vistos_titulo:
            continue
        vistos_url.add(e["clave"])
        vistos_titulo.add(titulo)
        por_medio[e["fuente"]].append(e)
    # Por turnos: primero la mejor de cada medio, luego la segunda… así el recorte es justo.
    turnos = [(i, -e["peso"], e) for lista in por_medio.values() for i, e in enumerate(lista[:max_medio])]
    return [e for _, _, e in sorted(turnos, key=lambda t: t[:2])][:max_total]


def recoger(ahora: datetime, ajustes: dict, medios: dict, fuentes: list[dict], estado: dict) -> tuple[list[dict], dict]:
    aj = ajustes["recogida"]
    inicio = time.monotonic()
    feeds, marcas, caidas = recoger_feeds(ahora, aj, fuentes, estado["vistas_sin_fecha"])
    print(f"Feeds leídos en {time.monotonic() - inicio:.0f} s", flush=True)
    gdelt, parte = recoger_gdelt(ahora, aj["horas_gdelt"], medios)
    entradas = depurar(feeds + gdelt, estado["usadas"], aj["max_por_medio"], aj["max_total"])
    print(f"Recogida: {len(feeds)} de feeds, {len(gdelt)} de GDELT ({parte:.0%} de archivos), "
          f"{len(entradas)} tras depurar")
    return entradas, {"caidas": caidas, "gdelt": parte, "marcas": marcas}
