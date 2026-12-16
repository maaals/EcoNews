"""Pasos 2 a 5: filtrar, agrupar, redactar y hacer la portada."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from . import comprobar
from .comun import RAIZ, huella
from .ia import IA, RespuestaInvalida, TopeAlcanzado

REGIONES = ["global", "europa", "norteamerica", "latinoamerica", "asia", "africa", "oceania"]


def _sistema(nombre: str) -> str:
    carpeta = RAIZ / "proceso" / "prompts"
    return (carpeta / "comun.txt").read_text("utf-8") + "\n" + (carpeta / f"{nombre}.txt").read_text("utf-8")


def _objeto(**campos) -> dict:
    return {"type": "object", "properties": campos, "required": list(campos), "additionalProperties": False}


def _lista(de: dict) -> dict:
    return {"type": "array", "items": de}


TEXTO, ENTERO = {"type": "string"}, {"type": "integer"}
ESQ_FILTRAR = _objeto(elegidos=_lista(_objeto(n=ENTERO, puntos=ENTERO, es=TEXTO)))
ESQ_AGRUPAR = _objeto(grupos=_lista(_objeto(
    numeros=_lista(ENTERO), region={"type": "string", "enum": REGIONES}, importancia=ENTERO)))
ESQ_PORTADA = _objeto(texto=TEXTO, cinco_minutos=_lista(TEXTO))


def esquema_noticia(temas: list[str], sectores: list[str]) -> dict:
    return _objeto(
        coherente={"type": "boolean"}, usadas=_lista(ENTERO), titular=TEXTO, hechos=TEXTO,
        por_que_importa=TEXTO, te_afecta=TEXTO,
        terminos=_lista(_objeto(termino=TEXTO, explicacion=TEXTO)),
        enfoques=_lista(_objeto(region={"type": "string", "enum": REGIONES}, texto=TEXTO)),
        sectores=_lista(_objeto(
            sector={"type": "string", "enum": sectores},
            direccion={"type": "string", "enum": ["favorecido", "perjudicado"]}, por_que=TEXTO, que_puede_fallar=TEXTO,
            confianza={"type": "string", "enum": ["baja", "media", "alta"]})),
        temas=_lista({"type": "string", "enum": temas}), paises=_lista(TEXTO))


def filtrar(ia: IA, entradas: list[dict], aj: dict) -> list[dict]:
    """Haiku puntúa y traduce por tandas. Una tanda fallida no detiene el resto."""
    sistema, tam = _sistema("filtrar"), aj["por_peticion"]
    tandas = [entradas[i:i + tam] for i in range(0, len(entradas), tam)]

    def tarea(tanda):
        datos = {"titulares": [{"n": i, "t": e["titular"]} | ({"e": e["entradilla"][:200]} if e["entradilla"] else {})
                               for i, e in enumerate(tanda)]}
        try:
            r = ia.pedir("filtrar", "filtrar", sistema, datos, ESQ_FILTRAR, 12000)
        except TopeAlcanzado:
            return None
        except Exception as e:
            print(f"  tanda sin filtrar: {type(e).__name__}")
            return None
        salida, vistos = [], set()
        for x in r["elegidos"]:
            if 0 <= x["n"] < len(tanda) and x["n"] not in vistos and x["puntos"] >= aj["puntos_minimos"]:
                vistos.add(x["n"])
                salida.append({**tanda[x["n"]], "puntos": min(x["puntos"], 10), "es": x["es"].strip()})
        return salida

    with ThreadPoolExecutor(6) as ex:
        resultados = list(ex.map(tarea, tandas))
    fallidas = sum(r is None for r in resultados)
    if tandas and fallidas > len(tandas) / 2:
        raise RespuestaInvalida(f"fallaron {fallidas} de {len(tandas)} tandas al filtrar")
    buenas = [e for r in resultados if r for e in r]
    # A igualdad de puntos, antes las fuentes oficiales y con entradilla: se explican mejor.
    buenas.sort(key=lambda e: (-e["puntos"], not e["oficial"], not e["entradilla"], -e["peso"]))
    print(f"Filtrado: {len(buenas)} con {aj['puntos_minimos']} puntos o más")
    return _repartir(buenas, aj["max_candidatas"])


def _repartir(buenas: list[dict], maximo: int) -> list[dict]:
    """Reserva sitio para cada región antes de llenar con las mejores."""
    elegidas, claves, minimo = [], set(), maximo // 10
    for region in REGIONES:
        for e in [e for e in buenas if e["region"] == region][:minimo]:
            elegidas.append(e)
            claves.add(e["clave"])
    elegidas += [e for e in buenas if e["clave"] not in claves][:max(0, maximo - len(elegidas))]
    return sorted(elegidas, key=lambda e: -e["puntos"])


def agrupar(ia: IA, candidatas: list[dict], ayer: list[str], maximo: int) -> list[dict]:
    datos = {"maximo": maximo, "ayer": ayer[:60], "titulares": [
        {"n": i, "p": e["puntos"], "medio": e["medio"], "region": e["region"], "t": e["es"]}
        for i, e in enumerate(candidatas)]}
    r = ia.pedir("agrupar", "redactar", _sistema("agrupar"), datos, ESQ_AGRUPAR, 16000, "medium")
    grupos, usados = [], set()
    for g in sorted(r["grupos"], key=lambda g: -g["importancia"]):
        numeros = []
        for n in g["numeros"]:
            if 0 <= n < len(candidatas) and n not in usados:
                usados.add(n)
                numeros.append(n)
        if numeros:
            grupos.append({"region": g["region"], "importancia": max(1, min(100, g["importancia"])),
                           "entradas": [candidatas[n] for n in numeros[:12]]})
    print(f"Agrupado: {len(grupos)} noticias")
    return grupos[:maximo]


def redactar_una(ia: IA, grupo: dict, fecha: str, temas: list[str], sectores: list[str]) -> dict | None:
    """Redacta una noticia y la revisa. Si falla un control, se pide una corrección; si persiste, se recorta."""
    entradas = grupo["entradas"]
    datos = {"fuentes": [{"n": i, "medio": e["medio"], "region": e["region"], "idioma": e["idioma"],
                          "titular": e["titular"], "traduccion": e["es"], "entradilla": e["entradilla"]}
                         for i, e in enumerate(entradas)]}
    sistema, esquema = _sistema("redactar"), esquema_noticia(temas, sectores)
    r = ia.pedir("redactar", "redactar", sistema, datos, esquema, 6000)
    usadas = [entradas[n] for n in dict.fromkeys(r["usadas"]) if 0 <= n < len(entradas)] or entradas[:1]
    problemas = comprobar.revisar(r, usadas)
    if problemas:
        datos["borrador"] = r
        datos["corrige"] = problemas
        try:
            r = ia.pedir("corregir", "redactar", sistema, datos, esquema, 6000)
            usadas = [entradas[n] for n in dict.fromkeys(r["usadas"]) if 0 <= n < len(entradas)] or entradas[:1]
        except (TopeAlcanzado, RespuestaInvalida):
            pass
        r = comprobar.recortar(r, usadas)
    if not r["titular"]:
        r["titular"] = usadas[0]["es"]
    return montar(r, grupo, usadas, fecha)


def montar(r: dict, grupo: dict, usadas: list[dict], fecha: str) -> dict:
    """Une el texto de la IA con los datos que pone el programa: enlaces, fechas y recuentos."""
    solo_titular = len({e["medio"] for e in usadas}) == 1 and not any(e["entradilla"] for e in usadas)
    regiones = {e["region"] for e in usadas}
    # La confianza la limita el programa: con un solo medio no puede pasar de baja.
    sectores = [s | {"confianza": "baja"} if len({e["medio"] for e in usadas}) == 1 else s for s in r["sectores"]]
    paises = [p.upper() for p in r["paises"] if len(p) == 2 and p.isalpha()]
    return {
        "id": f"{fecha.replace('-', '')}-{huella(usadas[0]['url'], 8)}",
        "region": grupo["region"], "importancia": grupo["importancia"],
        "titular": r["titular"].strip(), "hechos": r["hechos"].strip() or None, "solo_titular": solo_titular,
        "fuentes": [{"medio": e["medio"], "region": e["region"], "idioma": e["idioma"], "autor": e.get("autor"),
                     "titular_original": e["titular"], "url": e["url"], "publicada": e["publicada"],
                     "fecha_estimada": e["fecha_estimada"], "oficial": e["oficial"],
                     "licencia": e["licencia"], "nota": e["nota"]} for e in usadas],
        "cobertura": {"medios": len({e["medio"] for e in usadas}), "regiones": len(regiones)},
        "enfoques": [x for x in r["enfoques"] if x["region"] in regiones and x["texto"].strip()]
        if len(regiones) > 1 else [],
        "temas": list(dict.fromkeys(r["temas"]))[:3], "paises": list(dict.fromkeys(paises))[:4],
        "interpretacion": {"por_que_importa": r["por_que_importa"].strip() or None,
                           "te_afecta": r["te_afecta"].strip() or None,
                           "sectores": list({s["sector"]: s for s in reversed(sectores)}.values())[::-1][:2]},
        "terminos": [t for t in r["terminos"] if t["termino"].strip() and t["explicacion"].strip()][:3],
    }


def redactar(ia: IA, grupos: list[dict], fecha: str, temas: list[str],
             sectores: list[str]) -> tuple[list[dict], int]:
    """Devuelve las noticias y cuántas no se pudieron redactar."""
    def tarea(g):
        try:
            return redactar_una(ia, g, fecha, temas, sectores)
        except Exception as e:
            print(f"  noticia sin redactar: {type(e).__name__}")
            return None

    # El primer grupo es el más importante: si se llega al tope, se quedan fuera los últimos.
    with ThreadPoolExecutor(5) as ex:
        resultado = list(ex.map(tarea, grupos))
    noticias, ids = [], set()
    for n in resultado:
        if n and n["id"] not in ids:
            ids.add(n["id"])
            noticias.append(n)
    print(f"Redactado: {len(noticias)} de {len(grupos)}")
    return noticias, sum(n is None for n in resultado)


def portada(ia: IA, noticias: list[dict], cuantas: int) -> dict:
    """Si la portada falla o no pasa los controles, se monta una sencilla con los titulares."""
    ids = [n["id"] for n in noticias]
    datos = {"cuantas": cuantas, "noticias": [
        {"id": n["id"], "region": n["region"], "importancia": n["importancia"], "medios": n["cobertura"]["medios"],
         "titular": n["titular"], "hechos": n["hechos"]} for n in noticias]}
    origen = "\n".join(f"{n['titular']}\n{n['hechos'] or ''}" for n in noticias)
    texto, elegidas = "", []
    try:
        r = ia.pedir("portada", "redactar", _sistema("portada"), datos, ESQ_PORTADA, 5000, "medium")
        elegidas = [i for i in dict.fromkeys(r["cinco_minutos"]) if i in ids]
        texto = comprobar.recortar_texto(r["texto"], origen)
    except Exception as e:
        print(f"  portada sencilla: {type(e).__name__}")
    if len(texto) < 80:
        texto = "Hoy destacan estas noticias: " + "; ".join(n["titular"].rstrip(".") for n in noticias[:3]) + "."
    elegidas += [i for i in ids if i not in elegidas]
    return {"texto": texto, "cinco_minutos": elegidas[:cuantas]}
