"""Value objects: roles, categorías y máquina de estados de la incidencia.

Regla central de la spec 01-roles-y-permisos.md:
la transición válida depende de (estado_origen, estado_destino, rol).
"""
from __future__ import annotations

from enum import StrEnum


class Rol(StrEnum):
    VECINO = "VECINO"
    PRESIDENTE = "PRESIDENTE"
    ADMIN = "ADMIN"


class Categoria(StrEnum):
    FONTANERIA = "FONTANERIA"
    JARDINERIA = "JARDINERIA"
    ELECTRICIDAD = "ELECTRICIDAD"
    LIMPIEZA = "LIMPIEZA"
    ALBANILERIA = "ALBANILERIA"
    RUIDO = "RUIDO"
    OTROS = "OTROS"


class EstadoIncidencia(StrEnum):
    NUEVA = "NUEVA"
    VALIDADA = "VALIDADA"
    RECHAZADA = "RECHAZADA"
    ESCALADA = "ESCALADA"
    EN_GESTION = "EN_GESTION"
    RESUELTA = "RESUELTA"
    REABIERTA = "REABIERTA"
    CERRADA = "CERRADA"


class TipoAdjunto(StrEnum):
    FOTO = "FOTO"
    FACTURA = "FACTURA"


# (origen, destino) -> conjunto de roles autorizados
TRANSICIONES: dict[tuple[EstadoIncidencia, EstadoIncidencia], frozenset[Rol]] = {
    (EstadoIncidencia.NUEVA, EstadoIncidencia.VALIDADA): frozenset({Rol.PRESIDENTE}),
    (EstadoIncidencia.NUEVA, EstadoIncidencia.RECHAZADA): frozenset({Rol.PRESIDENTE}),
    (EstadoIncidencia.VALIDADA, EstadoIncidencia.ESCALADA): frozenset({Rol.PRESIDENTE}),
    (EstadoIncidencia.ESCALADA, EstadoIncidencia.EN_GESTION): frozenset({Rol.ADMIN}),
    (EstadoIncidencia.EN_GESTION, EstadoIncidencia.RESUELTA): frozenset({Rol.ADMIN}),
    (EstadoIncidencia.RESUELTA, EstadoIncidencia.CERRADA): frozenset({Rol.ADMIN}),
    (EstadoIncidencia.RESUELTA, EstadoIncidencia.REABIERTA): frozenset(
        {Rol.VECINO, Rol.PRESIDENTE}
    ),
    (EstadoIncidencia.REABIERTA, EstadoIncidencia.EN_GESTION): frozenset({Rol.ADMIN}),
}

ESTADOS_VISIBLES_ADMIN = frozenset(
    {
        EstadoIncidencia.ESCALADA,
        EstadoIncidencia.EN_GESTION,
        EstadoIncidencia.RESUELTA,
        EstadoIncidencia.REABIERTA,
        EstadoIncidencia.CERRADA,
    }
)


def transiciones_disponibles(
    estado: EstadoIncidencia, rol: Rol
) -> list[EstadoIncidencia]:
    """Destinos alcanzables desde `estado` para un `rol` dado."""
    return [
        destino
        for (origen, destino), roles in TRANSICIONES.items()
        if origen == estado and rol in roles
    ]
