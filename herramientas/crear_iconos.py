"""Dibuja los iconos de la app sin librerías externas: python herramientas/crear_iconos.py"""
import struct
import zlib
from pathlib import Path

FONDO, BARRA, ULTIMA = (11, 92, 74), (246, 245, 241), (242, 184, 75)
BARRAS = [(0.25, 0.37, 0.56), (0.44, 0.56, 0.43), (0.63, 0.75, 0.28)]  # izquierda, derecha, altura


def png(lado: int) -> bytes:
    filas = bytearray()
    for y in range(lado):
        filas.append(0)
        for x in range(lado):
            u, v, color = x / lado, y / lado, FONDO
            for i, (a, b, alto) in enumerate(BARRAS):
                if a <= u < b and alto <= v < 0.73:
                    color = ULTIMA if i == 2 else BARRA
            filas += bytes(color)
    trozo = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(bytes(filas), 9)) + trozo(b"IEND", b""))


if __name__ == "__main__":
    carpeta = Path(__file__).resolve().parent.parent / "app" / "iconos"
    carpeta.mkdir(exist_ok=True)
    for lado in (180, 192, 512):
        (carpeta / f"icono-{lado}.png").write_bytes(png(lado))
