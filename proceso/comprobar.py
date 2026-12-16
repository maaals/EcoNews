"""Controles sin IA: cifras que no están en las fuentes, texto copiado y consejos de inversión."""
from __future__ import annotations

import re
import unicodedata

NUMERO = re.compile(r"\d+(?:[.,  ' ]\d{3})*(?:[.,]\d+)?")
CONSEJO = re.compile(
    r"\b(te |le |les |os )?(recomendamos|recomiendo|aconsejamos|aconsejo)\b"
    r"|\b(deber[ií]as|conviene|conviene que|es (un )?buen momento (de|para)|es hora de|aprovecha para)\s+"
    r"(\w+\s+)?(comprar|compres|vender|vendas|invertir|inviertas|contratar|contrates|ahorrar en)\b"
    r"|\b(es|ser[ií]a) una buena inversi[oó]n\b|\b(oportunidad|ocasi[oó]n|momento) (de|para) (compra|comprar|venta|vender|inversi[oó]n|invertir)\b|\b(compra|vende|invierte) (ya|ahora|acciones|bonos|oro|d[oó]lares)\b",
    re.I)
PALABRAS_SEGUIDAS = 9
NUMEROS_LETRA = {
    "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "once": 11, "doce": 12, "eleven": 11, "twelve": 12,
}


def _valores(s: str) -> set[float]:
    """Lecturas posibles de una cifra: 1.500 puede ser mil quinientos o uno y medio."""
    s = re.sub(r"[  ' ]", "", s)
    salida = set()
    for miles, decimal in ((".", ","), (",", ".")):
        if re.fullmatch(rf"\d{{1,3}}(\{miles}\d{{3}})+(\{decimal}\d+)?|\d+(\{decimal}\d+)?", s):
            salida.add(float(s.replace(miles, "").replace(decimal, ".")))
    return salida or {float(re.sub(r"\D", "", s) or 0)}


def cifras(texto: str) -> list[tuple[str, set[float]]]:
    texto = unicodedata.normalize("NFKC", texto)
    return [(m.group(), _valores(m.group())) for m in NUMERO.finditer(texto)]


def cifras_inventadas(texto: str, origen: str) -> list[str]:
    """Cifras del texto que no aparecen en las fuentes, admitiendo cambios de escala (1,5 billion = 1.500 millones)."""
    conocidas = {v for _, vs in cifras(origen) for v in vs}
    conocidas |= {float(v) for p, v in NUMEROS_LETRA.items() if re.search(rf"\b{p}\b", origen, re.I)}
    escalas = (1, 10, 100, 1e3, 1e4, 1e5, 1e6, 1e8, 1e9, 1e12)
    admitidas = {round(v * e, 6) for v in conocidas for e in escalas} | {round(v / e, 6) for v in conocidas for e in escalas}
    return [s for s, vs in cifras(texto) if not any(round(v, 6) in admitidas for v in vs)]


def _palabras(t: str) -> list[str]:
    t = unicodedata.normalize("NFKD", t.lower())
    return re.findall(r"\w+", "".join(c for c in t if not unicodedata.combining(c)))


def copiado(texto: str, origen: str, n: int = PALABRAS_SEGUIDAS) -> bool:
    a, b = _palabras(texto), _palabras(origen)
    trozos = {tuple(b[i:i + n]) for i in range(len(b) - n + 1)}
    return any(tuple(a[i:i + n]) in trozos for i in range(len(a) - n + 1))


def _origen(entradas: list[dict]) -> str:
    return "\n".join(f"{e['titular']}\n{e['es']}\n{e['entradilla']}" for e in entradas)


def _originales(entradas: list[dict]) -> list[str]:
    return [t for e in entradas for t in (e["titular"], e["entradilla"]) if t]


def _sector_malo(s: dict, origen: str) -> bool:
    texto = f"{s['por_que']}\n{s['que_puede_fallar']}"
    return not (s["por_que"].strip() and s["que_puede_fallar"].strip()) \
        or bool(cifras_inventadas(texto, origen)) or bool(CONSEJO.search(texto))


def revisar(r: dict, entradas: list[dict]) -> list[str]:
    origen, problemas = _origen(entradas), []
    for campo in ("titular", "hechos", "por_que_importa", "te_afecta"):
        if malas := cifras_inventadas(r[campo], origen):
            problemas.append(f"En «{campo}» hay cifras que no están en las fuentes: {', '.join(malas)}. Quítalas.")
        if CONSEJO.search(r[campo]):
            problemas.append(f"«{campo}» parece un consejo de inversión. Reescríbelo como información.")
    for x in r["enfoques"]:
        if cifras_inventadas(x["texto"], origen):
            problemas.append("En «enfoques» hay cifras que no están en las fuentes. Quítalas.")
            break
    for s in r["sectores"]:
        if _sector_malo(s, origen):
            problemas.append("En «sectores» hay cifras que no están en las fuentes o un consejo de inversión. Reescríbelo "
                             "como un escenario, sin cifras nuevas.")
            break
    if any(copiado(r[c], o) for c in ("titular", "hechos") for o in _originales(entradas)):
        problemas.append("El texto copia una parte del original. Escríbelo con palabras distintas.")
    return problemas


def frases(texto: str) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?…])\s+(?=[«\"¿¡(]?[A-ZÁÉÍÓÚÑ\d])", texto.strip()) if f]


def recortar_texto(texto: str, origen: str, originales: list[str] = ()) -> str:
    """Quita las frases que no pasan los controles."""
    return " ".join(f for f in frases(texto) if not cifras_inventadas(f, origen) and not CONSEJO.search(f)
                    and not any(copiado(f, o) for o in originales))


def recortar(r: dict, entradas: list[dict]) -> dict:
    origen, originales = _origen(entradas), _originales(entradas)
    r = dict(r)
    for campo in ("titular", "hechos"):
        r[campo] = recortar_texto(r[campo], origen, originales)
    for campo in ("por_que_importa", "te_afecta"):
        r[campo] = recortar_texto(r[campo], origen)
    r["sectores"] = [s for s in r["sectores"] if not _sector_malo(s, origen)]
    r["enfoques"] = [x for x in r["enfoques"] if not cifras_inventadas(x["texto"], origen)]
    return r
