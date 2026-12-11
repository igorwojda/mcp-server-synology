# src/utils/logger.py - Logging setup shared by every entry point
import logging

from utils.synology_api import scrub_secrets


class SecretScrubFilter(logging.Filter):
    """Mask credential values in every record before a handler writes it.

    DSM takes the session id, password and OTP in the query string, so any
    log line that carries a request URL -- an exception message, a traceback,
    a library's debug output -- would write them to the client's log file.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        scrubbed = scrub_secrets(message)
        if scrubbed != message:
            record.msg = scrubbed
            record.args = None
        if record.exc_info and not record.exc_text:
            # Formatter.format reuses exc_text, so the scrubbed copy is what
            # gets written.
            record.exc_text = scrub_secrets(logging.Formatter().formatException(record.exc_info))
        return True


def configure_logging(level: str = "INFO") -> None:
    """Root logging to stderr with secrets masked.

    stdout carries the MCP stdio transport, so nothing may log there.
    """
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    scrub = SecretScrubFilter()
    for handler in logging.getLogger().handlers:
        if not any(isinstance(f, SecretScrubFilter) for f in handler.filters):
            handler.addFilter(scrub)
    # urllib3 logs every request line at DEBUG, query string included: the
    # login password and every `_sid`. LOG_LEVEL=DEBUG is for this server.
    logging.getLogger("urllib3").setLevel(logging.WARNING)
