import os
from datetime import datetime


CLINIC_NOW = None


def get_clinic_now() -> datetime:
    """Return the real clinic clock unless a fixed test clock is configured."""
    configured = os.getenv("CLINIC_NOW")
    if configured:
        return datetime.fromisoformat(configured)
    if CLINIC_NOW is not None:
        return CLINIC_NOW
    return datetime.now()
