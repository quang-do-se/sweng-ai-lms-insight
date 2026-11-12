"""Load local demo settings at application startup."""

from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def load_environment() -> None:
    """Load the project .env without replacing exported environment variables."""
    load_dotenv(ENV_FILE, override=False)
