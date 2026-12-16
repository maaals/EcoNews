"""Piezas compartidas: configuración, direcciones web y descargas."""
from __future__ import annotations

import hashlib
import html
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import yaml

RAIZ = Path(__file__).resolve().parent.parent
AGENTE = "FeedReader/1.0"
MAX_BYTES = 60_000_000
PARAMETROS_RUIDO = re.compile(r"^(utm_|fbclid|gclid|ocid|cmpid|traffic_source|rss$)", re.I)


def config(nombre: str):
    with open(RAIZ / "config" / f"{nombre}.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def descargar(url: str, intentos: int = 3, espera: float = 2.0, timeout: int = 30, total: int = 90) -> bytes:
    """Descarga por http(s). Reintenta los fallos pasajeros, no los bloqueos.

    `timeout` es la espera máxima sin recibir nada; `total`, la duración máxima de cada intento.
    """
    if not url.startswith(("https://", "http://")):
        raise ValueError("dirección no admitida")
    error: Exception = RuntimeError("sin intentos")
    for n in range(intentos):
        try:
            peticion = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(peticion, timeout=timeout) as r:
                fin, datos = time.monotonic() + total, bytearray()
                while trozo := r.read1(262_144):
                    datos += trozo
                    if len(datos) > MAX_BYTES:
                        raise ValueError("respuesta demasiado grande")
                    if time.monotonic() > fin:
                        raise TimeoutError("descarga demasiado lenta")
            return bytes(datos)
        except urllib.error.HTTPError as e:
            if e.code < 500 and e.code != 429:
                raise
            error = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            error = e
        if n + 1 < intentos:
            time.sleep(espera * (2 ** n))
    raise error


def url_canonica(url: str) -> str:
    """Misma noticia, misma dirección: quita parámetros de seguimiento y la parte #."""
    p = urlsplit(url.strip())
    consulta = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not PARAMETROS_RUIDO.match(k)]
    ruta = p.path.rstrip("/") or "/"
    return urlunsplit(("https", p.netloc.lower().removeprefix("www."), ruta, urlencode(consulta), ""))


def huella(url: str, largo: int = 16) -> str:
    return hashlib.sha256(url_canonica(url).encode()).hexdigest()[:largo]


def dominio(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def limpiar(texto: str, maximo: int | None = None) -> str:
    """Texto plano en una línea, sin etiquetas HTML ni caracteres de control."""
    t = html.unescape(html.unescape(texto or ""))
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]{0,2000}>", " ", t)
    t = re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    if maximo and len(t) > maximo:
        t = t[:maximo].rsplit(" ", 1)[0] + "…"
    return t
