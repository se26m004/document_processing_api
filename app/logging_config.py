import logging


def setup_logging() -> None:
    """Einheitliches Logformat für API und Worker. Geloggt werden nur IDs, Status und Fehlercodes."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
