"""Cifrado con frase de acceso. El móvil lo descifra con WebCrypto (app/cifrado.js)."""
from __future__ import annotations

import base64
import json
import os
import unicodedata

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERACIONES = 600_000
MINIMO_CARACTERES = 24


def normalizar(frase: str) -> str:
    """Las mayúsculas y los espacios de más no importan: el teclado del móvil los añade solo."""
    return " ".join(unicodedata.normalize("NFKC", frase).lower().split())


class Cifrador:
    def __init__(self, frase: str, sal: bytes | None = None, iteraciones: int = ITERACIONES):
        frase = normalizar(frase)
        if len(frase) < MINIMO_CARACTERES:
            raise ValueError(f"la frase de acceso debe tener al menos {MINIMO_CARACTERES} caracteres")
        self.sal, self.iteraciones = sal or os.urandom(16), iteraciones
        self._aes = AESGCM(PBKDF2HMAC(SHA256(), 32, self.sal, iteraciones).derive(frase.encode()))

    def cifrar(self, datos: dict, nombre: str) -> dict:
        """`nombre` queda ligado al contenido: un archivo no puede hacerse pasar por otro."""
        iv = os.urandom(12)
        claro = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).encode()
        b64 = lambda b: base64.b64encode(b).decode()
        return {"cifrado": 1, "sal": b64(self.sal), "iteraciones": self.iteraciones, "iv": b64(iv),
                "datos": b64(self._aes.encrypt(iv, claro, nombre.encode()))}

    def descifrar(self, sobre: dict, nombre: str) -> dict:
        d = base64.b64decode
        return json.loads(self._aes.decrypt(d(sobre["iv"]), d(sobre["datos"]), nombre.encode()))
