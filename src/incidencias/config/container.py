"""Wiring manual de puertos ↔ adaptadores. Sin framework de DI."""
from dataclasses import dataclass

from incidencias.application.ports import (
    IncidenciaRepository,
    NotificationPort,
    PasswordHasher,
    StoragePort,
    UsuarioRepository,
)
from incidencias.application.use_cases.auth import Autenticar
from incidencias.application.use_cases.incidencias import (
    AdjuntarArchivo,
    CambiarEstado,
    ComentarIncidencia,
    DescargarAdjunto,
    ListarIncidencias,
    ObtenerIncidencia,
    ReportarIncidencia,
)
from incidencias.config.settings import Settings
from incidencias.infrastructure.auth.password import Argon2Hasher
from incidencias.infrastructure.auth.rate_limit import RateLimiter
from incidencias.infrastructure.auth.sessions import SessionManager
from incidencias.infrastructure.db.repositories import (
    SqlIncidenciaRepository,
    SqlUsuarioRepository,
)
from incidencias.infrastructure.db.session import crear_engine, crear_session_factory
from incidencias.infrastructure.notifications.notifiers import LogNotifier, SmtpNotifier
from incidencias.infrastructure.storage.local_storage import LocalFilesystemStorage


@dataclass
class Container:
    usuarios: UsuarioRepository
    incidencias: IncidenciaRepository
    storage: StoragePort
    notificador: NotificationPort
    hasher: PasswordHasher
    sessions: SessionManager
    rate_limiter: RateLimiter

    # casos de uso
    @property
    def autenticar(self) -> Autenticar:
        return Autenticar(self.usuarios, self.hasher)

    @property
    def reportar(self) -> ReportarIncidencia:
        return ReportarIncidencia(self.incidencias, self.notificador, self.usuarios)

    @property
    def listar(self) -> ListarIncidencias:
        return ListarIncidencias(self.incidencias)

    @property
    def obtener(self) -> ObtenerIncidencia:
        return ObtenerIncidencia(self.incidencias)

    @property
    def cambiar_estado(self) -> CambiarEstado:
        return CambiarEstado(self.incidencias, self.usuarios, self.notificador)

    @property
    def comentar(self) -> ComentarIncidencia:
        return ComentarIncidencia(self.incidencias)

    @property
    def adjuntar(self) -> AdjuntarArchivo:
        return AdjuntarArchivo(self.incidencias, self.storage)

    @property
    def descargar_adjunto(self) -> DescargarAdjunto:
        return DescargarAdjunto(self.incidencias, self.storage)


def construir_container(settings: Settings) -> Container:
    engine = crear_engine(settings.db_path, settings.db_url)
    sf = crear_session_factory(engine)
    notificador: NotificationPort
    if settings.smtp_host:
        notificador = SmtpNotifier(
            settings.smtp_host, settings.smtp_port, settings.smtp_user,
            settings.smtp_password, settings.smtp_from,
        )
    else:
        notificador = LogNotifier()
    return Container(
        usuarios=SqlUsuarioRepository(sf),
        incidencias=SqlIncidenciaRepository(sf),
        storage=LocalFilesystemStorage(settings.storage_path),
        notificador=notificador,
        hasher=Argon2Hasher(),
        sessions=SessionManager(settings.secret_key, settings.session_max_age_s),
        rate_limiter=RateLimiter(settings.login_max_intentos, settings.login_ventana_s),
    )
