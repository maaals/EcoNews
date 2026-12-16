"""Comprueba si los medios de config/medios.yaml siguen sin bloquear a la IA.

  python -m herramientas.revisar_medios

Solo lee robots.txt y tdmrep.json. No cambia nada: enseña qué medios habría que quitar.
"""
import sys
import urllib.error
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor

from proceso.comun import config, descargar

ROBOTS = ["ClaudeBot", "anthropic-ai", "Claude-Web", "Claude-User", "Claude-SearchBot"]
RESERVAS = ["ai-input=no", "ai-input: no", "use=reference", "text and data mining", "tdm-reserv", "tdm reserv",
            "artificial intelligence", "large language", "machine learning", "generative ai"]


def _leer(url: str) -> tuple[int, str]:
    try:
        return 200, descargar(url, intentos=1).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""


def evaluar(estado: int, robots: str, tdm: str) -> str:
    """Devuelve «ok» o el motivo para quitar el medio. Lo que no se puede leer no se acepta."""
    if estado != 404:
        if estado != 200 or "<html" in robots[:600].lower():
            return f"no se puede leer su robots.txt ({estado})"
        p = urllib.robotparser.RobotFileParser()
        p.parse(robots.splitlines())
        if malos := [b for b in ROBOTS if not p.can_fetch(b, "https://ejemplo.com/economia/noticia.html")]:
            return "bloquea " + ", ".join(malos)
        if reservas := [r for r in RESERVAS if r in robots.lower()]:
            return "reserva el uso con IA: " + ", ".join(reservas)
    if '"tdm-reservation"' in tdm and "1" in tdm.split("tdm-reservation")[1][:8]:
        return "reserva el uso con IA (tdmrep.json)"
    return "ok"


def revisar(dominio: str) -> tuple[str, str]:
    estado, robots = _leer(f"https://{dominio}/robots.txt")
    if estado == 0:
        estado, robots = _leer(f"https://www.{dominio}/robots.txt")
    _, tdm = _leer(f"https://{dominio}/.well-known/tdmrep.json")
    return dominio, evaluar(estado, robots, tdm)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dominios = [d for lista in config("medios").values() for d in lista]
    with ThreadPoolExecutor(8) as ex:
        malos = [(d, m) for d, m in ex.map(revisar, dominios) if m != "ok"]
    print(f"Revisados {len(dominios)} medios. Conviene quitar {len(malos)}:")
    for d, m in malos:
        print(f"  {d}: {m}")
