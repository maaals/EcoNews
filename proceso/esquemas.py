"""Forma exacta de la edición. Si algo no encaja, no se publica."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

VERSION = 1
Region = Literal["global", "europa", "norteamerica", "latinoamerica", "asia", "africa", "oceania"]


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Fuente(Base):
    medio: str = Field(min_length=1)
    region: Region
    idioma: str
    autor: str | None
    titular_original: str = Field(min_length=1)
    url: str
    publicada: datetime | None
    fecha_estimada: bool
    oficial: bool
    licencia: str | None
    nota: str | None

    @field_validator("url")
    @classmethod
    def direccion_web(cls, v: str) -> str:
        if not v.startswith(("https://", "http://")):
            raise ValueError("el enlace no es una dirección web")
        return v


class Cobertura(Base):
    medios: int = Field(ge=1)
    regiones: int = Field(ge=1)


class Enfoque(Base):
    region: Region
    texto: str = Field(min_length=1)


class Sector(Base):
    sector: str = Field(min_length=1)
    direccion: Literal["favorecido", "perjudicado"]
    por_que: str = Field(min_length=1)
    que_puede_fallar: str = Field(min_length=1)
    confianza: Literal["baja", "media", "alta"]


class Interpretacion(Base):
    por_que_importa: str | None
    te_afecta: str | None
    sectores: list[Sector] = Field(max_length=2)


class Termino(Base):
    termino: str = Field(min_length=1)
    explicacion: str = Field(min_length=1)


class Noticia(Base):
    id: str = Field(pattern=r"^\d{8}-[0-9a-f]{8}$")
    region: Region
    importancia: int = Field(ge=1, le=100)
    titular: str = Field(min_length=5)
    hechos: str | None
    solo_titular: bool
    fuentes: list[Fuente] = Field(min_length=1)
    cobertura: Cobertura
    enfoques: list[Enfoque]
    temas: list[str]
    paises: list[str]
    interpretacion: Interpretacion
    terminos: list[Termino]


class Portada(Base):
    texto: str = Field(min_length=20)


class Coste(Base):
    usd: float
    media_diaria: float
    dias_medidos: int
    estimacion_mes: float


class Edicion(Base):
    version_esquema: Literal[1]
    fecha: date
    generada: datetime
    prueba: bool
    completa: bool
    avisos: list[str]
    portada: Portada
    cinco_minutos: list[str] = Field(min_length=1)
    noticias: list[Noticia] = Field(min_length=1)
    titulares_leidos: int
    medios_leidos: int
    coste: Coste

    @model_validator(mode="after")
    def referencias(self):
        ids = [n.id for n in self.noticias]
        if len(ids) != len(set(ids)):
            raise ValueError("hay noticias repetidas")
        if not set(self.cinco_minutos) <= set(ids):
            raise ValueError("cinco_minutos apunta a noticias que no existen")
        return self
