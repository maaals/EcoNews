"""Respuestas de mentira con la forma de las reales, para probar sin gastar."""
from __future__ import annotations


def responder(paso: str, datos: dict) -> dict:
    if paso == "filtrar":
        return {"elegidos": [{"n": t["n"], "puntos": 5 + t["n"] % 5, "es": t["t"]}
                             for t in datos["titulares"] if t["n"] % 3 == 0]}
    if paso == "agrupar":
        grupos, por_region = [], {}
        for t in datos["titulares"]:
            por_region.setdefault(t["region"], []).append(t["n"])
        while len(grupos) < datos["maximo"] and any(por_region.values()):
            for region, numeros in por_region.items():
                if numeros and len(grupos) < datos["maximo"]:
                    trozo, por_region[region] = numeros[:2], numeros[2:]
                    grupos.append({"numeros": trozo, "region": region, "importancia": max(1, 95 - 2 * len(grupos))})
        return {"grupos": grupos}
    if paso in ("redactar", "corregir"):
        f = datos["fuentes"]
        return {"coherente": True, "usadas": [x["n"] for x in f], "titular": f"[Prueba] Noticia de {f[0]['medio']}",
                "hechos": "Texto de prueba: aquí irá el resumen de los hechos, escrito con palabras sencillas. "
                          "Esta edición no la ha redactado la IA.",
                "por_que_importa": "Texto de prueba: aquí irá la relación con el resto de la economía.",
                "te_afecta": "Texto de prueba: aquí irá cómo podría notarlo una familia en España.",
                "terminos": [{"termino": "tipos de interés", "explicacion": "Lo que cuesta pedir dinero prestado."}],
                "enfoques": [], "sectores": [
                    {"sector": "banca", "direccion": "favorecido", "por_que": "Texto de prueba: aquí irá el mecanismo.",
                     "que_puede_fallar": "Texto de prueba: aquí irá lo que podría torcerlo.", "confianza": "media"}]
                if f[0]["n"] == 0 and len(f[0]["titular"]) % 4 == 0 else [], "temas": ["mercados"], "paises": ["ES"]}
    if paso == "portada":
        return {"texto": "Esta es una edición de prueba. Los enlaces y los titulares originales son reales, pero los "
                         "resúmenes son de relleno y no los ha escrito la IA.",
                "cinco_minutos": [n["id"] for n in datos["noticias"][:datos["cuantas"]]]}
    raise ValueError(paso)
