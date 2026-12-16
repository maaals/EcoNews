"""Junta la app y los datos en una carpeta lista para publicar.

  python herramientas/montar_web.py DATOS DESTINO
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def montar(datos: Path, destino: Path) -> None:
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(RAIZ / "app", destino)
    # La versión cambia cuando cambia la app, para que el móvil se actualice solo.
    h = hashlib.sha256()
    for f in sorted((RAIZ / "app").rglob("*")):
        if f.is_file():
            h.update(f.relative_to(RAIZ).as_posix().encode() + f.read_bytes())
    sw = destino / "sw.js"
    sw.write_text(sw.read_text("utf-8").replace("__VERSION__", h.hexdigest()[:12]), "utf-8", newline="\n")
    (destino / "datos" / "ediciones").mkdir(parents=True)
    indice = datos / "indice.json"
    if not indice.exists():
        (destino / "datos" / "indice.json").write_text('{"ediciones": []}', "utf-8")
        return
    # Solo se publica el índice y lo que esté cifrado. La memoria del proceso (estado.json) no sale.
    shutil.copy(indice, destino / "datos")
    for f in (datos / "ediciones").glob("*.json"):
        if json.loads(f.read_text("utf-8")).get("cifrado") != 1:
            raise SystemExit(f"{f.name} no está cifrado: no se publica nada")
        shutil.copy(f, destino / "datos" / "ediciones")


if __name__ == "__main__":
    montar(Path(sys.argv[1]), Path(sys.argv[2]))
