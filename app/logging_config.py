import os, logging
from logging.handlers import RotatingFileHandler

class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = "-"  # default when not set by middleware
        return True

def configure_logging(path: str = "logs/app.log") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    fmt = logging.Formatter('%(asctime)s %(levelname)s %(name)s %(request_id)s %(message)s')

    f = RequestIdFilter()

    # Console
    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    ch.addFilter(f)
    root.addHandler(ch)

    # Rotating file
    fh = RotatingFileHandler(path, maxBytes=10_000_000, backupCount=5, encoding="utf-8")
    fh.setFormatter(fmt)
    fh.addFilter(f)
    root.addHandler(fh)
