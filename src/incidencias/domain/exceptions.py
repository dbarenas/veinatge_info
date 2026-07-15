"""Excepciones del dominio. Sin dependencias externas."""


class DomainError(Exception):
    """Base de todos los errores de dominio."""


class TransicionInvalida(DomainError):
    """La transición de estado solicitada no existe en la máquina de estados."""


class PermisoDenegado(DomainError):
    """El usuario no tiene permiso para la acción solicitada."""


class IncidenciaNoEncontrada(DomainError):
    pass


class UsuarioNoEncontrado(DomainError):
    pass


class AdjuntoNoEncontrado(DomainError):
    pass


class AdjuntoInvalido(DomainError):
    """El archivo no cumple las reglas de seguridad (MIME, tamaño)."""


class CredencialesInvalidas(DomainError):
    pass
