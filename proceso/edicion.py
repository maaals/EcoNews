"""Genera la edición del día.

  python -m proceso.edicion --prueba      sin IA ni gasto, en la carpeta salida/
  python -m proceso.edicion --datos RUTA  edición real (necesita ANTHROPIC_API_KEY y ECONEWS_FRASE)
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from . import redactar as r
from .almacen import Almacen, podar
from .comun import RAIZ, config
from .esquemas import VERSION, Edicion
from .ia import IA
from .recoger import recoger
from .simulador import responder

FRASE_PRUEBA = "frase de prueba para econews"


class SinEdicion(Exception):
    """No hay material suficiente: se conserva la edición anterior."""


def calcular_coste(gastado: float, costes: list[dict], fecha: str) -> tuple[dict, list[dict]]:
    """Media de las ediciones reales de los últimos 30 días. Suma si hoy se ejecutó más de una vez."""
    previos = {c["fecha"]: c["usd"] for c in costes}
    previos[fecha] = round(previos.get(fecha, 0) + gastado, 4)
    lista = [{"fecha": f, "usd": u} for f, u in sorted(previos.items())][-30:]
    media = sum(c["usd"] for c in lista) / len(lista)
    return {"usd": round(previos[fecha], 2), "media_diaria": round(media, 2), "dias_medidos": len(lista),
            "estimacion_mes": round(media * 30.4, 2)}, lista


def generar(ahora: datetime, almacen: Almacen, ia: IA, prueba: bool, entradas=None, info=None) -> dict:
    aj, etiquetas = config("ajustes"), config("etiquetas")
    fecha = ahora.astimezone(ZoneInfo(aj["zona_horaria"])).date()
    estado = almacen.estado()
    if entradas is None:
        entradas, info = recoger(ahora, aj, config("medios"), config("fuentes"), estado)
    if not entradas:
        raise SinEdicion("no se recogió ningún titular")

    avisos = []
    if info["gdelt"] < aj["recogida"]["min_archivos_gdelt"]:
        avisos.append("Hoy ha fallado parte de la recogida de prensa: pueden faltar noticias.")
    if info["caidas"]:
        avisos.append("No respondieron: " + ", ".join(info["caidas"]) + ".")

    anteriores = [f for f in almacen.indice()["ediciones"] if f < fecha.isoformat()]
    previa = almacen.edicion(max(anteriores)) if anteriores else None
    ayer = [n["titular"] for n in previa["noticias"]] if previa else []

    candidatas = r.filtrar(ia, entradas, aj["filtrado"])
    if not candidatas:
        raise SinEdicion("ningún titular superó el filtro")
    grupos = r.agrupar(ia, candidatas, ayer, aj["edicion"]["max_noticias"])
    noticias, perdidas = r.redactar(ia, grupos, fecha.isoformat(), list(etiquetas["temas"]),
                                     list(etiquetas["sectores"]))
    if len(noticias) < aj["edicion"]["min_noticias"]:
        raise SinEdicion(f"solo se pudieron redactar {len(noticias)} noticias")
    completa = perdidas <= len(grupos) * 0.2
    if not completa:
        avisos.append("Edición incompleta: hoy no se pudieron redactar todas las noticias.")
    portada = r.portada(ia, noticias, aj["edicion"]["cinco_minutos"])

    resumen = ia.resumen()
    coste, costes = calcular_coste(resumen["usd"], estado["costes"], fecha.isoformat())
    edicion = Edicion.model_validate({
        "version_esquema": VERSION, "fecha": fecha.isoformat(), "generada": ahora.isoformat(), "prueba": prueba,
        "completa": completa, "avisos": avisos, "portada": {"texto": portada["texto"]},
        "cinco_minutos": portada["cinco_minutos"], "noticias": noticias, "titulares_leidos": len(entradas),
        "medios_leidos": len({e["medio"] for e in entradas}), "coste": coste,
    }).model_dump(mode="json")

    # Solo cuenta como usado lo que de verdad se publica.
    hoy = fecha.isoformat()
    usadas = estado["usadas"] | {e["clave"]: hoy for g in grupos for e in g["entradas"]}
    vistas = estado["vistas_sin_fecha"] | {m: hoy for m in info["marcas"]}
    almacen.publicar(edicion, {"usadas": podar(usadas, fecha, 10), "vistas_sin_fecha": podar(vistas, fecha, 60),
                               "costes": costes})
    for paso, u in resumen["pasos"].items():
        print(f"  {paso}: {u['peticiones']} peticiones, {u['entrada']} + {u['salida']} tokens, {u['usd']:.3f} $")
    print(f"Edición {hoy} lista: {len(noticias)} noticias, {resumen['usd']:.2f} $")
    return edicion


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description="Genera la edición diaria de EcoNews")
    p.add_argument("--datos", type=Path, default=RAIZ / "salida" / "datos")
    p.add_argument("--prueba", action="store_true", help="sin IA ni gasto")
    p.add_argument("--forzar", action="store_true", help="repite la edición aunque ya exista la de hoy")
    a = p.parse_args()

    aj, ahora = config("ajustes"), datetime.now(timezone.utc)
    frase = FRASE_PRUEBA if a.prueba else os.environ.get("ECONEWS_FRASE", "")
    if not a.prueba and not (frase and os.environ.get("ANTHROPIC_API_KEY")):
        print("Faltan los secretos ANTHROPIC_API_KEY o ECONEWS_FRASE.")
        return 2
    almacen = Almacen(a.datos, frase)
    hoy = ahora.astimezone(ZoneInfo(aj["zona_horaria"])).date().isoformat()
    if hoy in almacen.indice()["ediciones"] and not a.forzar:
        print("La edición de hoy ya existe: no hay nada que hacer.")
        return 0
    ia = IA(aj["modelos"], aj["precios"], aj["tope_por_edicion_usd"], responder if a.prueba else None)
    try:
        generar(ahora, almacen, ia, a.prueba)
    except SinEdicion as e:
        print(f"No se publica edición: {e}. Se conserva la anterior. Gastado: {ia.gastado:.2f} $")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
