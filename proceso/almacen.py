"""Carpeta de datos: ediciones, índice y memoria del proceso."""
from __future__ import annotations

import base64
import json
import os
from datetime import date, timedelta
from pathlib import Path

from .cifrado import Cifrador


class Almacen:
    def __init__(self, carpeta: Path, frase: str):
        self.carpeta = carpeta
        (carpeta / "ediciones").mkdir(parents=True, exist_ok=True)
        sal = iteraciones = None
        for f in (carpeta / "estado.json", carpeta / "indice.json"):
            if f.exists() and "sal" in (d := json.loads(f.read_text("utf-8"))):
                sal, iteraciones = base64.b64decode(d["sal"]), d["iteraciones"]
                break
        self.cifrador = Cifrador(frase, sal, iteraciones) if sal else Cifrador(frase)

    def _guardar(self, ruta: str, contenido: dict) -> None:
        """Escribe primero en un archivo temporal: si se corta, el anterior sigue intacto."""
        destino = self.carpeta / ruta
        temporal = destino.with_suffix(".tmp")
        temporal.write_text(json.dumps(contenido, ensure_ascii=False, indent=1), "utf-8", newline="\n")
        os.replace(temporal, destino)

    def _leer(self, ruta: str) -> dict | None:
        f = self.carpeta / ruta
        return json.loads(f.read_text("utf-8")) if f.exists() else None

    def estado(self) -> dict:
        sobre = self._leer("estado.json")
        # Si la frase no coincide con la de los datos guardados, esto falla a propósito.
        e = self.cifrador.descifrar(sobre, "estado.json") if sobre else {}
        return {"usadas": {}, "vistas_sin_fecha": {}, "costes": []} | e

    def indice(self) -> dict:
        return self._leer("indice.json") or {"ediciones": []}

    def edicion(self, fecha: str) -> dict | None:
        sobre = self._leer(f"ediciones/{fecha}.json")
        return self.cifrador.descifrar(sobre, f"ediciones/{fecha}.json") if sobre else None

    def publicar(self, edicion: dict, estado: dict) -> None:
        """Edición, memoria e índice, en ese orden: el índice nunca apunta a algo que no existe."""
        fecha = edicion["fecha"]
        nombre = f"ediciones/{fecha}.json"
        self._guardar(nombre, self.cifrador.cifrar(edicion, nombre))
        self._guardar("estado.json", self.cifrador.cifrar(estado, "estado.json"))
        fechas = sorted({*self.indice()["ediciones"], fecha}, reverse=True)
        self._guardar("indice.json", {
            "version_esquema": 1, "ultima_edicion": fechas[0], "ediciones": fechas,
            "sal": base64.b64encode(self.cifrador.sal).decode(), "iteraciones": self.cifrador.iteraciones})


def podar(marcas: dict, hoy: date, dias: int) -> dict:
    """Olvida lo antiguo para que la memoria no crezca sin fin."""
    limite = (hoy - timedelta(days=dias)).isoformat()
    return {k: v for k, v in marcas.items() if v >= limite}
