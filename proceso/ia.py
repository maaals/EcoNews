"""Única puerta a la API de Claude: respuestas con formato fijo, tope de gasto y modo de prueba."""
from __future__ import annotations

import json
import threading


class TopeAlcanzado(Exception):
    """No se envía la petición porque podría superar el tope de gasto."""


class RespuestaInvalida(Exception):
    """La IA no respondió, se negó o la respuesta quedó cortada."""


class IA:
    """Con `simular`, responde una función local y no se gasta nada."""

    def __init__(self, modelos: dict, precios: dict, tope: float, simular=None):
        self.modelos, self.precios, self.tope = modelos, precios, tope
        self.simular = simular
        self.gastado = 0.0
        self.reservado = 0.0
        self.uso: dict[str, dict] = {}
        self._cerrojo = threading.Lock()
        self._cliente = None

    def _coste(self, modelo: str, entrada: int, salida: int) -> float:
        p = self.precios.get(modelo) or max(self.precios.values(), key=lambda x: x["salida"])
        return (entrada * p["entrada"] + salida * p["salida"]) / 1e6

    def _reservar(self, cantidad: float) -> None:
        with self._cerrojo:
            if self.gastado + self.reservado + cantidad > self.tope:
                raise TopeAlcanzado(f"{self.gastado:.2f} $ gastados de {self.tope:.2f} $")
            self.reservado += cantidad

    def _anotar(self, paso: str, modelo: str, uso, reserva: float) -> None:
        """Suma el gasto real. Si hubo un modelo de respaldo, cada intento se cuenta aparte."""
        partes = []
        if uso is not None:
            for i in getattr(uso, "iterations", None) or []:
                if getattr(i, "input_tokens", None) is not None:
                    partes.append((getattr(i, "model", None) or modelo, i))
            partes = partes or [(modelo, uso)]
        with self._cerrojo:
            self.reservado -= reserva
            r = self.uso.setdefault(paso, {"peticiones": 0, "entrada": 0, "salida": 0, "usd": 0.0})
            r["peticiones"] += 1
            for m, u in partes:
                entrada = (u.input_tokens or 0) + (getattr(u, "cache_creation_input_tokens", 0) or 0) \
                    + (getattr(u, "cache_read_input_tokens", 0) or 0)
                coste = self._coste(m, entrada, u.output_tokens or 0)
                r["entrada"] += entrada
                r["salida"] += u.output_tokens or 0
                r["usd"] += coste
                self.gastado += coste

    def pedir(self, paso: str, modelo: str, sistema: str, datos: dict, esquema: dict,
              max_tokens: int, esfuerzo: str = "low") -> dict:
        """Envía `datos` y devuelve el JSON de respuesta, que cumple `esquema`."""
        if self.simular:
            return self.simular(paso, datos)
        contenido = json.dumps(datos, ensure_ascii=False)
        nombre = self.modelos[modelo]
        # Reserva prudente: un token por cada 2 caracteres y la salida al completo.
        reserva = self._coste(nombre, (len(sistema) + len(contenido)) // 2 + 1500, max_tokens)
        self._reservar(reserva)
        uso = None
        try:
            r = self._enviar(nombre, sistema, contenido, esquema, max_tokens, esfuerzo)
            uso = r.usage
        finally:
            self._anotar(paso, nombre, uso, reserva)
        if r.stop_reason != "end_turn":
            raise RespuestaInvalida(f"{paso}: {r.stop_reason}")
        texto = "".join(b.text for b in r.content if b.type == "text")
        try:
            return json.loads(texto)
        except json.JSONDecodeError as e:
            raise RespuestaInvalida(f"{paso}: JSON no válido") from e

    def _enviar(self, modelo, sistema, contenido, esquema, max_tokens, esfuerzo):
        import anthropic

        with self._cerrojo:
            if self._cliente is None:
                self._cliente = anthropic.Anthropic(max_retries=4, timeout=420.0)
        comun = dict(
            model=modelo, max_tokens=max_tokens, system=sistema,
            messages=[{"role": "user", "content": contenido}],
            thinking={"type": "adaptive"},
            output_config={"effort": esfuerzo, "format": {"type": "json_schema", "schema": esquema}},
        )
        if "sonnet" in modelo:
            # Si el filtro de seguridad rechaza una petición, la API prueba con otro modelo.
            return self._cliente.beta.messages.create(
                **comun, betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        return self._cliente.messages.create(**comun)

    def resumen(self) -> dict:
        return {"usd": round(self.gastado, 4),
                "pasos": {k: {**v, "usd": round(v["usd"], 4)} for k, v in self.uso.items()}}
