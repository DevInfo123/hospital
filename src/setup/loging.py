import logging


class CustomFormatter(logging.Formatter):
    grey = "\x1b[38;20m"
    blue = "\x1b[34;20m"  # Info color
    yellow = "\x1b[33;20m"  # Warning color
    red = "\x1b[31;20m"  # Error color
    bold_red = "\x1b[31;1m"  # Critical color
    reset = "\x1b[0m"  # Reset color

    format = "%(asctime)s - %(message)s"  # Basic format

    FORMATS = {
        logging.DEBUG: grey + format + reset,
        logging.INFO: blue + format + reset,
        logging.WARNING: yellow + format + reset,
        logging.ERROR: red + format + reset,
        logging.CRITICAL: bold_red + format + reset,
    }

    def format(self, record):
        log_fmt = self.FORMATS.get(record.levelno, self.format)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)


def configure_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)

    formatter = CustomFormatter()
    ch.setFormatter(formatter)

    logger.addHandler(ch)

    return logger


logger = configure_logger('must-backend')


def log_incoming_message(message):
    """Method to log incoming message"""
    logger.info(f"** {message} **")
