"""Notificadores: SMTP para producción, log para desarrollo/tests."""
import logging
import smtplib
from email.message import EmailMessage

from incidencias.application.ports import NotificationPort

logger = logging.getLogger("incidencias.notificaciones")


class LogNotifier(NotificationPort):
    """Escribe la notificación al log. Útil en dev y como fallback."""

    def notificar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None:
        logger.info("Notificación → %s | %s", destinatario, asunto)


class SmtpNotifier(NotificationPort):
    def __init__(self, host: str, port: int, user: str, password: str, remitente: str):
        self._host, self._port = host, port
        self._user, self._password = user, password
        self._remitente = remitente

    def notificar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self._remitente, destinatario, asunto
        msg.set_content(cuerpo)
        try:
            with smtplib.SMTP(self._host, self._port, timeout=10) as s:
                s.starttls()
                if self._user:
                    s.login(self._user, self._password)
                s.send_message(msg)
        except Exception:  # el email nunca debe tumbar el caso de uso
            logger.exception("Fallo enviando notificación a %s", destinatario)
